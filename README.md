# Language models for Material Keyboard

Typing model build pipeline and language-pack sources/publication for
[Material Keyboard](https://github.com/material-apps/material-keyboard).

This repository holds per-language corpus configurations, the model build
tools, and the release assets for downloadable typing language packs. The
Android app lives in the separate `material-keyboard` repository.

## How the app consumes packs

- Packs are published as GitHub Releases assets in this repository, one zip
  per language named `<code>.zip`.
- The app's `typing-packs.json` lists the downloadable packs and their release
  asset URLs. The Languages page in the app downloads them.
- A pack zip contains files named by language code, initially `<code>.hextm`
  and later optionally sidecars such as `<code>.valid` and `<code>.capitals`.
  The app installs them under `files/typing-packs/<code>/`.

## Current status

Scaffold only; no pipeline code or packs are published from this repository
yet. Planned work:

- `tools/build_hxtm.py`, derived from Hex's MIT-licensed v3 builder, plus a
  corpus-to-unigram/bigram converter feeding `write_model`.
- Per-language corpus configs.
- A matrix `workflow_dispatch` workflow building Leipzig and Wikipedia
  corpora.
- `.hextm`-only packs first, then the planned format rename to `.mtkb`
  (MTKB format).

## Documentation

- [docs/FORMAT.md](docs/FORMAT.md) — current model binary layout and planned
  `.mtkb` rename.
- [docs/PLAN.md](docs/PLAN.md) — target languages, corpus sources, budgets,
  and publication plan.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — third-party licenses.

## License

Repository code is GPL-3.0-or-later; see [LICENSE](LICENSE). Portions derived
from Hex's builder are under the MIT license — see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Corpus data licenses are
recorded per pack.
