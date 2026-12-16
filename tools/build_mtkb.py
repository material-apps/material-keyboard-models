#!/usr/bin/env python3
"""Build a Material Keyboard typing model (.mtkb, MTKB v1) from sentence-per-line corpora.

CLI: python3 tools/build_mtkb.py <lang> <workdir> <out.mtkb>
     [--stats-out path] [--hashes path]

This is an independently written stdlib-only builder that reuses upstream
Hex's MIT-licensed writer logic/format knowledge and corpus-selection/cost
formulas (Copyright (c) 2026 Christopher Langton; see THIRD_PARTY_NOTICES.md).
It does not include Hex's Google Books pipeline.

Format: Material Keyboard typing model format (.mtkb, MTKB v1), little-endian;
same layout as HXTM v3. It is NOT AOSP BinaryDictionary-compatible; the
`MTKB` magic header distinguishes this format.
  magic "MTKB" (u32 0x424B544D), u32 version=1, u32 words N, u32 pairs B,
  u32 blob bytes, u32 alphabet A, char[4] language
  A x (u32 scalar, u8 code, u8 base code, u16 0)  codes 1..A by scalar
  u32[N+1] word offsets into blob (words sorted by code bytes), u8[N] costs
  padding to 4-byte boundary, u32[N+1] first pair row offsets, u32[B] second
  word ids (sorted in each row), u8[B] pair costs, blob (one code byte/letter)

Costs are -ln(p) in eighths of a nat, rounded and clamped to 0..255.
Pair selection mirrors upstream Hex's write_model():
  p = count(a,b) / count(a)
  gain = count(a,b) * ln(p / (0.4 * count(b) / total_tokens))
  keep positive-gain pairs best first, fit to max_bytes budget.
"""
import argparse
import collections
import hashlib
import json
import math
import os
import re
import struct
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from languages import READER_MAX_ALPHABET, READER_MAX_BYTES, READER_MAX_PAIRS, READER_MAX_WORDS, language_config

# Memory-conscious pruning: if the pair table grows past this many distinct
# keys, drop the rarest keys periodically. This is only a cap on transient
# memory; final selection still applies the configured min_pair threshold.
PAIR_PRUNE_LIMIT = 6_000_000
PAIR_PRUNE_EVERY_LINES = 100_000


def quantized_cost(p):
    """Upstream Hex cost: -ln(p) * 8, rounded and clamped to 0..255."""
    return max(0, min(255, round(-math.log(max(p, 1e-30)) * 8)))


def normalize_apostrophes(text):
    return text.replace("\u2019", "'").replace("\u2018", "'").replace("\u02bc", "'")


class Tokenizer:
    def __init__(self, config):
        self.config = config
        self.alphabet = config["alphabet"]
        if len(set(self.alphabet)) != len(self.alphabet):
            raise SystemExit("alphabet contains duplicate characters")
        if len(self.alphabet) > READER_MAX_ALPHABET:
            raise SystemExit(f"alphabet has {len(self.alphabet)} characters; reader cap is {READER_MAX_ALPHABET}")
        self.normalization = config.get("normalize", "NFC")
        self.lowercase = config.get("lowercase", True)
        self.ignore_chars = config.get("ignore_chars", "")
        allowed = re.escape("".join(sorted(self.alphabet)))
        self.pattern = re.compile(f"[{allowed}]+")

    def tokens(self, line):
        if self.normalization:
            line = unicodedata.normalize(self.normalization, line)
        if self.lowercase:
            line = line.lower()
        if self.normalization:
            line = unicodedata.normalize(self.normalization, line)
        if self.ignore_chars:
            line = line.translate({ord(c): None for c in self.ignore_chars})
        line = normalize_apostrophes(line)
        out = []
        for match in self.pattern.finditer(line):
            token = match.group(0).strip("'")
            if not token:
                continue
            token = unicodedata.normalize(self.normalization, token) if self.normalization else token
            out.append(token)
        return out


def corpus_files(workdir):
    workdir = Path(workdir)
    if not workdir.is_dir():
        raise SystemExit(f"workdir is not a directory: {workdir}")
    files = sorted(
        p for p in workdir.rglob("*")
        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() not in (".gz", ".tar", ".zip", ".mtkb", ".json")
    )
    if not files:
        raise SystemExit(f"no corpus text files found under {workdir}")
    return files


def iter_sentences(path, tokenizer):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.rstrip("\r\n")
            if not line:
                continue
            # Leipzig sentence files are `id<TAB>sentence`; strip a numeric id prefix.
            if "\t" in line:
                prefix, rest = line.split("\t", 1)
                if prefix.strip().isdigit():
                    line = rest
            tokens = tokenizer.tokens(line)
            if tokens:
                yield tokens


def load_hashes(path):
    hashes = {}
    if not path:
        return hashes
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            name, _, digest = line.partition("\t")
            hashes[name] = digest.strip()
    return hashes


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build an MTKB v1 model from sentence-per-line corpora.")
    parser.add_argument("lang", help="configured language code (e.g. nl)")
    parser.add_argument("workdir", help="directory containing corpus sentence text file(s)")
    parser.add_argument("out", help="output .mtkb path")
    parser.add_argument("--stats-out", help="optional JSON stats output path")
    parser.add_argument("--hashes", help="optional TSV of corpus archive name -> observed sha256")
    args = parser.parse_args(argv)

    cfg = language_config(args.lang)
    if cfg["code"] != args.lang:
        raise SystemExit(f"config code mismatch: {args.lang} != {cfg['code']}")
    max_words = int(cfg.get("max_words", 150_000))
    if not (1 <= max_words <= READER_MAX_WORDS):
        raise SystemExit(f"max_words must be 1..{READER_MAX_WORDS}, got {max_words}")
    max_pairs = int(cfg.get("max_pairs", READER_MAX_PAIRS))
    if not (0 <= max_pairs <= READER_MAX_PAIRS):
        raise SystemExit(f"max_pairs must be 0..{READER_MAX_PAIRS}, got {max_pairs}")
    max_bytes = int(cfg.get("max_bytes", 10_000_000))
    if not (1 <= max_bytes <= READER_MAX_BYTES):
        raise SystemExit(f"max_bytes must be 1..{READER_MAX_BYTES}, got {max_bytes}")
    min_word_count = int(cfg.get("min_word_count", 2))
    min_pair = int(cfg.get("min_pair", 20))

    tokenizer = Tokenizer(cfg)
    files = corpus_files(args.workdir)
    print(f"corpus files: {', '.join(p.name for p in files)}")

    # Pass 1: unigram counts over all lines.
    unigrams = collections.Counter()
    line_count = 0
    for path in files:
        for tokens in iter_sentences(path, tokenizer):
            line_count += 1
            unigrams.update(tokens)
    if not unigrams:
        raise SystemExit("no tokens counted; check corpus files and alphabet")
    total_tokens = sum(unigrams.values())

    ranked = sorted(unigrams.items(), key=lambda kv: (-kv[1], kv[0].encode("utf-8")))
    ranked = [(w, c) for w, c in ranked if c >= min_word_count][:max_words]
    if not ranked:
        raise SystemExit(f"no words met min_word_count={min_word_count}")
    vocab = dict(ranked)
    word_list = [w for w, _ in ranked]
    word_ids = {w: i for i, w in enumerate(word_list)}
    id_words = word_list

    # Pass 2: line-internal bigrams where both words survived vocabulary filtering.
    bits = max(1, (len(word_list) - 1).bit_length())
    mask = (1 << bits) - 1
    pairs = collections.Counter()
    prunes = 0
    prune_floor = max(2, min_pair // 4)
    for path in files:
        lines_since_prune = 0
        for tokens in iter_sentences(path, tokenizer):
            lines_since_prune += 1
            prev = None
            for token in tokens:
                cur = word_ids.get(token)
                if prev is not None and cur is not None:
                    pairs[(prev << bits) | cur] += 1
                prev = cur
            if lines_since_prune >= PAIR_PRUNE_EVERY_LINES and len(pairs) > PAIR_PRUNE_LIMIT:
                pairs = collections.Counter({k: c for k, c in pairs.items() if c >= prune_floor})
                prunes += 1
                lines_since_prune = 0
    if len(pairs) > PAIR_PRUNE_LIMIT:
        pairs = collections.Counter({k: c for k, c in pairs.items() if c >= prune_floor})
        prunes += 1
    candidate_pairs = {k: c for k, c in pairs.items() if c >= min_pair}
    del pairs

    # Alphabet and word ordering identical to upstream writer:
    # sorted scalar codepoints -> codes 1..A; base = NFD first char's code.
    scalars = sorted({c for w in vocab for c in w})
    if not scalars:
        raise SystemExit("empty alphabet")
    if len(scalars) > READER_MAX_ALPHABET:
        raise SystemExit(f"model alphabet has {len(scalars)} characters; reader cap is {READER_MAX_ALPHABET}")
    code = {c: i + 1 for i, c in enumerate(scalars)}

    def base_code(c):
        base = unicodedata.normalize("NFD", c)[0]
        return code.get(base, code[c])

    enc = {w: bytes(code[c] for c in w) for w in vocab}
    words = sorted(vocab, key=lambda w: enc[w])
    index = {w: i for i, w in enumerate(words)}
    blob = b"".join(enc[w] for w in words)

    # Upstream writer budget formula: fixed layout with at most 3 pad bytes,
    # plus 5 bytes per kept pair (u32 second-word id + u8 pair cost).
    fixed = 28 + 8 * len(scalars) + 4 * (len(words) + 1) + len(words) + 3 + 4 * (len(words) + 1) + len(blob)
    if fixed > max_bytes:
        raise SystemExit(f"fixed model size {fixed} exceeds max_bytes={max_bytes}; reduce max_words")
    budget = min((max_bytes - fixed) // 5, max_pairs)

    # Upstream Hex pair scoring with unigram backoff 0.4.
    scored = []
    for key, count in candidate_pairs.items():
        a_id = key >> bits
        b_id = key & mask
        a = id_words[a_id]
        b = id_words[b_id]
        p = count / vocab[a]
        gain = count * math.log(p / (0.4 * vocab[b] / total_tokens))
        if gain > 0:
            scored.append((gain, index[a], index[b], min(p, 1.0), count))
    scored.sort(key=lambda t: (t[0], t[1], t[2], t[3]), reverse=True)
    kept_scored = scored[:budget]
    kept = sorted((a, b, p) for _, a, b, p, _ in kept_scored)

    rows = [0] * (len(words) + 1)
    for a, _, _ in kept:
        rows[a + 1] += 1
    for i in range(len(words)):
        rows[i + 1] += rows[i]

    offsets = []
    at = 0
    for w in words:
        offsets.append(at)
        at += len(enc[w])
    offsets.append(at)

    lang_bytes = cfg["code"].encode("ascii")
    if len(lang_bytes) > 4:
        raise SystemExit(f"language code too long for 4-byte field: {cfg['code']}")

    out = bytearray(b"MTKB")
    out += struct.pack("<IIIII", 1, len(words), len(kept), len(blob), len(scalars))
    out += lang_bytes.ljust(4, b"\0")
    for c in scalars:
        out += struct.pack("<IBBH", ord(c), code[c], base_code(c), 0)
    out += struct.pack(f"<{len(offsets)}I", *offsets)
    out += bytes(quantized_cost(vocab[w] / total_tokens) for w in words)
    out += b"\0" * (-len(out) % 4)
    out += struct.pack(f"<{len(rows)}I", *rows)
    out += struct.pack(f"<{len(kept)}I", *(b for _, b, _ in kept))
    out += bytes(quantized_cost(p) for _, _, p in kept)
    out += blob
    if len(out) > max_bytes or len(out) > READER_MAX_BYTES:
        raise SystemExit(f"output {len(out)} bytes exceeds limit (max_bytes={max_bytes})")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out)

    hashes = load_hashes(args.hashes)
    sources = []
    for c in cfg["corpora"]:
        observed = hashes.get(c["name"])
        sources.append({
            "name": c["name"],
            "url": c["url"],
            "license": c["license"],
            "attribution": c["attribution"],
            "sha256": observed or c.get("sha256"),
            "sha256Pinned": bool(c.get("sha256")),
        })

    top_words = []
    for w, c in sorted(vocab.items(), key=lambda kv: (-kv[1], kv[0].encode("utf-8")))[:20]:
        top_words.append({
            "word": w,
            "count": c,
            "cost": quantized_cost(c / total_tokens) / 8.0,
        })
    top_bigrams = [
        {"first": words[a], "second": words[b], "count": count, "cost": quantized_cost(p) / 8.0}
        for _, a, b, p, count in sorted(
            kept_scored, key=lambda t: (-t[4], t[1], t[2])
        )[:20]
    ]

    stats = {
        "code": cfg["code"],
        "name": cfg["name"],
        "engine": "mtkb-v1",
        "version": 1,
        "format": "mtkb",
        "formatName": "Material Keyboard typing model format (.mtkb, MTKB v1)",
        "magic": "MTKB",
        "file": out_path.name,
        "bytes": len(out),
        "sha256": hashlib.sha256(out).hexdigest(),
        "alphabetSize": len(scalars),
        "alphabet": "".join(scalars),
        "words": len(words),
        "pairs": len(kept),
        "maxWords": max_words,
        "minWordCount": min_word_count,
        "maxBytes": max_bytes,
        "minPair": min_pair,
        "maxPairs": max_pairs,
        "pairBudget": budget,
        "totalTokens": total_tokens,
        "uniqueWords": len(unigrams),
        "corpusLines": line_count,
        "corpusFiles": [{"name": p.name, "bytes": p.stat().st_size} for p in files],
        "candidateWords": len(ranked),
        "candidatePairs": len(candidate_pairs),
        "usefulPairs": len(scored),
        "pairPrunes": prunes,
        "pairPruneFloor": prune_floor,
        "topWords": top_words,
        "topBigrams": top_bigrams,
        "sources": sources,
        "lowercase": bool(cfg.get("lowercase", True)),
        "normalize": cfg.get("normalize", "NFC"),
    }
    if args.stats_out:
        stats_path = Path(args.stats_out)
        stats_path.parent.mkdir(parents=True, exist_ok=True)
        stats_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"{out_path}: {cfg['code']} {len(words)} words, {len(kept)} pairs, "
          f"{len(scalars)} letters, {len(out)} bytes ({len(out) / 1e6:.2f} MB)")
    print(f"tokens={total_tokens} lines={line_count} unique_words={len(unigrams)} "
          f"candidate_pairs={len(candidate_pairs)} useful_pairs={len(scored)} budget={budget} prunes={prunes}")
    print("top words: " + ", ".join(f"{w['word']}:{w['count']}" for w in top_words[:10]))
    print("top bigrams: " + ", ".join(
        f"{b['first']} {b['second']}:{b['count']}" for b in top_bigrams[:10]))


if __name__ == "__main__":
    main()
