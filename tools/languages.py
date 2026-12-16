"""Per-language configuration for the MTKB build pipeline.

Alphabet specification is an explicit lowercase string of allowed characters.
Before tokenization, corpus text is NFC-normalized and lowercased; apostrophe
variants are folded to ASCII apostrophe. Apostrophe is allowed inside a word
only (leading/trailing apostrophes are stripped).

Reader limits from the app's TypingModel.kt:
  words 1..250,000, pairs 0..2,000,000, alphabet 1..250,
  mapped model size 1..32,000,000 bytes.
"""

READER_MAX_WORDS = 250_000
READER_MAX_PAIRS = 2_000_000
READER_MAX_ALPHABET = 250
READER_MAX_BYTES = 32_000_000

# Latin letters used in Dutch, including common accents/diacritics and
# ligatures, plus apostrophe for forms such as "zo'n" and "d'r".
DUTCH_ALPHABET = (
    "abcdefghijklmnopqrstuvwxyz"
    "àáâãäåæçèéêëìíîïñòóôõöøùúûüýÿœ"
    "'"
)

LANGUAGES = {
    "nl": {
        "code": "nl",
        "name": "Dutch",
        "alphabet": DUTCH_ALPHABET,
        "alphabet_kind": "explicit",
        "lowercase": True,
        "normalize": "NFC",
        "max_words": 150_000,
        "min_word_count": 3,
        "max_bytes": 10_000_000,
        "min_pair": 20,
        "max_pairs": READER_MAX_PAIRS,
        "corpora": [
            {
                "name": "nld_news_2024_1M",
                "url": "https://downloads.wortschatz-leipzig.de/corpora/nld_news_2024_1M.tar.gz",
                "license": "CC BY 4.0",
                "attribution": (
                    "Leipzig Corpora Collection, Universität Leipzig: "
                    "nld_news_2024_1M (CC BY 4.0), "
                    "https://wortschatz-leipzig.de"
                ),
                "sha256": "1badc58eb5227580c03a75f5253ded10b78f1a0f67ba8f87d679891e88fbe394",
            },
            {
                "name": "nld_wikipedia_2021_1M",
                "url": "https://downloads.wortschatz-leipzig.de/corpora/nld_wikipedia_2021_1M.tar.gz",
                "license": "CC BY 4.0",
                "attribution": (
                    "Leipzig Corpora Collection, Universität Leipzig: "
                    "nld_wikipedia_2021_1M (CC BY 4.0), "
                    "https://wortschatz-leipzig.de"
                ),
                "sha256": "4205c6638ee85ab29644402d9237cd5d3df1ece4e152d1b453134fec80588aee",
            },
        ],
    },
}


def language_config(code):
    try:
        return LANGUAGES[code]
    except KeyError:
        raise SystemExit(f"unknown language code: {code} (configured: {', '.join(sorted(LANGUAGES))})")
