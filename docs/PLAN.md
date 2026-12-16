# Language model build plan

## Status

Material Keyboard typing model format (`.mtkb`, MTKB v1) pipeline is
implemented (`tools/build_mtkb.py`, `tools/languages.py`,
`tools/package_pack.py`, `.github/workflows/build-packs.yml`). The Dutch
(`nl`) pilot model has been built in GitHub Actions and published as release
assets; other target languages are not configured yet.

The format is NOT AOSP BinaryDictionary-compatible; the `MTKB` magic header
distinguishes it.

## Target languages

- Built pilot: `nl`
- Planned new packs: `id`, `hi`, `ar`, `tr`, `nl` (done), `ru`, `vi`, `bn`,
  `ur`, `pl`
- The six existing packs (`es`, `de`, `fr`, `it`, `nb`, `pt`) remain Hex
  originals hosted by the app repository for now.

## Sources and pipeline

- Corpus sources: Leipzig Corpora Collection (CC BY 4.0) and Wikipedia
  (CC BY-SA). Per-language configs record source URLs, licenses, attribution,
  and SHA-256 archive pins.
- Dutch config uses Leipzig `nld_news_2024_1M` and `nld_wikipedia_2021_1M`
  (both CC BY 4.0), pinned by SHA-256 in `tools/languages.py`. A workflow run
  fails if a downloaded archive does not match its pin.
- Corpus sentence files are `id<TAB>sentence` (numeric prefix stripped).
  Text is NFC-normalized and lowercased; the explicit alphabet includes Latin
  accents used in Dutch plus apostrophe. Apostrophes are folded to ASCII `'`
  and allowed inside a word only (leading/trailing ones are stripped).
- The builder counts unigrams, filters by `min_word_count` and top
  `max_words`, then counts line-internal bigrams whose words are both in the
  vocabulary. Rare pairs are pruned periodically only if the pair table grows
  large, then filtered by `min_pair`.
- Word ordering/alphabet mapping and quantized costs mirror upstream Hex's
  `write_model()`: sorted Unicode scalars become codes `1..A`, base code is
  `NFD(c)[0]`, words sort by code bytes, costs are `-ln(p) * 8` rounded and
  clamped to 255. Pair scoring uses
  `count(a,b) * ln((count(a,b)/count(a)) / (0.4 * count(b)/total))`, keeping
  positive-gain pairs best first within the `max_bytes` budget.
- First packs are `.mtkb`-only (a single `<code>.mtkb` per pack, no `.valid` or
  `.capitals` sidecars yet). Format is finalized as Material Keyboard typing
  model format (`.mtkb`, MTKB v1).

## Size and model budgets

- Target up to ~10 MB per language (default config `max_bytes` 10,000,000).
- Reader caps: 250,000 words, 2,000,000 word pairs, 250 alphabet symbols,
  32,000,000-byte mapped model.
- Dutch pilot result: 150,000 words (default `max_words`), 125,555 pairs,
  57-letter alphabet, 3,334,255-byte `nl.mtkb` (sha256
  `45eb11b2546491030d746d698f28019f51f0f5efa101300dbaf339082b064cad`),
  `nl.zip` 3,334,367 bytes (sha256
  `d305fd95e4f4100fba1579a5a8d950bbb76085238ed2d401edb55dc151baa3c9`),
  from 2,000,000 sentences / 30,150,301 tokens. `min_pair` is 20 and
  `min_word_count` is 3.

## Packaging and publication

- The matrix workflow is triggered manually with `workflow_dispatch`
  (`languages` input default `nl`, `publish` default `false`).
- Each job uploads artifact `typing-packs-<lang>` with `<lang>.mtkb`,
  `<lang>.zip`, `<lang>.manifest.json`, and `<lang>.stats.json`.
- Manifest fields include `code`, `name`, `engine` (`mtkb-v1`), `version`,
  `url`, `asset`, `sizeBytes`, `sha256` (of zip), `modelStats`, and `sources`
  with name/url/license/attribution/sha256. `modelStats` records `format`
  `mtkb`, format name, file `<lang>.mtkb`, and build statistics.
- Release assets `<lang>.zip` and `<lang>.manifest.json` are uploaded to tag
  `lang-packs-2` only when `publish` is true, using `--clobber` to replace
  existing assets. URL pattern:
  `https://github.com/material-apps/material-keyboard-models/releases/download/lang-packs-2/<code>.zip`.
- Neural models are out of scope.
