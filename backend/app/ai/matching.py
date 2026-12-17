"""AI donation-to-request matching: ranked, explained allocation recommendations.

How it works:
1. Open needs (request items not yet covered) are served in priority order, so the most
   urgent requests get first pick of scarce stock.
2. For each need, every eligible stock lot (same category, condition allowed, not rejected
   for this need before, stock left) gets a match score out of 100:

   | Factor        | Max | Rule                                                       |
   | ------------- | --- | ---------------------------------------------------------- |
   | Quantity fit  |  30 | share of the remaining need this lot can cover             |
   | Proximity     |  30 | distance from pickup point to the organization (haversine) |
   | Condition     |  20 | new 20, like new 18, good 15, fair 8                       |
   | Urgency       |  20 | the request's AI priority score scaled to 20               |

3. Lots are taken greedily by score until the need is covered. Each lot's remaining stock
   is tracked across the whole run, so one run never promises the same item twice and never
   recommends more than a lot holds or more than a request still needs.

Pure functions: the caller loads data and stores results. A human approves every match.
"""

from dataclasses import dataclass, field
from datetime import datetime

from app.ai.geo import distance_km
from app.ai.policy import condition_problem
from app.models.enums import CATEGORY_LABELS, CONDITION_LABELS, ItemCategory, ItemCondition

CONDITION_POINTS = {ItemCondition.NEW: 20, ItemCondition.LIKE_NEW: 18, ItemCondition.GOOD: 15, ItemCondition.FAIR: 8}
_PROXIMITY_BANDS = (
    (10, 30, "same area"),
    (25, 26, "nearby"),
    (75, 20, "short drive"),
    (200, 13, "same region"),
    (500, 7, "long distance"),
)
_MAX_EXCLUDED_SHOWN = 6


@dataclass(frozen=True)
class Need:
    request_item_id: int
    request_id: int
    category: ItemCategory
    remaining: int
    priority_score: float
    priority_level: str
    latitude: float
    longitude: float
    organization: str
    submitted_at: datetime


@dataclass(frozen=True)
class Lot:
    donation_item_id: int
    donation_id: int
    category: ItemCategory
    condition: ItemCondition
    available: int
    latitude: float
    longitude: float
    city: str


@dataclass
class Proposal:
    request_item_id: int
    donation_item_id: int
    donation_id: int
    rank: int
    quantity: int
    score: float
    distance_km: float
    factors: list[dict]
    explanation: str


@dataclass
class NeedResult:
    need: Need
    proposals: list[Proposal] = field(default_factory=list)
    unmet: int = 0
    excluded: list[dict] = field(default_factory=list)


def proximity(km: float) -> tuple[int, str]:
    for limit, points, words in _PROXIMITY_BANDS:
        if km <= limit:
            return points, words
    return 3, "very long distance"


def _factor(key: str, label: str, points: float, maximum: int, detail: str) -> dict:
    return {"key": key, "label": label, "points": round(points, 1), "max_points": maximum, "detail": detail}


def score_lot(need: Need, lot: Lot, stock_left: int, still_needed: int) -> tuple[float, float, list[dict]]:
    """Score one lot for one need. Returns (score, distance in km, factors)."""
    category = CATEGORY_LABELS[need.category].lower()
    covers = min(stock_left, still_needed)
    fit = 30 * covers / still_needed
    fit_detail = (
        f"Has {stock_left} available, enough for all {still_needed} still needed."
        if covers == still_needed
        else f"Has {stock_left} available: {round(100 * covers / still_needed)}% of the {still_needed} {category} still needed."
    )
    km = distance_km(lot.latitude, lot.longitude, need.latitude, need.longitude)
    near_points, near_words = proximity(km)
    condition_label = CONDITION_LABELS[lot.condition]
    urgency = 20 * need.priority_score / 100
    factors = [
        _factor("quantity", "Quantity fit", fit, 30, fit_detail),
        _factor("proximity", "Proximity", near_points, 30, f"Pickup in {lot.city}, {_km(km)} from {need.organization} ({near_words})."),
        _factor("condition", "Item condition", CONDITION_POINTS[lot.condition], 20, f"{condition_label}, which is acceptable for {category}."),
        _factor("urgency", "Request urgency", urgency, 20, f"Request priority {need.priority_score:.0f}/100 ({need.priority_level})."),
    ]
    score = round(min(sum(f["points"] for f in factors), 100.0), 1)
    return score, km, factors


def _km(km: float) -> str:
    return "under 1 km" if km < 1 else f"{km:.1f} km"


def _explain(need: Need, lot: Lot, quantity: int, stock_left: int, still_needed: int, km: float) -> str:
    category = CATEGORY_LABELS[need.category].lower()
    condition = CONDITION_LABELS[lot.condition].lower().replace(" ", "-")
    _, near_words = proximity(km)
    if quantity == need.remaining:
        what = f"it can cover all {quantity} {category} still needed on its own"
    elif quantity == still_needed:
        what = f"it completes the request with the last {quantity} {category}"
    else:
        what = f"it can supply {quantity} of the {still_needed} {category} still needed"
    text = (
        f"Donation #{lot.donation_id} is recommended because {what}, the items are in {condition} condition, "
        f"and the pickup point is {_km(km)} from {need.organization} ({near_words})."
    )
    if quantity < stock_left:
        text += f" The other {stock_left - quantity} stay in stock for other requests."
    return text + f" The request has {need.priority_level} priority ({need.priority_score:.0f}/100)."


def recommend(needs: list[Need], lots: list[Lot], blocked_pairs: frozenset[tuple[int, int]] = frozenset()) -> list[NeedResult]:
    """Recommend allocations for every need.

    `blocked_pairs` holds (request_item_id, donation_item_id) pairs an administrator rejected
    before; they are never proposed again.
    """
    stock = {lot.donation_item_id: lot.available for lot in lots}
    ordered = sorted(needs, key=lambda n: (-n.priority_score, n.submitted_at, n.request_item_id))
    results: list[NeedResult] = []

    for need in ordered:
        result = NeedResult(need)
        candidates: list[tuple[float, float, Lot, list[dict]]] = []
        for lot in lots:
            if lot.category != need.category:
                continue
            reason = None
            if (need.request_item_id, lot.donation_item_id) in blocked_pairs:
                reason = "An administrator rejected this match earlier."
            elif problem := condition_problem(lot.category, lot.condition):
                reason = problem
            elif stock[lot.donation_item_id] <= 0:
                reason = "Its stock is already recommended for higher-priority requests."
            if reason:
                result.excluded.append(
                    {
                        "donation_id": lot.donation_id,
                        "donation_item_id": lot.donation_item_id,
                        "condition": lot.condition.value,
                        "available": lot.available,
                        "reason": reason,
                    }
                )
                continue
            score, km, factors = score_lot(need, lot, stock[lot.donation_item_id], need.remaining)
            candidates.append((score, km, lot, factors))

        # Best score first; ties go to the nearer lot, then the older donation.
        candidates.sort(key=lambda c: (-c[0], c[1], c[2].donation_id))
        still_needed = need.remaining
        for score, km, lot, factors in candidates:
            if still_needed == 0:
                break
            stock_left = stock[lot.donation_item_id]
            quantity = min(stock_left, still_needed)
            result.proposals.append(
                Proposal(
                    request_item_id=need.request_item_id,
                    donation_item_id=lot.donation_item_id,
                    donation_id=lot.donation_id,
                    rank=len(result.proposals) + 1,
                    quantity=quantity,
                    score=score,
                    distance_km=round(km, 1),
                    factors=factors,
                    explanation=_explain(need, lot, quantity, stock_left, still_needed, km),
                )
            )
            stock[lot.donation_item_id] -= quantity
            still_needed -= quantity

        result.unmet = still_needed
        result.excluded = result.excluded[:_MAX_EXCLUDED_SHOWN]
        results.append(result)
    return results
