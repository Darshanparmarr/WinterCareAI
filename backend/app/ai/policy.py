"""Item-condition rules shared by matching and priority analysis.

Some items may only be passed on in good enough condition. These rules are hard
constraints: stock that breaks them is never recommended, and the reason is shown.
"""

from app.models.enums import ItemCategory, ItemCondition

CONDITION_RANK: dict[ItemCondition, int] = {
    ItemCondition.FAIR: 0,
    ItemCondition.GOOD: 1,
    ItemCondition.LIKE_NEW: 2,
    ItemCondition.NEW: 3,
}

# Minimum condition per category, with the reason shown when stock falls short.
MINIMUM_CONDITION: dict[ItemCategory, tuple[ItemCondition, str]] = {
    ItemCategory.THERMAL_WEAR: (
        ItemCondition.LIKE_NEW,
        "Thermal wear is worn next to the skin, so only new or like-new sets are passed on (hygiene rule).",
    ),
    ItemCategory.SOCKS: (
        ItemCondition.LIKE_NEW,
        "Socks are worn next to the skin, so only new or like-new pairs are passed on (hygiene rule).",
    ),
    ItemCategory.HEATER: (
        ItemCondition.GOOD,
        "Room heaters must be in at least good working condition (safety rule).",
    ),
}

# Items that protect most directly against dangerous cold; the rest are accessories.
CORE_WARMTH_ITEMS = frozenset(
    {ItemCategory.BLANKET, ItemCategory.SLEEPING_BAG, ItemCategory.JACKET, ItemCategory.THERMAL_WEAR, ItemCategory.HEATER}
)


def condition_problem(category: ItemCategory, condition: ItemCondition) -> str | None:
    """Return why `condition` is not acceptable for `category`, or None if it is."""
    rule = MINIMUM_CONDITION.get(category)
    if rule and CONDITION_RANK[condition] < CONDITION_RANK[rule[0]]:
        return rule[1]
    return None
