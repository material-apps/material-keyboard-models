# Language model build plan

## Status

Material Keyboard typing model format (`.mtkb`, MTKB v1) pipeline is
implemented (`tools/build_mtkb.py`, `tools/languages.py`,
`tools/package_pack.py`, `.github/workflows/build-packs.yml`). All ten target
languages (`nl`, `pl`, `tr`, `id`, `vi`, `ru`, `ar`, `hi`, `bn`, `ur`) are
configured with SHA-256-pinned Leipzig corpora and published in release
`lang-packs-3` (20 assets: `<code>.zip` and `<code>.manifest.json` per
language). The earlier Dutch pilot release `lang-packs-2` remains unchanged.

The format is NOT AOSP BinaryDictionary-compatible; the `MTKB` magic header
distinguishes it.

## Target languages

All ten target/new languages are built:

`nl`, `pl`, `tr`, `id`, `vi`, `ru`, `ar`, `hi`, `bn`, `ur`

The six existing packs (`es`, `de`, `fr`, `it`, `nb`, `pt`) remain Hex
originals hosted by the app repository for now.

## Sources and pipeline

- Corpus sources: Leipzig Corpora Collection (CC BY 4.0) and Wikipedia
  (CC BY-SA). All configured Dutch and target-language corpora are Leipzig
  sentence archives under CC BY 4.0; each config records URL, license,
  attribution, and a SHA-256 archive pin. A workflow run fails if a downloaded
  archive does not match its pin.
- The workflow prefers each archive's `<corpus>-sentences.txt` file (falling
  back to `*-sentences.txt` or `*sentences*.txt`) so a multi-file archive does
  not feed non-sentence files to the builder.
- Corpus sentence files are `id<TAB>sentence` (numeric prefix stripped).
  Text is NFC-normalized and lowercased; tokenization matches only the
  explicit lowercase alphabet for each language (no `str.isalpha`).
- Alphabet/tokenization choices:
  - `nl`: Dutch/Latin accents + ligatures, internal apostrophe.
  - `pl`: a-z + ą ć ę ł ń ó ś ź ż; no apostrophe.
  - `tr`: a-z + ç ğ ı ö ş ü, plus â î û (loanwords/names); U+0307 left by
    lowercasing `İ` is removed so `İstanbul` tokenizes as `istanbul`.
  - `id`: a-z only.
  - `vi`: full 93-character lowercase precomposed Vietnamese set (a-z, ă â
    đ ê ô ơ ư, all tone-marked forms), NFC + `str.lower()`.
  - `ru`: а-я + ё.
  - `ar`: Arabic base letters + hamza forms (أ إ آ ؤ ئ ء) and ة ى; harakat
    and tatweel are removed before matching.
  - `ur`: Urdu letters (پ چ ژ گ ٹ ڈ ڑ ں ھ ہ ے ۃ etc.) plus standard Arabic
    letters/hamza forms; ZWNJ/ZWJ and bidi marks are removed (ignored, not
    separators), as are harakat/tatweel.
  - `hi`: explicit Devanagari independent vowels, consonants, matras/vowel
    signs and combining marks (including nukta `़`, virama, anusvara,
    candrabindu, visarga); nukta consonants normalize to base+nukta under NFC;
    `ऑ`/`ॉ` added for common loanwords; danda and digits excluded.
  - `bn`: explicit Bengali vowels, consonants, vowel signs and marks (including
    nukta `়`, khanda ta `ৎ`, au length mark `ৗ`); `ড় ঢ় য়` normalize to
    base+nukta under NFC; digits excluded.
- The builder counts unigrams, filters by `min_word_count` (3) and top
  `max_words` (150,000), then counts line-internal bigrams whose words are
  both in the vocabulary. Rare pairs are pruned periodically only if the pair
  table grows large, then filtered by `min_pair` (5 for all languages,
  including `bn` and `ur`).
- Pair selection no longer uses upstream Hex's positive-gain threshold, which
  discarded frequent structural pairs whose conditional probability was close
  to their unigram prior. Every pair with count >= `min_pair` is kept by
  frequency descending (count desc, deterministic tie-break by word ids) up
  to the pair budget `(max_bytes - fixed - 64) // 5` (64-byte safety margin
  on top of exact layout accounting). Pair costs still encode conditional
  probability, so runtime ranking remains by P(word | previous).
- Word ordering/alphabet mapping and quantized costs mirror upstream Hex's
  `write_model()`: sorted Unicode scalars become codes `1..A`, base code is
  `NFD(c)[0]`, words sort by code bytes, costs are `-ln(p) * 8` rounded and
  clamped to 255. Word costs use `count(word)/total_tokens`; pair costs use
  `count(a,b)/count(a)` (conditional probability).
- First packs are `.mtkb`-only (a single `<code>.mtkb` per pack, no `.valid` or
  `.capitals` sidecars yet). Format is finalized as Material Keyboard typing
  model format (`.mtkb`, MTKB v1).

## Build status table

All statistics are from the pinned `lang-packs-3` build; `mtkb bytes` is the
model file size inside `<code>.zip`. Every language was published to release
`lang-packs-3`.

| Lang | Corpora (Leipzig IDs) | Sentences | Tokens | Alphabet | Vocab | Pairs | Pairs/word | Words w/ succ. | MTKB bytes | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| nl | nld_news_2024_1M, nld_wikipedia_2021_1M | 2,000,000 | 30,150,301 | 57 | 150,000 | 531,213 | 3.54 | 26.48% | 5,362,545 | built (published lang-packs-3) |
| pl | pol_news_2024_1M, pol-com_web_2018_1M | 2,000,000 | 28,398,190 | 35 | 150,000 | 643,889 | 4.29 | 46.54% | 5,859,370 | built (published lang-packs-3) |
| tr | tur_news_2024_1M, tur-tr_web_2019_1M | 2,000,000 | 28,755,638 | 32 | 150,000 | 628,839 | 4.19 | 37.57% | 5,848,443 | built (published lang-packs-3) |
| id | ind_news_2024_1M, ind-com_web_2018_1M | 2,000,000 | 31,249,582 | 26 | 125,572 | 692,602 | 5.52 | 29.38% | 5,518,631 | built (published lang-packs-3) |
| vi | vie_news_2022_1M, vie-vn_web_2015_1M | 2,000,000 | 49,858,171 | 93 | 47,449 | 644,099 | 13.57 | 29.97% | 3,919,624 | built (published lang-packs-3) |
| ru | rus_news_2024_1M, rus_web_2002_1M | 1,999,998 | 23,932,086 | 33 | 150,000 | 506,751 | 3.38 | 39.17% | 5,184,544 | built (published lang-packs-3) |
| ar | ara_news_2022_1M, ara-eg_web_2015_300K | 1,300,000 | 29,767,413 | 36 | 150,000 | 679,101 | 4.53 | 40.02% | 5,674,629 | built (published lang-packs-3) |
| hi | hin_news_2022_1M, hin-in_web_2015_1M | 1,999,991 | 32,607,104 | 61 | 114,536 | 579,296 | 5.06 | 34.08% | 4,665,540 | built (published lang-packs-3) |
| bn | ben_newscrawl_2017_1M, ben-bd_web_2017_1M | 1,999,988 | 25,495,704 | 60 | 150,000 | 606,950 | 4.05 | 27.84% | 5,550,013 | built (published lang-packs-3) |
| ur | urd_newscrawl_2016_1M, urd-in_web_2015_100K | 1,100,000 | 27,389,481 | 49 | 73,489 | 401,593 | 5.46 | 40.16% | 3,113,014 | built (published lang-packs-3) |

For `ur`, 49 alphabet symbols occurred in the selected vocabulary out of 50
configured. All other configured alphabets were fully used by the selected
vocabulary. For all languages the candidate pair set at `min_pair` 5 fit
inside the byte budget (pair-budget headroom ranged from 828,112 to
1,377,384 pairs).

## Size and model budgets

- Target up to ~10 MB per language (default config `max_bytes` 10,000,000;
  pair budget subtracts a 64-byte safety margin after fixed layout sizes).
- Reader caps: 250,000 words, 2,000,000 word pairs, 250 alphabet symbols,
  32,000,000-byte mapped model.
- Largest model so far: `pl` at 5,859,370 bytes (well under the 10 MB target);
  all models stay within reader caps.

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
  `lang-packs-3` only when `publish` is true, using `--clobber` to replace
  existing assets. URL pattern:
  `https://github.com/material-apps/material-keyboard-models/releases/download/lang-packs-3/<code>.zip`.
  The earlier `lang-packs-2` release is left untouched.
- `modelStats` includes successor coverage diagnostics (`wordsWithSuccessors`,
  `wordsWithSuccessorsPct`, average/median successors, top-followed words,
  sample top successors by cost) and budget headroom (`pairBudgetHeadroom`,
  `bytesHeadroom`).
- Neural models are out of scope.
