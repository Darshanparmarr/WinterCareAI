"""Bol ke bataiye ("say it and tell us"): a relief request said or typed in Hindi, Hinglish or
English -> a draft of the request form.

Organizations often describe a need the way they would say it on the phone:
"हमें 60 लोगों के लिए 40 कंबल चाहिए, तुरंत" or "shelter mein 35 bachche hain, 25 sweater
chahiye, jaldi". This parser reads such text, in Devanagari or Roman script or a mix of both,
and drafts:

- items and quantities: Hindi and Hinglish names (कंबल / kambal, रजाई / razai, मोजे / moze,
  दस्ताने / dastane, ...) alongside the donation classifier's English lexicon. Counts can be
  digits (Western or Devanagari) or number words in any of the three languages, including
  "दो सौ" (200), "डेढ़ सौ" (150) and "two dozen" (24);
- how many people are affected (लोग / log / people). Children, elderly people and so on are
  added up when no total is given. Families are reported but never turned into a head count;
- urgency from cue words (तुरंत / turant: critical; जल्दी / jaldi / urgent / aaj raat: high;
  ...), the city, and the kind of place (रैन बसेरा / night shelter, अनाथालय / orphanage, ...).

Rule-based and deterministic, like the rest of the engine. It only drafts: the organization
checks every field before submitting, and an administrator reviews the request as usual.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from app.ai import ENGINE_VERSION
from app.ai.classifier import ITEM_TERMS
from app.core.enums import CATEGORY_LABELS, ItemCategory, Urgency
from app.core.locations import all_cities

MAX_QUANTITY = 10_000
MAX_PEOPLE = 100_000
_MAX_LOOKBACK = 3  # words allowed between a number and its noun ("40 warm woollen blankets")

LANGUAGE_LABELS = {"hi": "Hindi", "hinglish": "Hinglish", "en": "English"}


# --- Normalisation and tokens ------------------------------------------------------------

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


_DROP = {"\u093c", "\u200c", "\u200d"}  # nukta, zero-width non-joiner and joiner


def _normalise_mapped(text: str) -> tuple[str, str, list[int]]:
    """(as written, normalised, position in "as written" of each normalised character).

    One spelling for the variants speech and keyboards produce: nukta dropped (ज़ -> ज,
    ड़ -> ड), chandrabindu written as anusvara (पाँच -> पांच), Devanagari digits as 0-9, and no
    zero-width joiners. The map lets evidence quote the words exactly as they were written.
    """
    written = unicodedata.normalize("NFC", text).replace("\u2019", "'")
    chars, origin = [], []
    for position, char in enumerate(written):
        if char in _DROP:
            continue
        chars.append("\u0902" if char == "\u0901" else char.translate(_DEVANAGARI_DIGITS))
        origin.append(position)
    return written, "".join(chars), origin


def normalise(text: str) -> str:
    return _normalise_mapped(text)[1]


# A Devanagari word is letters, vowel signs and virama; the danda (।) ends a sentence.
_WORD_CHARS = "\u0900-\u0963\u0971-\u097f"
_TOKEN_RE = re.compile(
    rf"\d{{1,3}}(?:,\d{{2,3}})+(?!\d)|\d+(?:\.\d+)?|[a-z]+(?:'[a-z]+)?|[{_WORD_CHARS}]+|[,;.!?।॥|&:×*=°%-]",
    re.IGNORECASE,
)


@dataclass
class Token:
    text: str
    key: str  # lower case, for lookups
    start: int
    end: int

    @property
    def is_punct(self) -> bool:
        return not (self.key[0].isalnum() or "\u0900" <= self.key[0] <= "\u097f")

    @property
    def is_devanagari(self) -> bool:
        return "\u0900" <= self.key[0] <= "\u097f"

    @property
    def is_latin_word(self) -> bool:
        return self.key[0].isascii() and self.key[0].isalpha()


def tokenise(text: str) -> list[Token]:
    return [Token(m.group(0), m.group(0).lower(), m.start(), m.end()) for m in _TOKEN_RE.finditer(text)]


def _phrase(term: str) -> tuple[str, ...]:
    return tuple(t.key for t in tokenise(normalise(term)))


# --- Lexicons -----------------------------------------------------------------------------

# Hindi (Devanagari) and Hinglish (Roman) names, with the plural and oblique forms speech gives.
_HINDI_ITEMS: dict[ItemCategory, tuple[str, ...]] = {
    ItemCategory.BLANKET: (
        "कंबल", "कम्बल", "कंबलों", "कम्बलों", "रजाई", "रजाइयां", "रजाईयां", "रजाइयों", "लिहाफ", "ब्लैंकेट", "ब्लैंकेटों",
        "kambal", "kambalon", "kambalo", "kambel", "kammal", "razai", "rajai", "razaiyan", "rajaiyan", "razaiyon",
        "rajaiyon", "lihaf", "lihaaf",
    ),
    ItemCategory.JACKET: ("जैकेट", "जैकेटें", "जैकेटों", "जेकेट", "कोट", "कोटों", "jaiket", "jacketein", "jacketen"),
    ItemCategory.SWEATER: ("स्वेटर", "स्वेटरों", "स्वेटरें", "sweter", "swetar", "svetar", "sweateron"),
    ItemCategory.THERMAL_WEAR: ("थर्मल", "इनर", "इनरवियर", "इनर वियर"),
    ItemCategory.GLOVES: ("दस्ताने", "दस्तानों", "ग्लव्स", "dastane", "dastaane", "dastano", "dastanon"),
    ItemCategory.SOCKS: (
        "मोजे", "मोजों", "जुराब", "जुराबें", "जुराबों", "सॉक्स", "moze", "moje", "maoze", "mauze", "mozon", "mojon",
        "jurab", "juraab", "jurabein", "jurabe",
    ),
    ItemCategory.WOOLLEN_CAP: ("टोपी", "टोपियां", "टोपियों", "मंकी कैप", "कैप", "topi", "topiyan", "topiya", "topiyon"),
    ItemCategory.SCARF: ("मफलर", "मफलरों", "शॉल", "शाल", "शालें", "स्कार्फ", "mafler", "shaal", "shawlein"),
    ItemCategory.SLEEPING_BAG: ("स्लीपिंग बैग", "स्लीपिंग बैगों"),
    ItemCategory.HEATER: ("हीटर", "हीटरों", "रूम हीटर"),
}

# "Warm clothes" in general: too vague to become an item line, so the organization is asked.
_GENERIC_CLOTHES = (
    "गरम कपडे", "गर्म कपडे", "ऊनी कपडे", "कपडे", "garam kapde", "garm kapde", "ooni kapde", "kapde", "kapda",
    "warm clothes", "warm clothing", "woollens", "woolens", "winter clothes", "winter clothing",
)

TOTAL, CHILDREN, ELDERLY, WOMEN, MEN, WORKERS, FAMILIES = (
    "people", "children", "elderly", "women", "men", "workers", "families",
)
_PEOPLE: dict[str, tuple[str, ...]] = {
    TOTAL: (
        "लोग", "लोगों", "व्यक्ति", "आदमी", "जन", "log", "logon", "logo", "logoan", "vyakti", "aadmi", "admi",
        "people", "persons", "person", "individuals",
    ),
    CHILDREN: (
        "बच्चे", "बच्चों", "बच्चियां", "bachche", "bacche", "bachhe", "bachon", "bachchon", "bacchon", "bachhon",
        "children", "kids", "child", "infants", "babies",
    ),
    ELDERLY: ("बुजुर्ग", "बुजुर्गों", "buzurg", "bujurg", "buzurgon", "bujurgon", "elderly", "elders", "seniors", "senior citizens"),
    WOMEN: ("महिलाएं", "महिलाओं", "औरतें", "औरतों", "mahilayen", "mahilaen", "mahilaon", "aurten", "aurtein", "auraten", "women"),
    MEN: ("पुरुष", "पुरुषों", "purush", "men"),
    WORKERS: ("मजदूर", "मजदूरों", "mazdoor", "majdoor", "mazdooron", "majdooron", "labourers", "laborers", "workers"),
    FAMILIES: (
        "परिवार", "परिवारों", "घर", "घरों", "parivar", "parivaar", "parivaron", "parivaaron", "ghar", "gharon",
        "families", "family", "households", "household",
    ),
}
_GROUP_WORDS = {CHILDREN: "children", ELDERLY: "elderly people", WOMEN: "women", MEN: "men", WORKERS: "workers"}

# Cue words, least to most urgent. Phrases that say there is no hurry are read first and claim
# their words, so "koi jaldi nahi" is low, not high.
_URGENCY_CUES: list[tuple[Urgency, tuple[str, ...]]] = [
    (
        Urgency.LOW,
        (
            "कोई जल्दी नहीं", "जल्दी नहीं", "जब भी", "koi jaldi nahi", "koi jaldi nahin", "jaldi nahi", "jaldi nahin",
            "jab bhi", "no rush", "no hurry", "not urgent", "whenever",
        ),
    ),
    (
        Urgency.CRITICAL,
        (
            "तुरंत", "तुरन्त", "फौरन", "अभी के अभी", "इमरजेंसी", "आपातकाल", "आपात", "जान का खतरा", "जान को खतरा",
            "turant", "turat", "fauran", "foran", "abhi ke abhi", "emergency", "aapatkal", "jaan ka khatra",
            "jaan ko khatra", "immediately", "right now", "life threatening", "life-threatening", "critical",
        ),
    ),
    (
        Urgency.HIGH,
        (
            "जल्दी", "जल्द", "अर्जेंट", "आज रात", "आज ही", "बहुत जरूरी", "बहुत जरुरी", "jaldi", "jald", "urgent",
            "urgently", "aaj raat", "aaj hi", "bahut zaroori", "bahut jaruri", "bahut zaruri", "bahut jaroori",
            "tonight", "as soon as possible", "asap",
        ),
    ),
    (
        Urgency.MEDIUM,
        (
            "इस हफ्ते", "कुछ दिनों में", "जरूरी", "जरुरी", "is hafte", "kuch dino mein", "kuch dinon mein", "zaroori",
            "jaruri", "zaruri", "jaroori", "this week", "in a few days",
        ),
    ),
]
_URGENCY_ORDER = [Urgency.CRITICAL, Urgency.HIGH, Urgency.MEDIUM, Urgency.LOW]

# Kind of place -> (label, how the title says it).
_PLACES: list[tuple[str, str, tuple[str, ...]]] = [
    (
        "night shelter",
        "at a night shelter",
        (
            "रैन बसेरा", "रैन बसेरे", "रैनबसेरा", "रैनबसेरे", "आश्रय गृह", "rain basera", "rain basere", "rainbasera",
            "raen basera", "night shelter", "shelter home", "shelter",
        ),
    ),
    (
        "children's home",
        "at a children's home",
        ("अनाथालय", "बाल आश्रम", "बाल गृह", "anathalaya", "anathalay", "anath ashram", "bal ashram", "bal grih", "orphanage", "children's home"),
    ),
    (
        "old-age home",
        "at an old-age home",
        ("वृद्धाश्रम", "वृद्ध आश्रम", "vridh ashram", "vriddh ashram", "vriddhashram", "old age home", "old-age home"),
    ),
    ("slum settlement", "in a slum settlement", ("बस्ती", "झुग्गी", "झुग्गियों", "basti", "jhuggi", "jhuggiyon", "jhuggi jhopdi", "slum", "slums")),
    (
        "street or station",
        "on the streets",
        ("फुटपाथ", "सडक", "सडकों", "स्टेशन", "footpath", "sadak", "sadakon", "pavement", "street", "streets", "railway station"),
    ),
    ("relief camp", "at a relief camp", ("शिविर", "कैंप", "shivir", "relief camp", "camp")),
    ("school", "at a school", ("स्कूल", "विद्यालय", "vidyalaya", "school")),
]

# Hindi and Devanagari names of the supported cities (English names are matched as they are).
_CITY_ALIASES = {
    "Delhi": ("दिल्ली", "नई दिल्ली", "dilli", "new delhi", "nayi dilli", "nai dilli"),
    "Shimla": ("शिमला", "simla"),
    "Manali": ("मनाली",),
    "Dharamshala": ("धर्मशाला", "dharamsala"),
    "Srinagar": ("श्रीनगर",),
    "Jammu": ("जम्मू",),
    "Leh": ("लेह",),
    "Dehradun": ("देहरादून",),
    "Mussoorie": ("मसूरी", "masoori", "mussoori"),
    "Nainital": ("नैनीताल",),
    "Chandigarh": ("चंडीगढ", "चण्डीगढ"),
    "Lucknow": ("लखनऊ", "lakhnau", "lucknau"),
    "Jaipur": ("जयपुर",),
    "Gangtok": ("गंगटोक",),
    "Darjeeling": ("दार्जिलिंग", "darjiling"),
    "Shillong": ("शिलांग", "शिलॉन्ग"),
}

# Numbers. Values; ("x", n) multiplies what comes before ("do sau", "two dozen").
_NUMBERS: dict[str, float | tuple[str, int]] = {
    # English
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90, "a": 1, "an": 1,
    "hundred": ("x", 100), "thousand": ("x", 1000), "dozen": ("x", 12),
    # Hinglish
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhah": 6, "chhe": 6,
    "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "baarah": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnis": 19, "bees": 20, "pachchis": 25,
    "pachees": 25, "pachis": 25, "tees": 30, "chalis": 40, "chaalis": 40, "chalees": 40, "chaalees": 40, "pachas": 50, "pachaas": 50, "saath": 60,
    "sattar": 70, "assi": 80, "nabbe": 90, "dedh": 1.5, "dhai": 2.5, "dhaai": 2.5,
    "sau": ("x", 100), "hazaar": ("x", 1000), "hazar": ("x", 1000), "darjan": ("x", 12),
    # Hindi
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "छह": 6, "छः": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "पन्द्रह": 15, "सोलह": 16, "सत्रह": 17,
    "अठारह": 18, "उन्नीस": 19, "बीस": 20, "पच्चीस": 25, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60,
    "सत्तर": 70, "अस्सी": 80, "नब्बे": 90, "डेढ": 1.5, "ढाई": 2.5,
    "सौ": ("x", 100), "हजार": ("x", 1000), "दर्जन": ("x", 12),
}
# Number words that are also everyday words ("do" = do / two, "saath" = with / sixty): they
# count only right before the noun ("do kambal") or before a multiplier ("do sau").
_AMBIGUOUS_NUMBERS = {"a", "an", "do", "saath", "teen", "nau", "das", "chhe", "char"}
# After these, Roman "saath" is the postposition "with" ("bacchon ke saath", "hamare saath").
# (In Devanagari the two are different words: साथ "with", साठ "sixty".)
_BEFORE_WITH = set("ke unke inke uske iske mere tere hamare humare aapke apke sabke jinke".split())

# Words that may sit between a count and its noun.
_FILLERS = set(
    _phrase(" ".join((
        "garam garm गरम गर्म naye naya nayi नए नये नई ooni uni ऊनी mote mota मोटे moti achhe अच्छे saaf साफ "
        "bade बडे chhote छोटे beghar बेघर गरीब garib gareeb warm new woollen woolen thick heavy clean good extra "
        "homeless poor small little big young old pair pairs jodi jode जोडी जोडे set sets piece pieces pcs nag नग "
        "units unit lagbhag लगभग kareeb karib qareeb करीब about around approximately approx nearly almost over "
        "करीबन takreeban"
    )))
)
# A number before one of these measures something else: "-5 degree", "3 din", "10 baje", "5 saal".
_UNITS = set(
    _phrase(
        "degree degrees डिग्री c km kg kilo saal साल baje बजे ghante घंटे din दिन raat रात mahine महीने hafte "
        "हफ्ते years year months month days day nights night hours hour minutes minute"
    )
) | {"°", "%"}
# Words that end the search for a count before a noun: the number belongs to something else,
# or the amount is vague ("kuch kambal", "a few blankets").
_STOPS = _UNITS | set(
    _phrase(
        "aur और and tatha तथा evam एवं va व plus also bhi भी liye लिए ko को se से mein me में par पर for with "
        "in at to kuch कुछ bahut बहुत zyada jyada ज्यादा kai कई few some several many lot lots more"
    )
)
_SEPARATORS = {":", "-", "x", "×", "=", "*"}



def _index(lexicon: dict) -> dict[tuple[str, ...], object]:
    """{phrase tokens: value}, with English plurals ("blanket" -> "blankets", "boxes")."""
    out: dict[tuple[str, ...], object] = {}
    for value, terms in lexicon.items():
        for term in terms:
            words = _phrase(term)
            out.setdefault(words, value)
            if words and words[-1].isascii() and words[-1].isalpha():
                for suffix in ("s", "es"):
                    out.setdefault((*words[:-1], words[-1] + suffix), value)
    return out


_ITEM_INDEX = _index({category: ITEM_TERMS[category] + _HINDI_ITEMS[category] for category in ItemCategory})
_GENERIC_INDEX = _index({"generic": _GENERIC_CLOTHES})
_PEOPLE_INDEX = _index(_PEOPLE)
_URGENCY_INDEX = [(urgency, _index({urgency: cues})) for urgency, cues in _URGENCY_CUES]
_PLACE_INDEX = _index({label: terms for label, _, terms in _PLACES})
_PLACE_TITLE = {label: title for label, title, _ in _PLACES}
_CITY_INDEX = _index({city.name: (city.name, *_CITY_ALIASES.get(city.name, ())) for city in all_cities()})

# Roman-script Hindi words, to tell Hinglish from English when there is no Devanagari.
_HINGLISH_WORDS = set(
    (
        "hai hain hum hame hamein humein hamare humare hamari chahiye chaiye chahie ke ki ka liye aur mein ko bahut "
        "zaroorat jarurat zarurat thand thandi sardi kripya bhejiye bhejo dijiye dena hona raha rahe rahi wale wali "
        "yahan abhi bhi nahi nahin jaldi turant fauran log logon logo aadmi admi vyakti bachche bacche bachhe bachon "
        "bachchon bacchon bachhon buzurg bujurg buzurgon bujurgon mahilayen mahilaen mahilaon aurten aurtein auraten "
        "purush mazdoor majdoor mazdooron majdooron parivar parivaar parivaron parivaaron gharon garam ooni kapde"
    ).split()
) | {word for terms in _HINDI_ITEMS.values() for term in terms for word in _phrase(term) if word.isascii()}


# --- Matching -----------------------------------------------------------------------------


@dataclass
class _Match:
    start: int  # token indices [start, end)
    end: int
    value: object
    quantity: int | None = None
    count_span: tuple[int, int] | None = None  # token indices of the count, inclusive


def _find(tokens: list[Token], index: dict, taken: set[int] | None = None) -> list[_Match]:
    """Longest phrases first, each token used once (`taken` is shared across lexicons)."""
    taken = set() if taken is None else taken
    longest = max((len(p) for p in index), default=0)
    found: list[_Match] = []
    for length in range(longest, 0, -1):
        for i in range(len(tokens) - length + 1):
            span = range(i, i + length)
            if any(j in taken for j in span):
                continue
            value = index.get(tuple(tokens[j].key for j in span))
            if value is not None:
                found.append(_Match(i, i + length, value))
                taken.update(span)
    return sorted(found, key=lambda m: m.start)


def _number(token: Token) -> float | tuple[str, int] | None:
    key = token.key.replace(",", "")
    if key.isdigit():
        return int(key)
    if re.fullmatch(r"\d+\.\d+", key):
        return float(key)
    return _NUMBERS.get(token.key)


def _evaluate(values: list) -> int | None:
    """[2, ('x', 100)] -> 200, [20, 5] -> 25, [1.5, ('x', 100)] -> 150."""
    total, current = 0.0, 0.0
    for value in values:
        if isinstance(value, tuple):
            current = (current or 1) * value[1]
            if value[1] >= 1000:
                total, current = total + current, 0.0
        elif current and current % 10 == 0 and current < 100 and value < 10:
            current += value  # "twenty five", "bees paanch" is not said, but "forty two" is
        elif current >= 100 and value < 100:
            current += value  # "ek sau bees" (120)
        else:
            current = value  # "40 50" (40 to 50): keep the last number said
    result = total + current
    if result != int(result) or not 0 < result <= MAX_PEOPLE:
        return None
    return int(result)


def _count_before(tokens: list[Token], at: int, nouns: set[int], claimed: set[int]) -> tuple[int | None, int | None]:
    """The count said before the noun at token `at`: (value, index of its first token)."""
    j, skipped, unknown = at - 1, 0, 0
    while j >= 0 and skipped <= _MAX_LOOKBACK:
        token = tokens[j]
        if token.is_punct or token.key in _STOPS or j in nouns or j in claimed:
            return None, None
        if _number(token) is not None:
            first = j
            while first - 1 >= 0 and _number(tokens[first - 1]) is not None and first - 1 not in claimed:
                first -= 1
            run = tokens[first : j + 1]
            if len(run) == 1 and run[0].key in _AMBIGUOUS_NUMBERS:
                if unknown:
                    return None, None  # "please do send blankets"
                if run[0].key == "saath" and first > 0 and tokens[first - 1].key in _BEFORE_WITH:
                    return None, None  # "bacchon ke saath kambal": with, not sixty
            value = _evaluate([_number(t) for t in run])
            return (value, first) if value is not None else (None, None)
        if token.key not in _FILLERS:
            unknown += 1
        skipped += 1
        j -= 1
    return None, None


def _count_after(tokens: list[Token], at: int, nouns: set[int], claimed: set[int]) -> tuple[int | None, list[int]]:
    """A count said straight after the noun: "kambal 40", "blankets x 10", "कंबल - 40"."""
    j = at
    if j < len(tokens) and tokens[j].key in _SEPARATORS:
        j += 1
    run = []
    while j < len(tokens) and _number(tokens[j]) is not None and j not in claimed:
        run.append(j)
        j += 1
    if not run or (j < len(tokens) and (j in nouns or tokens[j].key in _UNITS)):
        return None, []  # "kambal 40 log ke liye": the 40 belongs to the people
    if len(run) == 1 and tokens[run[0]].key in _AMBIGUOUS_NUMBERS:
        return None, []
    return _evaluate([_number(tokens[k]) for k in run]), run


def _quantify(tokens: list[Token], matches: list[_Match]) -> None:
    """Give each item or people mention its count, each number used once."""
    nouns = {j for m in matches for j in range(m.start, m.end)}
    claimed: set[int] = set()
    for m in matches:
        value, first = _count_before(tokens, m.start, nouns, claimed)
        if value is not None:
            m.quantity, m.count_span = value, (first, m.start - 1)
            claimed.update(range(first, m.start))
    for m in matches:
        if m.quantity is None:
            value, used = _count_after(tokens, m.end, nouns, claimed)
            if value is not None:
                m.quantity, m.count_span = value, (used[0], used[-1])
                claimed.update(used)


@dataclass
class _Text:
    written: str  # as written (NFC)
    tokens: list[Token]  # tokens of the normalised text
    origin: list[int]  # normalised position -> position in `written`

    def quote(self, start: int, end: int) -> str:
        """The words of tokens [start, end) exactly as written."""
        return self.written[self.origin[self.tokens[start].start] : self.origin[self.tokens[end - 1].end - 1] + 1]

    def said(self, m: "_Match") -> str:
        """The words heard for a mention, with its count: "40 कंबल", "kambal 40"."""
        first, last = m.start, m.end - 1
        if m.count_span:
            first, last = min(first, m.count_span[0]), max(last, m.count_span[1])
        return self.quote(first, last + 1)


def _language(tokens: list[Token]) -> str:
    words = [t for t in tokens if not t.is_punct and not t.key.isdigit()]
    devanagari = sum(1 for t in words if t.is_devanagari)
    if words and devanagari / len(words) >= 0.3:
        return "hi"
    markers = sum(1 for t in words if t.is_latin_word and t.key in _HINGLISH_WORDS)
    return "hinglish" if markers >= 2 else "en"


# --- Draft --------------------------------------------------------------------------------


@dataclass
class _Draft:
    items: list[dict] = field(default_factory=list)
    people: int | None = None
    families: int | None = None
    people_evidence: list[str] = field(default_factory=list)
    people_word: str = "people"
    urgency: Urgency | None = None
    place: str | None = None


def _join(words: list[str]) -> str:
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def _title(draft: _Draft) -> str:
    labels = [item["label"] for item in draft.items]
    if not labels:
        things = "Winter items"
    elif len(labels) <= 3:
        things = _join([labels[0], *(label.lower() for label in labels[1:])])
    else:
        things = f"{labels[0]}, {labels[1].lower()} and {len(labels) - 2} more items"
    if draft.people:
        who = f" for {draft.people} {draft.people_word}"
    elif draft.families:
        who = f" for {draft.families} {'family' if draft.families == 1 else 'families'}"
    else:
        who = ""
    where = f" {_PLACE_TITLE[draft.place]}" if draft.place else ""
    title = f"{things}{who}{where}" if who or where else f"{things} needed"
    return title[:120]


def _summary(draft: _Draft, city: str | None, urgency_evidence: str | None) -> str:
    if draft.items:
        parts = [f"{i['quantity']} {i['label'].lower()}" if i["quantity"] else f"{i['label'].lower()} (how many not said)" for i in draft.items]
        sentence = f"Needs {_join(parts)}"
    else:
        sentence = "Needs winter items (not named)"
    if draft.people:
        sentence += f" for {draft.people} {draft.people_word}"
    elif draft.families:
        sentence += f" for {draft.families} {'family' if draft.families == 1 else 'families'}"
    if draft.place:
        sentence += f" {_PLACE_TITLE[draft.place]}"
    if city:
        sentence += f" in {city}"
    sentence += "."
    if draft.urgency:
        sentence += f" Urgency: {draft.urgency.value} (“{urgency_evidence}”)."
    return sentence


def parse_request(text: str) -> dict:
    """Draft a relief request from what an organization said or typed. Nothing is stored."""
    written, clean, origin = _normalise_mapped(text)
    tokens = tokenise(clean)
    source = _Text(written, tokens, origin)
    taken: set[int] = set()
    # Places and generic clothes first, so "children's home" is a place and "garam kapde" is
    # not read as an item; then items and people; urgency and cities on their own tokens.
    places = _find(tokens, _PLACE_INDEX, taken)
    generic = _find(tokens, _GENERIC_INDEX, taken)
    item_matches = _find(tokens, _ITEM_INDEX, taken)
    people_matches = _find(tokens, _PEOPLE_INDEX, taken)
    _quantify(tokens, sorted(item_matches + people_matches, key=lambda m: m.start))

    urgency_taken: set[int] = set()
    urgency_found: dict[Urgency, _Match] = {}
    for urgency, index in _URGENCY_INDEX:  # LOW first: "koi jaldi nahi" claims "jaldi"
        for m in _find(tokens, index, urgency_taken):
            urgency_found.setdefault(urgency, m)
    cities = _find(tokens, _CITY_INDEX, set())

    draft = _Draft(place=places[0].value if places else None)
    notes: list[str] = []

    # Items: one line per category; counts said twice for the same thing are added up.
    by_category: dict[ItemCategory, dict] = {}
    for m in item_matches:
        category: ItemCategory = m.value
        evidence = source.said(m)
        line = by_category.get(category)
        if line is None:
            by_category[category] = {
                "category": category.value,
                "label": CATEGORY_LABELS[category],
                "quantity": min(m.quantity, MAX_QUANTITY) if m.quantity else None,
                "evidence": evidence,
            }
        else:
            if m.quantity:
                line["quantity"] = min((line["quantity"] or 0) + m.quantity, MAX_QUANTITY)
            line["evidence"] += f"; {evidence}"
    draft.items = list(by_category.values())

    # People: a stated total wins; otherwise children, elderly people, ... are added up.
    totals = [m for m in people_matches if m.value == TOTAL and m.quantity]
    groups = [m for m in people_matches if m.value in _GROUP_WORDS and m.quantity]
    families = [m for m in people_matches if m.value == FAMILIES and m.quantity]
    counted = totals or groups
    if totals:
        draft.people = max(m.quantity for m in totals)
    elif groups:
        draft.people = min(sum(m.quantity for m in groups), MAX_PEOPLE)
        kinds = {m.value for m in groups}
        draft.people_word = _GROUP_WORDS[groups[0].value] if len(kinds) == 1 else "people"
    if families:
        draft.families = min(sum(m.quantity for m in families), MAX_PEOPLE)
    draft.people_evidence = [source.said(m) for m in sorted(counted + families, key=lambda m: m.start)]

    urgency_match = None
    for urgency in _URGENCY_ORDER:
        if urgency in urgency_found:
            draft.urgency, urgency_match = urgency, urgency_found[urgency]
            break
    urgency_evidence = source.quote(urgency_match.start, urgency_match.end) if urgency_match else None

    city = cities[0].value if cities else None
    if len({m.value for m in cities}) > 1:
        notes.append(f"More than one city was mentioned ({_join(sorted({m.value for m in cities}))}); {city} was chosen. Check the city.")

    # What the organization should check.
    if not draft.items:
        notes.append("No winter items were recognised. Add the items yourself.")
    missing = [i["label"].lower() for i in draft.items if not i["quantity"]]
    if missing:
        notes.append(f"No quantity was said for {_join(missing)}. Fill in how many are needed.")
    if generic:
        said = source.quote(generic[0].start, generic[0].end)
        notes.append(f"“{said}” (warm clothes) is too general to send. Choose the items, such as jackets or sweaters.")
    if draft.people is None and draft.families:
        notes.append(f"{draft.families} {'family' if draft.families == 1 else 'families'} were mentioned. Enter how many people that is.")
    if draft.urgency is None:
        notes.append("How urgent this is was not said. Choose the urgency.")

    language = _language(tokens)

    complete = bool(draft.items) and not missing and draft.urgency is not None
    score = (0.45 if draft.items else 0) + (0.25 * (1 - len(missing) / len(draft.items)) if draft.items else 0)
    score += (0.15 if draft.urgency else 0) + (0.15 if draft.people else 0)
    return {
        "engine": ENGINE_VERSION,
        "language": language,
        "language_label": LANGUAGE_LABELS[language],
        "items": draft.items,
        "people_affected": draft.people,
        "families": draft.families,
        "people_evidence": draft.people_evidence,
        "urgency": draft.urgency.value if draft.urgency else None,
        "urgency_evidence": urgency_evidence,
        "city": city,
        "city_evidence": source.quote(cities[0].start, cities[0].end) if cities else None,
        "place": draft.place,
        "title": _title(draft),
        "summary_en": _summary(draft, city, urgency_evidence),
        "notes": notes,
        "status": "unclear" if not draft.items else "parsed" if complete else "review",
        "confidence": round(max(min(score, 0.99), 0.05), 2),
    }
