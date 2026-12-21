# Language models for Material Keyboard

Typing model build pipeline and language-pack sources/publication for
[Material Keyboard](https://github.com/material-apps/material-keyboard).

This repository holds per-language corpus configurations, the MTKB model
builder, and the release assets for downloadable typing language packs. The
Android app lives in the separate `material-keyboard` repository.

## How the app consumes packs

- Packs are published as GitHub Releases assets in this repository, one zip
  per language named `<code>.zip`, plus `<code>.manifest.json`.
- The app's `typing-packs.json` lists the downloadable packs and their release
  asset URLs. The Languages page in the app downloads them.
- A pack zip contains `<code>.mtkb`, in the Material Keyboard typing model
  format (`.mtkb`, MTKB v1). It is NOT AOSP BinaryDictionary-compatible; the
  `MTKB` magic header distinguishes it. Sidecars such as `<code>.valid` and
  `<code>.capitals` are not produced yet.
- The app installs packs under `files/typing-packs/<code>/`.

## Pipeline

- `tools/languages.py` — per-language configs (alphabet, caps, thresholds,
  corpus URLs/licenses, SHA-256 pins).
- `tools/build_mtkb.py` — stdlib-only Material Keyboard typing model
  (`.mtkb`, MTKB v1) builder; parses sentence files, counts unigrams/bigrams,
  selects words and pairs, and writes deterministic `.mtkb` files. Writer
  logic/cost formulas are derived from Hex's MIT-licensed builder (see
  `THIRD_PARTY_NOTICES.md`); pair selection differs from Hex by dropping the
  positive-gain threshold: pairs with count >= `min_pair` (5 for every
  configured language) are kept by frequency descending (deterministic
  word-id tie-break) within the `max_bytes` budget. Pair costs still encode
  conditional probability `-ln P(word | previous) * 8`, so the reader ranks
  next-word candidates at runtime.
- `tools/package_pack.py` — deterministic `ZIP_STORED` pack zip and manifest.
- `.github/workflows/build-packs.yml` — manual `workflow_dispatch` matrix
  build (inputs: `languages` default `nl`, `publish` default `false`).
  Downloads configured Leipzig corpora, verifies SHA-256 pins, builds,
  packages, uploads `typing-packs-<lang>`, and uploads `<code>.zip` plus
  `<code>.manifest.json` for each built language to release tag
  `lang-packs-3` only when `publish` is true.

## Current status

All ten target languages (`nl`, `pl`, `tr`, `id`, `vi`, `ru`, `ar`, `hi`,
`bn`, `ur`) are configured with SHA-256-pinned Leipzig corpora and published
in release `lang-packs-3` (20 assets: `<code>.zip` and
`<code>.manifest.json` per language). The earlier Dutch pilot release
`lang-packs-2` remains unchanged. See the per-language statistics table in
[docs/PLAN.md](docs/PLAN.md).

The `lang-packs-3` build removes the positive-gain pair filter and lowers
`min_pair` to 5 for all languages. Every pair at or above the threshold is
selected by frequency descending up to the byte budget (pair costs rank by
conditional probability at runtime). Across the ten languages this raises
successor density from 0.84-0.87 pairs/word (Dutch/Polish) to 3.38-13.57
pairs/word and words with any successor to 26.48-46.54%, while all models
stay under the 10 MB target.

Dutch pack details (`lang-packs-3`):

- Model: 150,000 words, 531,213 pairs (3.54 pairs/word; 26.48% of words
  have successors; 3.54 average), 57-letter alphabet, 5,362,545 bytes
  (`nl.mtkb`, sha256
  `193775d3204b5e69c5b9506c2e7a5e962f83c6282cb6b40323ce408072c37b1b`).
- Pack: `nl.zip`, 5,362,657 bytes, sha256
  `08173f13f7c8e6cb5e9e44fe3e53a937b9076a29f00ebe1d7bbb73ff78548a7f`.
- Sources: Leipzig Corpora Collection `nld_news_2024_1M` and
  `nld_wikipedia_2021_1M` (CC BY 4.0), SHA-256 pinned in `tools/languages.py`.
- Top words: `de`, `van`, `het`, `in`, `een`, `en`, `is`, `op`, `zijn`, `dat`.
- Top bigrams: `van de`, `in de`, `van het`, `in het`, `op de`, `voor de`.

## Documentation

- [docs/FORMAT.md](docs/FORMAT.md) — Material Keyboard typing model format
  (`.mtkb`, MTKB v1) binary layout and compatibility note.
- [docs/PLAN.md](docs/PLAN.md) — target languages, corpus sources, pipeline,
  and publication plan.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — third-party licenses.

## License

Repository code is GPL-3.0-or-later; see [LICENSE](LICENSE). Portions derived
from Hex's builder are under the MIT license — see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Corpus data licenses are
recorded per pack.
