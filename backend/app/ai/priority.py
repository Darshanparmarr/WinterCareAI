"""AI request priority analysis: a 0-100 score from six weighted, explained factors.

| Factor                        | Max | Based on                                                |
| ----------------------------- | --- | ------------------------------------------------------- |
| Reported urgency              |  35 | the organization's own urgency rating                   |
| People affected               |  20 | number of people (conservative score when not reported) |
| Winter severity at location   |  15 | the city's typical January low, raised (never lowered)  |
|                               |     | by its night-time forecast and IMD cold-wave criteria   |
| Core warmth items             |  10 | share of blankets, sleeping bags, jackets, thermals,    |
|                               |     | heaters (accessories count half)                        |
| Time waiting                  |  10 | days since the request was submitted                    |
| Can be served from stock now  |  10 | share of the unmatched need that eligible stock covers  |

Winter severity takes the highest of: points for the typical January low; points for the
coldest forecast night (same bands); at least 12 for a forecast cold wave and 15 for a severe
cold wave (app/ai/coldwave.py). A mild week does not make a shelter without blankets safe,
so the forecast never lowers the factor below the typical winter.

The result is decision support for the reviewing administrator: it ranks requests using
only the information submitted and does not verify conditions on the ground.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.ai import ENGINE_VERSION
from app.ai.coldwave import COLD_WAVE, SEVERE, WATCH, Forecast, assess, temp
from app.ai.policy import CORE_WARMTH_ITEMS
from app.core.locations import get_city
from app.core.enums import CATEGORY_LABELS, ItemCategory, Urgency

LEVELS = ("low", "medium", "high", "critical")
_LEVEL_THRESHOLDS = ((75, "critical"), (55, "high"), (35, "medium"), (0, "low"))
_URGENCY_POINTS = {Urgency.CRITICAL: 35, Urgency.HIGH: 27, Urgency.MEDIUM: 18, Urgency.LOW: 9}


@dataclass(frozen=True)
class PriorityInput:
    urgency: Urgency
    people_affected: int | None
    city: str
    submitted_at: datetime
    description: str
    requested: dict[ItemCategory, int]  # quantity requested per category
    remaining: dict[ItemCategory, int]  # not yet covered by approved allocations
    eligible_stock: dict[ItemCategory, int]  # available stock that may be passed on
    forecast: Forecast | None = None  # night-time lows for the city; None: typical January low only


def level_for(score: float) -> str:
    return next(level for threshold, level in _LEVEL_THRESHOLDS if score >= threshold)


def _people(count: int | None) -> tuple[int, str, str]:
    if count is None:
        return 6, "Not reported, so scored conservatively.", "people affected not reported"
    for limit, points in ((10, 6), (25, 10), (50, 13), (100, 16), (250, 18)):
        if count <= limit:
            break
    else:
        points = 20
    noun = "person" if count == 1 else "people"
    return points, f"{count} {noun} affected.", f"{count} {noun} affected"


def _band(low_c: float) -> tuple[int, str]:
    for limit, points, words in ((-10, 15, "extreme cold"), (-2, 12, "severe cold"), (3, 9, "near-freezing nights"), (6, 6, "cold nights")):
        if low_c <= limit:
            return points, words
    return 4, "cool nights"


_COLD_WAVE_FLOOR = {SEVERE: 15, COLD_WAVE: 12}
_COLD_WAVE_DRIVER = {SEVERE: "severe cold wave forecast", COLD_WAVE: "cold wave forecast", WATCH: "cold-wave watch"}


def _winter(city_name: str, outlook: dict | None) -> tuple[int, str, str]:
    city = get_city(city_name)
    if city is None:
        return 6, f"No climate reference for {city_name}.", "unknown climate"
    typical_points, typical_words = _band(city.winter_low_c)
    typical = f"typical January nights around {temp(city.winter_low_c)} ({typical_words})"
    if outlook is None:
        return typical_points, f"{city.name}: {typical}.", f"{typical_words} in {city.name}"

    forecast_points, forecast_words = _band(outlook["coldest"]["low_c"])
    level = outlook["level"]
    points = max(typical_points, forecast_points, _COLD_WAVE_FLOOR.get(level, 0))
    source = " (demo scenario)" if outlook["source"] == "demo" else ""
    detail = f"{city.name}{source}: {outlook['summary']} Without the forecast: {typical}."
    if level in _COLD_WAVE_DRIVER:
        driver = f"{_COLD_WAVE_DRIVER[level]} in {city.name}"
    elif forecast_points > typical_points:
        driver = f"{forecast_words} forecast in {city.name}"
    else:
        driver = f"{typical_words} in {city.name}"
    return points, detail, driver


def _essentials(requested: dict[ItemCategory, int]) -> tuple[int, str, str]:
    total = sum(requested.values())
    if total == 0:
        return 0, "No items requested.", "no items"
    core = sum(q for c, q in requested.items() if c in CORE_WARMTH_ITEMS)
    weighted = (core + 0.5 * (total - core)) / total
    points = round(10 * weighted)
    if core == total:
        detail, driver = "All requested items are core protection against cold.", "core warmth items"
    elif core == 0:
        detail, driver = "Requested items are warm accessories (counted at half weight).", "warm accessories"
    else:
        names = ", ".join(CATEGORY_LABELS[c].lower() for c in requested if c in CORE_WARMTH_ITEMS)
        detail = f"{round(100 * core / total)}% of the quantity is core warmth items ({names})."
        driver = "mostly core warmth items" if core * 2 >= total else "some core warmth items"
    return points, detail, driver


def _waiting(submitted_at: datetime, now: datetime) -> tuple[int, str, str]:
    if submitted_at.tzinfo is None:
        submitted_at = submitted_at.replace(tzinfo=UTC)
    days = max((now - submitted_at).total_seconds() / 86400, 0)
    for limit, points in ((1, 2), (3, 4), (7, 7)):
        if days < limit:
            break
    else:
        points = 10
    if days < 1:
        return points, "Submitted within the last day.", "new request"
    whole = int(days)
    return points, f"Waiting {whole} day{'s' if whole != 1 else ''} since submission.", f"waiting {whole} days"


def _coverage(remaining: dict[ItemCategory, int], stock: dict[ItemCategory, int]) -> tuple[int, str, str]:
    need = sum(remaining.values())
    if need == 0:
        return 10, "Every requested item is already allocated.", "fully allocated"
    covered = sum(min(q, stock.get(c, 0)) for c, q in remaining.items())
    share = covered / need
    points = round(10 * share)
    missing = [CATEGORY_LABELS[c].lower() for c, q in remaining.items() if stock.get(c, 0) < q]
    if share == 1:
        return points, "Eligible stock on hand covers the whole remaining need, so it can be served now.", "stock available now"
    detail = f"Eligible stock covers {round(100 * share)}% of the remaining need; short of {', '.join(missing)}."
    return points, detail, f"stock covers {round(100 * share)}%"


def _outlook(data: PriorityInput) -> dict | None:
    city = get_city(data.city)
    if city is None or data.forecast is None or not data.forecast.nights:
        return None
    return assess(city, data.forecast)


def analyse_priority(data: PriorityInput, now: datetime | None = None) -> dict:
    now = now or datetime.now(UTC)
    outlook = _outlook(data)
    rows = [
        ("urgency", "Reported urgency", _URGENCY_POINTS[data.urgency], 35,
         f"Reported as {data.urgency.value} by the organization.", f"reported as {data.urgency.value}"),
        ("people", "People affected", *_with_max(_people(data.people_affected), 20)),
        ("winter", "Winter severity at location", *_with_max(_winter(data.city, outlook), 15)),
        ("essentials", "Core warmth items", *_with_max(_essentials(data.requested), 10)),
        ("waiting", "Time waiting", *_with_max(_waiting(data.submitted_at, now), 10)),
        ("coverage", "Can be served from stock now", *_with_max(_coverage(data.remaining, data.eligible_stock), 10)),
    ]
    factors = [
        {"key": key, "label": label, "points": points, "max_points": maximum, "detail": detail}
        for key, label, points, maximum, detail, _driver in rows
    ]
    score = sum(f["points"] for f in factors)
    level = level_for(score)

    # The strongest factors relative to their maximum explain the score.
    drivers = [row[5] for row in sorted(rows, key=lambda r: r[2] / r[3], reverse=True)[:3]]
    summary = f"{level.capitalize()} priority ({score}/100): {', '.join(drivers)}."

    caveats = ["Decision support only: based on the information submitted, not verified on the ground."]
    if data.people_affected is None:
        caveats.append("The number of people affected was not reported, so the need may be understated.")
    if len(data.description.strip()) < 60:
        caveats.append("The description is brief. Ask the organization for more detail if needed.")
    reported = data.urgency.value
    if level != reported:
        direction = "higher" if LEVELS.index(level) > LEVELS.index(reported) else "lower"
        caveats.append(f"The AI level ({level}) is {direction} than the reported urgency ({reported}). Review the factors before deciding.")
    if outlook and outlook["source"] == "demo":
        caveats.append("The weather used is the demo cold-wave scenario, not a real forecast.")
    elif outlook and outlook["spell"] and outlook["level"] != WATCH:
        if datetime.fromisoformat(outlook["spell"]["start"]).date() > (now + timedelta(days=3)).date():
            caveats.append("The cold wave is more than three days out, and forecasts that far ahead are less certain.")

    return {
        "engine": ENGINE_VERSION,
        "score": score,
        "level": level,
        "summary": summary,
        "factors": factors,
        "caveats": caveats,
        "reported_urgency": reported,
        "human_review": "required",
        "analysed_at": now.isoformat(),
        "cold_outlook": None
        if outlook is None
        else {key: outlook[key] for key in ("source", "level", "label", "summary", "coldest", "spell")},
    }


def _with_max(result: tuple[int, str, str], maximum: int) -> tuple[int, int, str, str]:
    points, detail, driver = result
    return points, maximum, detail, driver
