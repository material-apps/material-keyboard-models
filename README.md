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
  `THIRD_PARTY_NOTICES.md`).
- `tools/package_pack.py` — deterministic `ZIP_STORED` pack zip and manifest.
- `.github/workflows/build-packs.yml` — manual `workflow_dispatch` matrix
  build (inputs: `languages` default `nl`, `publish` default `false`).
  Downloads configured Leipzig corpora, verifies SHA-256 pins, builds,
  packages, uploads `typing-packs-<lang>`, and uploads `nl.zip` plus
  `nl.manifest.json` to release tag `lang-packs-2` only when `publish` is
  true.

## Current status

All ten target languages (`nl`, `pl`, `tr`, `id`, `vi`, `ru`, `ar`, `hi`,
`bn`, `ur`) are configured with SHA-256-pinned Leipzig corpora and built as
`typing-packs-<lang>` workflow artifacts. See the per-language statistics
table in [docs/PLAN.md](docs/PLAN.md). Only the Dutch pilot `nl.zip` is
published in release `lang-packs-2`; the nine new packs were built with
`publish=false`.

Dutch pilot details:

- Model: 150,000 words, 125,555 pairs, 57-letter alphabet,
  3,334,255 bytes (`nl.mtkb`, sha256
  `45eb11b2546491030d746d698f28019f51f0f5efa101300dbaf339082b064cad`).
- Pack: `nl.zip`, 3,334,367 bytes, sha256
  `d305fd95e4f4100fba1579a5a8d950bbb76085238ed2d401edb55dc151baa3c9`.
- Sources: Leipzig Corpora Collection `nld_news_2024_1M` and
  `nld_wikipedia_2021_1M` (CC BY 4.0), SHA-256 pinned in `tools/languages.py`.
- Top words: `de`, `van`, `het`, `in`, `een`, `en`, `is`, `op`, `zijn`, `dat`.
- Top bigrams: `van de`, `in de`, `van het`, `in het`, `op de`, `voor de`.

The remaining target languages are now built as artifacts; publishing them
remains a separate step.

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
