#!/usr/bin/env python3
"""Package an MTKB model as a deterministic app pack zip plus manifest."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from languages import language_config

FIXED_TIME = (1980, 1, 1, 0, 0, 0)
FIXED_MODE = 0o644 << 16
RELEASE_TAG = "lang-packs-2"
RELEASE_BASE = "https://github.com/material-apps/material-keyboard-models/releases/download"


def build_zip(model_path, zip_path):
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
        info = zipfile.ZipInfo(filename=model_path.name, date_time=FIXED_TIME)
        info.compress_type = zipfile.ZIP_STORED
        info.create_system = 3
        info.external_attr = FIXED_MODE
        zf.writestr(info, model_path.read_bytes())
    return zip_path.read_bytes()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Package a Material Keyboard dictionary model (.dict, MTKB v1).")
    parser.add_argument("lang", help="language code")
    parser.add_argument("dist_dir", help="directory containing <lang>.dict and <lang>.stats.json")
    args = parser.parse_args(argv)

    cfg = language_config(args.lang)
    dist = Path(args.dist_dir)
    model_path = dist / f"{args.lang}.dict"
    stats_path = dist / f"{args.lang}.stats.json"
    if not model_path.is_file():
        raise SystemExit(f"missing model: {model_path}")
    if not stats_path.is_file():
        raise SystemExit(f"missing stats: {stats_path}")
    stats = json.loads(stats_path.read_text(encoding="utf-8"))
    if stats.get("code") != args.lang:
        raise SystemExit(f"stats code mismatch: {stats.get('code')} != {args.lang}")

    zip_path = dist / f"{args.lang}.zip"
    zip_bytes = build_zip(model_path, zip_path)
    zip_sha = hashlib.sha256(zip_bytes).hexdigest()
    sources = []
    for source in stats.get("sources", []):
        sources.append({
            "name": source["name"],
            "url": source["url"],
            "license": source["license"],
            "attribution": source["attribution"],
            "sha256": source.get("sha256"),
        })
    if not sources:
        raise SystemExit("no sources recorded in stats")

    # Keep model statistics, with the packaged file identity at the front.
    model_stats = {k: v for k, v in stats.items() if k not in ("sources", "code", "name", "engine", "version")}
    model_bytes = model_path.read_bytes()
    model_identity = {
        "file": model_path.name,
        "sizeBytes": len(model_bytes),
        "sha256": hashlib.sha256(model_bytes).hexdigest(),
    }
    model_stats = {**model_identity, **model_stats}
    manifest = {
        "code": cfg["code"],
        "name": cfg["name"],
        "engine": "mtkb-v1",
        "version": 1,
        "url": f"{RELEASE_BASE}/{RELEASE_TAG}/{cfg['code']}.zip",
        "asset": zip_path.name,
        "sizeBytes": len(zip_bytes),
        "sha256": zip_sha,
        "modelStats": model_stats,
        "sources": sources,
    }
    manifest_path = dist / f"{args.lang}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"packaged {zip_path}: {len(zip_bytes)} bytes, sha256 {zip_sha}")
    print(f"manifest {manifest_path}: {manifest_path.stat().st_size} bytes")
    print(f"model {model_path.name}: {len(model_path.read_bytes())} bytes "
          f"sha256 {model_stats['sha256']}")


if __name__ == "__main__":
    main()
