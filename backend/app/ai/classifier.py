"""AI donation classification: free-text description -> structured items.

Rule-based natural-language parsing, in four steps:
1. find item mentions with a synonym lexicon (including local terms such as razai,
   monkey cap and muffler);
2. read the quantity written before the item ("15 warm blankets", "12 pairs of gloves",
   "a dozen socks") or straight after it ("blankets x 10");
3. read the condition from phrases near the item, otherwise from the whole description;
4. flag words that suggest damage.

When the donor has also filled in structured item lines, `classify_donation` compares the
two and reports where they agree or differ, so the reviewing admin sees what to check.
The confidence value is a heuristic agreement score, not a statistical probability.
"""

import re
from dataclasses import dataclass

from app.ai import ENGINE_VERSION
from app.core.enums import CATEGORY_LABELS, CONDITION_LABELS, ItemCategory, ItemCondition

# --- Lexicon -------------------------------------------------------------------------------

# English names of each category (also used by the request parser, request_parser.py).
ITEM_TERMS: dict[ItemCategory, tuple[str, ...]] = {
    ItemCategory.BLANKET: ("blanket", "quilt", "razai", "rajai", "comforter", "duvet"),
    ItemCategory.JACKET: ("jacket", "coat", "overcoat", "parka", "puffer", "windcheater"),
    ItemCategory.SWEATER: ("sweater", "jumper", "pullover", "cardigan", "hoodie", "sweatshirt"),
    ItemCategory.THERMAL_WEAR: ("thermal wear", "thermal", "inner wear", "innerwear", "long johns", "base layer"),
    ItemCategory.GLOVES: ("glove", "mitten"),
    ItemCategory.SOCKS: ("sock",),
    ItemCategory.WOOLLEN_CAP: ("woollen cap", "woolen cap", "monkey cap", "cap", "beanie", "balaclava", "hat"),
    ItemCategory.SCARF: ("scarf", "scarves", "shawl", "muffler"),
    ItemCategory.SLEEPING_BAG: ("sleeping bag",),
    ItemCategory.HEATER: ("room heater", "heater", "radiator", "blower"),
}

_CATEGORY_OF: dict[str, ItemCategory] = {term: category for category, terms in ITEM_TERMS.items() for term in terms}


def _term_pattern(term: str) -> str:
    words = [re.escape(word) for word in term.split()]
    return r"[\s-]*".join(words) + r"(?:e?s)?"  # "inner wear" also matches "inner-wear"; plurals


_ITEM_RE = re.compile(
    r"\b(" + "|".join(_term_pattern(t) for t in sorted(_CATEGORY_OF, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

_CONDITION_PATTERNS: list[tuple[ItemCondition, re.Pattern]] = [
    # Order matters: longer, more specific phrases claim their text first.
    (
        ItemCondition.LIKE_NEW,
        re.compile(
            r"\b(?:like[\s-]new|as[\s-]new|barely used|hardly used|gently used|lightly used|"
            r"used (?:only )?(?:a few times|once|twice|a couple of times)|excellent condition|mint condition)\b",
            re.IGNORECASE,
        ),
    ),
    (
        ItemCondition.NEW,
        re.compile(r"\b(?:brand[\s-]new|new with tags|with tags|never used|unused|unopened|sealed|new(?!\s+delhi))\b", re.IGNORECASE),
    ),
    (
        ItemCondition.FAIR,
        re.compile(
            r"\b(?:well[\s-]worn|fair condition|some wear|heavily used|worn|faded|pilled|"
            r"(?<!years\s)(?<!year\s)old(?![\s-]*(?:age|people|persons|men|women|folks?|citizens|home)))\b",
            re.IGNORECASE,
        ),
    ),
    (
        ItemCondition.GOOD,
        re.compile(
            r"\b(?:good (?:condition|shape|quality)|working condition|works (?:well|fine)|well[\s-]maintained|"
            r"dry[\s-]cleaned|washed|clean(?:ed)?|used)\b",
            re.IGNORECASE,
        ),
    ),
]

_DAMAGE_RE = re.compile(
    r"\b(?:torn|tears?|holes?|ripped|damaged|broken|stain(?:s|ed)?|not working|mou?ldy?|damp|burnt)\b", re.IGNORECASE
)

# Separates one item's phrase from the next: "..., and 5 sweaters".
_BOUNDARY_RE = re.compile(r",|;|\.|&|\band\b|\bplus\b|\balso\b", re.IGNORECASE)

_NUMBER_WORDS = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
    "couple": 2, "pair": 1, "dozen": 12,
}
_TENS = {"twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"}
# Words that make a count uncertain ("a few blankets", "2 boxes of blankets").
_VAGUE_WORDS = {"few", "some", "several", "many", "lots", "lot", "bunch", "box", "boxes", "bag", "bags", "pile", "number", "sack", "sacks"}
# A number followed by one of these is a measurement, not a count ("-10 °C", "5 years").
_UNIT_WORDS = {"c", "kg", "kgs", "km", "cm", "inch", "inches", "year", "years", "yrs", "month", "months", "degree", "degrees", "litre", "litres", "%"}
_STOP_TOKENS = {",", ";", ".", "&", "and", "plus", "also", "with"}
_MAX_LOOKBACK = 5
_TOKEN_RE = re.compile(r"[-−]?\d+(?:\.\d+)?|[a-z']+|[,;.&%]", re.IGNORECASE)
_AFTER_QUANTITY_RE = re.compile(r"^\s*(?:[:×x*=-]|\()?\s*(\d{1,5})\b(?!\s*(?:°|kg|km|cm|%|years?))", re.IGNORECASE)
_MAX_QUANTITY = 10_000


# --- Parsing -------------------------------------------------------------------------------


@dataclass
class ParsedItem:
    category: ItemCategory
    quantity: int | None
    condition: ItemCondition | None
    evidence: str


@dataclass
class _Mention:
    category: ItemCategory
    start: int
    end: int
    quantity: int | None = None
    quantity_start: int | None = None


def _number_value(tokens: list[str], index: int) -> int | None:
    """Value of the number at tokens[index], handling 'twenty five' and 'two dozen'."""
    token = tokens[index].lower()
    if re.fullmatch(r"\d+", token):
        value = int(token)
    elif token in _NUMBER_WORDS:
        value = _NUMBER_WORDS[token]
        previous = tokens[index - 1].lower() if index > 0 else ""
        if token == "dozen" and (re.fullmatch(r"\d+", previous) or previous in _NUMBER_WORDS):
            value = 12 * (int(previous) if previous.isdigit() else _NUMBER_WORDS[previous])
        elif token == "hundred" and previous in _NUMBER_WORDS and previous not in {"dozen", "pair", "couple"}:
            value = 100 * _NUMBER_WORDS[previous]
        elif token not in _TENS and previous in _TENS:
            value += _NUMBER_WORDS[previous]
    else:
        return None
    return value if 0 < value <= _MAX_QUANTITY else None


def _quantity_before(segment: str) -> tuple[int | None, int | None]:
    """Find the count written just before an item noun. Returns (quantity, offset in segment)."""
    matches = list(_TOKEN_RE.finditer(segment))
    tokens = [m.group(0) for m in matches]
    for steps, index in enumerate(range(len(tokens) - 1, -1, -1)):
        token = tokens[index].lower()
        if steps >= _MAX_LOOKBACK or token in _STOP_TOKENS or token in _VAGUE_WORDS:
            return None, None
        if token.startswith(("-", "−")) or "." in token:
            continue  # negative or decimal: a measurement such as "-10"
        following = tokens[index + 1].lower() if index + 1 < len(tokens) else ""
        if following in _UNIT_WORDS:
            continue
        if token in ("a", "an") and following in _VAGUE_WORDS:
            return None, None
        value = _number_value(tokens, index)
        if value is not None:
            # "twenty five" / "two dozen": the quantity phrase starts one word earlier.
            previous = tokens[index - 1].lower() if index > 0 else ""
            combined = (previous.isdigit() or previous in _NUMBER_WORDS) and (
                token in {"dozen", "hundred"} or (previous in _TENS and token not in _TENS)
            )
            return value, matches[index - 1 if combined else index].start()
    return None, None


def _find_mentions(text: str) -> list[_Mention]:
    mentions: list[_Mention] = []
    for match in _ITEM_RE.finditer(text):
        term = re.sub(r"[\s-]+", " ", match.group(1).lower())
        category = _CATEGORY_OF.get(term) or _CATEGORY_OF.get(re.sub(r"e?s$", "", term)) or _CATEGORY_OF.get(term.rstrip("s"))
        if category is None:
            continue
        previous = mentions[-1] if mentions else None
        gap = text[previous.end : match.start()] if previous else ""
        # "thermal inner-wear" is one mention, not two.
        if previous and previous.category == category and len(gap.split()) <= 1 and not re.search(r"\d|,|;", gap):
            previous.end = match.end()
            continue
        mentions.append(_Mention(category, match.start(), match.end()))

    for i, mention in enumerate(mentions):
        lower = mentions[i - 1].end if i > 0 else 0
        quantity, offset = _quantity_before(text[lower : mention.start])
        if quantity is not None:
            mention.quantity, mention.quantity_start = quantity, lower + offset
        else:
            upper = mentions[i + 1].start if i + 1 < len(mentions) else len(text)
            after = _AFTER_QUANTITY_RE.match(text[mention.end : upper])
            if after and 0 < int(after.group(1)) <= _MAX_QUANTITY:
                mention.quantity = int(after.group(1))
    return mentions


def _condition_mentions(text: str) -> list[tuple[int, ItemCondition]]:
    """(position, condition) for each condition phrase; each piece of text is claimed once."""
    claimed = [False] * len(text)
    found: list[tuple[int, ItemCondition]] = []
    for condition, pattern in _CONDITION_PATTERNS:
        for match in pattern.finditer(text):
            if any(claimed[match.start() : match.end()]):
                continue
            claimed[match.start() : match.end()] = [True] * (match.end() - match.start())
            found.append((match.start(), condition))
    return sorted(found)


def parse_description(text: str) -> tuple[list[ParsedItem], list[str], ItemCondition | None]:
    """Returns (items, damage words found, overall condition)."""
    mentions = _find_mentions(text)
    conditions = _condition_mentions(text)
    damage = sorted({m.group(0).lower() for m in _DAMAGE_RE.finditer(text)})

    # A condition stated for the whole donation ("..., all brand new") applies to items that
    # have none of their own. If the description mixes conditions, nothing is guessed.
    distinct = {c for _, c in conditions}
    overall: ItemCondition | None = distinct.pop() if len(distinct) == 1 else None

    # Each mention owns the text up to the last boundary before the next mention, so a condition
    # written after an item ("12 caps, brand new, and 3 blankets") stays with that item.
    splits = [0]
    for previous, mention in zip(mentions, mentions[1:]):
        start = mention.quantity_start if mention.quantity_start is not None else mention.start
        boundaries = list(_BOUNDARY_RE.finditer(text, previous.end, start))
        splits.append(boundaries[-1].start() if boundaries else start)
    splits.append(len(text))

    grouped: dict[tuple[ItemCategory, ItemCondition | None], ParsedItem] = {}
    for i, mention in enumerate(mentions):
        own = [c for position, c in conditions if splits[i] <= position < splits[i + 1]]
        condition = own[0] if own else overall
        evidence = text[mention.quantity_start if mention.quantity_start is not None else mention.start : mention.end].strip()
        key = (mention.category, condition)
        if key in grouped:
            item = grouped[key]
            if mention.quantity is not None:
                item.quantity = (item.quantity or 0) + mention.quantity
            item.evidence += f"; {evidence}"
        else:
            grouped[key] = ParsedItem(mention.category, mention.quantity, condition, evidence)
    return list(grouped.values()), damage, overall


# --- Classification ----------------------------------------------------------------------


def _item_dict(item: ParsedItem) -> dict:
    return {
        "category": item.category.value,
        "label": CATEGORY_LABELS[item.category],
        "quantity": item.quantity,
        "condition": item.condition.value if item.condition else None,
        "condition_label": CONDITION_LABELS[item.condition] if item.condition else None,
        "evidence": item.evidence,
    }


def classify_donation(description: str, lines: list[tuple[ItemCategory, ItemCondition, int]] | None = None) -> dict:
    """Classify a donation description.

    Without `lines` (a live preview while the donor types) the result describes what was
    understood. With `lines` (the donor's structured entry) it also checks that the two agree.
    """
    items, damage, overall = parse_description(description)
    warnings = [f'Mentions possible damage ("{", ".join(damage)}"). Inspect the items before approving.'] if damage else []
    result = {
        "engine": ENGINE_VERSION,
        "items": [_item_dict(item) for item in items],
        "overall_condition": overall.value if overall else None,
        "warnings": warnings,
        "checks": [],
    }

    if not items:
        result.update(
            status="unclear",
            confidence=0.0,
            summary="No winter items were recognised in the description. Check it manually.",
        )
        return result

    if lines is None:
        scores = [0.5 + (0.3 if i.quantity else 0) + (0.2 if i.condition else 0) for i in items]
        confidence = sum(scores) / len(scores) - (0.1 if damage else 0)
        complete = all(i.quantity and i.condition for i in items)
        result.update(
            status="parsed" if complete and not damage else "review",
            confidence=round(max(min(confidence, 0.99), 0.05), 2),
            summary=f"Recognised {len(items)} item type{'s' if len(items) != 1 else ''}."
            + ("" if complete else " Some quantities or conditions were not stated."),
        )
        return result

    # Compare per category: the description vs the structured lines.
    described: dict[ItemCategory, list[ParsedItem]] = {}
    for item in items:
        described.setdefault(item.category, []).append(item)
    listed: dict[ItemCategory, list[tuple[ItemCondition, int]]] = {}
    for category, condition, quantity in lines:
        listed.setdefault(ItemCategory(category), []).append((ItemCondition(condition), quantity))

    checks: list[dict] = []
    scores: list[float] = []
    for category, entries in listed.items():
        label = CATEGORY_LABELS[category]
        listed_quantity = sum(q for _, q in entries)
        mentioned = described.get(category)
        if not mentioned:
            checks.append({"category": category.value, "level": "warning", "message": f"{label} ({listed_quantity}) are listed but not mentioned in the description."})
            scores.append(0.3)
            continue

        score = 1.0
        known = [m.quantity for m in mentioned if m.quantity is not None]
        if not known:
            checks.append({"category": category.value, "level": "info", "message": f"{label}: the description does not state a quantity."})
            score -= 0.25
        elif sum(known) != listed_quantity:
            checks.append(
                {
                    "category": category.value,
                    "level": "warning",
                    "message": f"{label}: the description says {sum(known)}, but {listed_quantity} are listed.",
                }
            )
            score -= 0.5

        described_conditions = {m.condition for m in mentioned if m.condition}
        listed_conditions = {c for c, _ in entries}
        if described_conditions and not listed_conditions <= described_conditions:
            said = " / ".join(CONDITION_LABELS[c].lower() for c in sorted(described_conditions, key=list(ItemCondition).index))
            form = " / ".join(CONDITION_LABELS[c].lower() for c in sorted(listed_conditions, key=list(ItemCondition).index))
            checks.append(
                {
                    "category": category.value,
                    "level": "warning",
                    "message": f"{label}: the description suggests {said}, but the form says {form}.",
                }
            )
            score -= 0.3
        if score == 1.0:
            checks.append({"category": category.value, "level": "ok", "message": f"{label}: quantity and condition match the description."})
        scores.append(max(score, 0.0))

    for category, mentioned in described.items():
        if category not in listed:
            quantity = sum(m.quantity or 0 for m in mentioned)
            amount = f" ({quantity})" if quantity else ""
            checks.append(
                {
                    "category": category.value,
                    "level": "warning",
                    "message": f"The description also mentions {CATEGORY_LABELS[category].lower()}{amount}, which are not in the item list.",
                }
            )

    unlisted = sum(1 for c in described if c not in listed)
    confidence = sum(scores) / len(scores) - 0.15 * unlisted - (0.1 if damage else 0)
    issues = sum(1 for c in checks if c["level"] == "warning") + len(warnings)
    result.update(
        checks=checks,
        status="consistent" if issues == 0 else "review",
        confidence=round(max(min(confidence, 0.99), 0.05), 2),
        summary="The description matches the listed items."
        if issues == 0
        else f"{issues} point{'s' if issues != 1 else ''} to check before approving.",
    )
    return result
