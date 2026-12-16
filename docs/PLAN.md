# Language model build plan

## Status

Scaffold only; the build pipeline and language packs are not implemented in
this repository yet.

## Target languages

Ten new language packs are planned:

`id`, `hi`, `ar`, `tr`, `nl`, `ru`, `vi`, `bn`, `ur`, `pl`

The six existing packs (`es`, `de`, `fr`, `it`, `nb`, `pt`) remain Hex
originals hosted by the app repository for now.

## Sources and pipeline

- Corpus sources: Leipzig Corpora Collection (CC BY 4.0) and Wikipedia
  (CC BY-SA). Per-language configs will record source choice, attribution,
  and license details.
- A corpus-to-unigram/bigram converter will feed the builder's `write_model`.
- `tools/build_hxtm.py`, derived from Hex's MIT-licensed v3 builder, will be
  added with per-language configs.
- First packs will be `.hextm`-only (a single `<code>.hextm` per pack);
  optional `.valid` and `.capitals` sidecars come later.
- The planned rename to `.mtkb` (MTKB format) happens in a later
  format-rename slice; the binary layout is unchanged and the new magic header
  and version remain TBD.

## Size and model budgets

- Target up to ~10 MB per language.
- Reader caps: 250,000 words and 2,000,000 word pairs per model.

## Packaging and publication

- A matrix workflow driven by `workflow_dispatch` will build the language
  packs.
- Packs will be published as release assets in this repository, one
  `<code>.zip` per language, matching the app's `typing-packs.json` URLs.
- Release tag naming is TBD (for example, `lang-packs-2`).
- Neural models are out of scope.
