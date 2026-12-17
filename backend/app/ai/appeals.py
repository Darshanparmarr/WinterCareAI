"""Cold-wave early warning: where the cold is coming, and what will be missing when it does.

Every evening WinterCare's watch plans the night's warmth appeals. The watch is a scheduled
AWS Lambda function (aws/watch_handler.py), or an administrator pressing "Run the watch now".

1. Read every city's night-time forecast with IMD's cold-wave criteria (app/ai/coldwave.py).
   Cities with a cold-wave watch, a cold wave or a severe cold wave in the forecast are at risk.
2. Run the matcher (app/ai/matching.py) in memory over every open need and all eligible stock,
   exactly as AI matching would now. Nothing is saved and nothing is allocated.
3. Whatever the matcher cannot cover in a city at risk is that city's shortfall. Each city with
   a shortfall gets an appeal to donors, in English and Hindi: what is missing, for how many
   people, and when the cold arrives.

Appeals are ranked by how severe the cold wave is, then how soon it starts, then how much is
missing. For the administrator, the report also lists cities at risk whose needs the current
stock can cover (approve the AI matches) and cities at risk with no open request (worth a call).

Pure functions: the caller loads the data and stores the report. An appeal asks donors for
help; it never allocates anything.
"""

from dataclasses import dataclass
from datetime import date

from app.ai import ENGINE_VERSION
from app.ai.coldwave import COLD_WAVE, LEVELS, NORMAL, SEVERE, WATCH, Forecast, assess, day, temp
from app.ai.matching import Lot, Need, recommend
from app.core.enums import CATEGORY_LABELS, ItemCategory
from app.core.locations import get_city


@dataclass(frozen=True)
class RequestInfo:
    """Where an open request is and how many people it serves (for the appeal's numbers)."""

    request_id: int
    city: str
    people_affected: int | None


# --- Wording --------------------------------------------------------------------------

_SINGULAR = {
    ItemCategory.BLANKET: "blanket",
    ItemCategory.JACKET: "jacket",
    ItemCategory.SWEATER: "sweater",
    ItemCategory.THERMAL_WEAR: "thermal wear set",
    ItemCategory.GLOVES: "pair of gloves",
    ItemCategory.SOCKS: "pair of socks",
    ItemCategory.WOOLLEN_CAP: "woollen cap",
    ItemCategory.SCARF: "scarf or shawl",
    ItemCategory.SLEEPING_BAG: "sleeping bag",
    ItemCategory.HEATER: "room heater",
}
_PLURAL = {
    ItemCategory.THERMAL_WEAR: "thermal wear sets",
    ItemCategory.GLOVES: "pairs of gloves",
    ItemCategory.SOCKS: "pairs of socks",
}

_HINDI_ITEMS = {
    ItemCategory.BLANKET: "कंबल",
    ItemCategory.JACKET: "जैकेट",
    ItemCategory.SWEATER: "स्वेटर",
    ItemCategory.THERMAL_WEAR: "थर्मल सेट",
    ItemCategory.GLOVES: "जोड़ी दस्ताने",
    ItemCategory.SOCKS: "जोड़ी मोज़े",
    ItemCategory.WOOLLEN_CAP: "ऊनी टोपी",
    ItemCategory.SCARF: "शॉल या मफ़लर",
    ItemCategory.SLEEPING_BAG: "स्लीपिंग बैग",
    ItemCategory.HEATER: "रूम हीटर",
}
_HINDI_CITIES = {
    "Chandigarh": "चंडीगढ़",
    "Darjeeling": "दार्जिलिंग",
    "Dehradun": "देहरादून",
    "Delhi": "दिल्ली",
    "Dharamshala": "धर्मशाला",
    "Gangtok": "गंगटोक",
    "Jaipur": "जयपुर",
    "Jammu": "जम्मू",
    "Leh": "लेह",
    "Lucknow": "लखनऊ",
    "Manali": "मनाली",
    "Mussoorie": "मसूरी",
    "Nainital": "नैनीताल",
    "Shillong": "शिलांग",
    "Shimla": "शिमला",
    "Srinagar": "श्रीनगर",
}
_HINDI_LEVELS = {WATCH: "शीत लहर की आशंका", COLD_WAVE: "शीत लहर", SEVERE: "भीषण शीत लहर"}
_HINDI_DAYS = ("सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार")
_HINDI_MONTHS = (
    "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर",
)


def _join(parts: list[str], conjunction: str) -> str:
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} {conjunction} {parts[-1]}"


def _items_en(items: list[dict]) -> str:
    def one(item: dict) -> str:
        category = ItemCategory(item["category"])
        if item["short"] == 1:
            return f"1 {_SINGULAR[category]}"
        return f"{item['short']} {_PLURAL.get(category, CATEGORY_LABELS[category].lower())}"

    return _join([one(item) for item in items], "and")


def _items_hi(items: list[dict]) -> str:
    return _join([f"{item['short']} {_HINDI_ITEMS[ItemCategory(item['category'])]}" for item in items], "और")


def _day_hi(value: date) -> str:
    return f"{_HINDI_DAYS[value.weekday()]}, {value.day} {_HINDI_MONTHS[value.month - 1]}"


def _cities(count: int) -> str:
    return "1 city faces" if count == 1 else f"{count} cities face"


def _people(count: int) -> str:
    return f"{count} {'person' if count == 1 else 'people'}"


def _messages(appeal: dict, starts: date, nights_away: int) -> tuple[str, str]:
    level, city, low = appeal["level"], appeal["city"], temp(appeal["coldest_low_c"])
    city_hi, level_hi = _HINDI_CITIES.get(city, city), _HINDI_LEVELS[level]
    if level == WATCH:
        when = "tonight" if nights_away == 0 else f"on {day(starts)}"
        english = f"Cold-wave watch in {city} {when}, with a low of {low}."
        when_hi = "आज रात" if nights_away == 0 else f"{_day_hi(starts)} को"
        hindi = f"{city_hi} में {when_hi} {level_hi}, न्यूनतम तापमान {low}।"
    else:
        when = "tonight" if nights_away == 0 else day(starts)
        english = f"{appeal['label']} in {city} from {when}, with lows down to {low}."
        when_hi = "आज रात" if nights_away == 0 else _day_hi(starts)
        hindi = f"{city_hi} में {when_hi} से {level_hi}, न्यूनतम तापमान {low} तक।"
    english += f" Still needed: {_items_en(appeal['items'])}"
    hindi += f" अभी भी चाहिए: {_items_hi(appeal['items'])}"
    if appeal["people"]:
        english += f", for {_people(appeal['people'])}."
        hindi += f", {appeal['people']} लोगों के लिए।"
    else:
        english += "."
        hindi += "।"
    return english, hindi


# --- Planning -------------------------------------------------------------------------


def _at_risk(forecasts: dict[str, Forecast]) -> dict[str, dict]:
    """City name -> cold-wave outlook, for cities with a watch or worse in the forecast."""
    outlooks = {}
    for name, forecast in forecasts.items():
        city = get_city(name)
        if city is None:
            continue
        outlook = assess(city, forecast)
        if outlook["level"] != NORMAL:
            outlooks[city.name] = outlook
    return outlooks


def _risk(outlook: dict, today: date) -> dict:
    starts = date.fromisoformat(outlook["spell"]["start"])
    return {
        "city": outlook["city"],
        "state": outlook["state"],
        "level": outlook["level"],
        "label": outlook["label"],
        "starts": outlook["spell"]["start"],
        "ends": outlook["spell"]["end"],
        "nights_away": max((starts - today).days, 0),
        "coldest_low_c": outlook["spell"]["low_c"],
    }


def plan_appeals(
    forecasts: dict[str, Forecast],
    needs: list[Need],
    lots: list[Lot],
    requests: list[RequestInfo],
    today: date,
    blocked_pairs: frozenset[tuple[int, int]] = frozenset(),
) -> dict:
    """Tonight's appeals: for each city at risk of a cold wave, what current stock cannot cover."""
    outlooks = _at_risk(forecasts)
    info = {request.request_id: request for request in requests}

    # What AI matching would do now, in memory: per city and category, still needed and unmet.
    needed: dict[str, dict[ItemCategory, int]] = {}
    short: dict[str, dict[ItemCategory, int]] = {}
    short_requests: dict[str, set[int]] = {}
    for result in recommend(needs, lots, blocked_pairs):
        request = info.get(result.need.request_id)
        known = get_city(request.city) if request else None
        if known is None:
            continue
        city, category = known.name, result.need.category
        needed.setdefault(city, {}).setdefault(category, 0)
        needed[city][category] += result.need.remaining
        if result.unmet > 0:
            short.setdefault(city, {}).setdefault(category, 0)
            short[city][category] += result.unmet
            short_requests.setdefault(city, set()).add(request.request_id)

    appeals, covered, no_requests = [], [], []
    for city, outlook in outlooks.items():
        risk = _risk(outlook, today)
        if city not in needed:
            no_requests.append(risk)
            continue
        if city not in short:
            covered.append({**risk, "needed_total": sum(needed[city].values())})
            continue
        items = [
            {"category": category.value, "label": CATEGORY_LABELS[category], "short": short[city][category], "needed": needed[city][category]}
            for category in sorted(short[city], key=lambda c: (-short[city][c], c.value))
        ]
        people = sum(info[r].people_affected or 0 for r in short_requests[city])
        appeal = {
            **risk,
            "items": items,
            "short_total": sum(item["short"] for item in items),
            "needed_total": sum(needed[city].values()),
            "people": people,
            "requests": len(short_requests[city]),
        }
        appeal["message_en"], appeal["message_hi"] = _messages(appeal, date.fromisoformat(risk["starts"]), risk["nights_away"])
        appeals.append(appeal)

    def by_risk(row: dict) -> tuple:
        return (-LEVELS.index(row["level"]), row["nights_away"], -row.get("short_total", row.get("needed_total", 0)), row["city"])

    appeals.sort(key=by_risk)
    for rank, appeal in enumerate(appeals, start=1):
        appeal["rank"] = rank
    covered.sort(key=by_risk)
    no_requests.sort(key=by_risk)

    sources = {forecast.source for forecast in forecasts.values() if forecast.nights}
    if not any(forecast.nights for forecast in forecasts.values()):
        summary = "No forecast is in use, so the watch cannot see a cold wave coming."
    elif not outlooks:
        summary = "No city reaches IMD's cold-wave criteria in the forecast, so there are no appeals tonight."
    elif not appeals:
        summary = f"{_cities(len(outlooks))} cold-wave conditions, and current stock can cover every open need there."
    else:
        names = _join([appeal["city"] for appeal in appeals], "and")
        summary = f"{_cities(len(outlooks))} cold-wave conditions. Warmth is still missing in {names}."
    return {
        "engine": ENGINE_VERSION,
        "for_date": today.isoformat(),
        "forecast_source": sources.pop() if len(sources) == 1 else None,
        "cities_at_risk": len(outlooks),
        "summary": summary,
        "appeals": appeals,
        "covered": covered,
        "no_requests": no_requests,
    }
