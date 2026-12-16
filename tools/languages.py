"""Per-language configuration for the MTKB build pipeline.

Alphabet specification is an explicit lowercase string of allowed characters.
Before tokenization, corpus text is NFC-normalized and lowercased; apostrophe
variants are folded to ASCII apostrophe. Apostrophe is allowed inside a word
only (leading/trailing apostrophes are stripped). Tokenization matches runs
from this explicit alphabet only; it does not use str.isalpha, which is
important for Indic scripts where combining marks (Mn) are part of a word.

Optional `ignore_chars` are removed from the lowered/normalized line before
matching: Arabic harakat and tatweel, Urdu ZWNJ/ZWJ and bidi marks, and the
combining dot that str.lower() leaves after Turkish İ (U+0130 -> i + U+0307).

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

POLISH_ALPHABET = "abcdefghijklmnopqrstuvwxyząćęłńóśźż"

# Turkish a-z + ç ğ ı ö ş ü, plus â î û seen in loanwords/names.
TURKISH_ALPHABET = "abcçdefgğhıijklmnoöprsştuüvyzâîû"

INDONESIAN_ALPHABET = "abcdefghijklmnopqrstuvwxyz"

# Full lowercase precomposed Vietnamese alphabet: a-z, ă â đ ê ô ơ ư, and
# all tone-marked forms (NFC; lowercasing uses str.lower).
VIETNAMESE_ALPHABET = (
    "aàáảãạăằắẳẵặâầấẩẫậ"
    "b"
    "c"
    "dđ"
    "eèéẻẽẹêềếểễệ"
    "f"
    "g"
    "h"
    "iìíỉĩị"
    "j"
    "k"
    "l"
    "m"
    "n"
    "oòóỏõọôồốổỗộơờớởỡợ"
    "p"
    "q"
    "r"
    "s"
    "t"
    "uùúủũụưừứửữự"
    "v"
    "w"
    "x"
    "yỳýỷỹỵ"
    "z"
)

RUSSIAN_ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"

# Standard Arabic letters plus hamza forms. Harakat and tatweel are removed
# via ignore_chars rather than tokenized.
ARABIC_ALPHABET = "ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي"
ARABIC_IGNORE_CHARS = "\u0640\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0653\u0654\u0655\u0670"

# Urdu letters plus standard Arabic letters and hamza forms. ZWNJ/ZWJ and
# bidi marks are ignored (removed), as are Arabic harakat/tatweel.
URDU_ALPHABET = ARABIC_ALPHABET + "پٹچڈڑژگکںھہیےۃ"
URDU_IGNORE_CHARS = ARABIC_IGNORE_CHARS + "\u200c\u200d\u200e\u200f"

# Devanagari independent vowels, consonants, matras/vowel signs and marks.
# Nukta consonants (क़ ख़ ग़ ज़ ड़ ढ़ फ़ य़) normalize under NFC to base
# consonant + nukta (U+093C), so both are represented in this explicit set.
# ऑ and ॉ are included for common Hindi loanwords. Danda (।) and digits are
# intentionally excluded.
HINDI_ALPHABET = (
    "अआइईउऊऋएऐओऔऑ"
    "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह"
    "ािीुूृेैोौॉ"
    "ंँः़्"
)

# Bengali independent vowels, consonants, vowel signs and marks. ড় ঢ় য়
# normalize under NFC to base consonant + nukta (U+09BC). Khanda ta (ৎ),
# au length mark (ৗ), anusvara/chandrabindu/visarga/virama are included.
BENGALI_ALPHABET = (
    "অআইঈউঊঋএঐওঔ"
    "কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহ"
    "ািীুূৃেৈোৌ"
    "ংঁঃ্ৎ"
    "়ৗ"
)


def _leipzig(name, sha256=None):
    return {
        "name": name,
        "url": f"https://downloads.wortschatz-leipzig.de/corpora/{name}.tar.gz",
        "license": "CC BY 4.0",
        "attribution": (
            "Leipzig Corpora Collection, Universität Leipzig: "
            f"{name} (CC BY 4.0), https://wortschatz-leipzig.de"
        ),
        "sha256": sha256,
    }


def _language(code, name, alphabet, corpora, min_pair=20, ignore_chars=""):
    cfg = {
        "code": code,
        "name": name,
        "alphabet": alphabet,
        "alphabet_kind": "explicit",
        "lowercase": True,
        "normalize": "NFC",
        "max_words": 150_000,
        "min_word_count": 3,
        "max_bytes": 10_000_000,
        "min_pair": min_pair,
        "max_pairs": READER_MAX_PAIRS,
        "corpora": corpora,
    }
    if ignore_chars:
        cfg["ignore_chars"] = ignore_chars
    return cfg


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
    "pl": _language("pl", "Polish", POLISH_ALPHABET, [
        _leipzig("pol_news_2024_1M", "60f79d00b23afbeb48e9350937cb9c748b73d9a9ff6e7a06ea5197adca58762d"),
        _leipzig("pol-com_web_2018_1M", "8882edd76dce9bc85dfc0c44d21866c37eabc6b4ec0a29dffca912b8ccc354c5"),
    ]),
    "tr": _language("tr", "Turkish", TURKISH_ALPHABET, [
        _leipzig("tur_news_2024_1M", "7f4ba999f97ae0637c9ba1d49e09e317cd3e5c0700779b2ed1479f3d83319910"),
        _leipzig("tur-tr_web_2019_1M", "5b7c6e5feb94f93cda6bfe4c3339993ddde12a0cbdb4306979ff4c913a4bcd25"),
    ], ignore_chars="\u0307"),
    "id": _language("id", "Indonesian", INDONESIAN_ALPHABET, [
        _leipzig("ind_news_2024_1M", "9c836eaa9847b90896bce3467f2ef23ce10eaa327b562bdefcaf32aa759feedd"),
        _leipzig("ind-com_web_2018_1M", "3c1d92bc65f37965a885fe4e4d7ad7859dfcc8cdbae76d41213c5df88aac4595"),
    ]),
    "vi": _language("vi", "Vietnamese", VIETNAMESE_ALPHABET, [
        _leipzig("vie_news_2022_1M", "0f85f20b637f15f4fe2dac82b38ca96bcd4310b18187c50b73c9e6aa3dab5aef"),
        _leipzig("vie-vn_web_2015_1M", "14dd383d8870e3b0e4e54557dea7a335196d0d48696def4c866dbc62c62d842e"),
    ]),
    "ru": _language("ru", "Russian", RUSSIAN_ALPHABET, [
        _leipzig("rus_news_2024_1M", "7df13a6ba25c47fde0e156c1ef670fce7a86b126ee9ff9d7246ba840ef964242"),
        _leipzig("rus_web_2002_1M", "59762f8d7d33983b9c67a0f8f2d73f4b09498b76193014996d1759ebbfafd61f"),
    ]),
    "ar": _language("ar", "Arabic", ARABIC_ALPHABET, [
        _leipzig("ara_news_2022_1M", "507bad9a842ec48d91f7843b7ff198a7d222357972c591567c7ea2acc8fb5a5a"),
        _leipzig("ara-eg_web_2015_300K", "bc4e0bfcf784dd298042e31d367767fe2aca9096692f938591162b1fd03121f5"),
    ], ignore_chars=ARABIC_IGNORE_CHARS),
    "hi": _language("hi", "Hindi", HINDI_ALPHABET, [
        _leipzig("hin_news_2022_1M", "4c66f96c4e99e1d4277f183320457acae0597f4d314243e65ec371059eecec63"),
        _leipzig("hin-in_web_2015_1M", "bf83e5687418a9e9adc786d3187a65cd7d4a26b5e88635dfa252b698dd98e1eb"),
    ]),
    "bn": _language("bn", "Bengali", BENGALI_ALPHABET, [
        _leipzig("ben_newscrawl_2017_1M", "02344cb5609ec8ee227ac66758b2ec193d9978db27044f95c2dd83957da36dbb"),
        _leipzig("ben-bd_web_2017_1M", "720066a7ad05432fde104dc03171e8b49d559f6c8135039e69f7fc93bb1d4347"),
    ], min_pair=10),
    "ur": _language("ur", "Urdu", URDU_ALPHABET, [
        _leipzig("urd_newscrawl_2016_1M", "a08b70f8fa8415a9892320b5e7bf2809c5071fd668a417d055681f0e0c2b06fe"),
        _leipzig("urd-in_web_2015_100K", "b6eaf8e70a1b491085154cd4eb0773749b358dd54fed9bc3c64257cf88c44e4b"),
    ], min_pair=10, ignore_chars=URDU_IGNORE_CHARS),
}


def language_config(code):
    try:
        return LANGUAGES[code]
    except KeyError:
        raise SystemExit(f"unknown language code: {code} (configured: {', '.join(sorted(LANGUAGES))})")
