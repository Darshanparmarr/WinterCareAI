"""Deliver before the cold: when each allocation still on its way must arrive, and whether it can.

The cold reaches a city on the first night of its forecast that meets IMD's cold-wave
criteria: the nights the Cold-Wave Radar shows, where a date's low is that night. An
allocation should be handed over before nightfall (18:00 IST) that day. From the length of
the trip WinterCare works out when it must leave the pickup city, lists deliveries by that
deadline and flags those that cannot make it in time.

The road estimate is deliberately simple, and the app says what it is: the straight-line
distance times 1.3 for winding roads, at an average of 30 km/h with hill roads and stops.
This module only orders and labels allocations; it never changes one.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from app.ai.coldwave import NORMAL, assess, day
from app.core.locations import all_cities, get_city
from app.services import weather
from app.services.ai_analysis import as_utc
from app.services.weather import IST, Outlook

ROAD_FACTOR = 1.3  # roads wind: about 1.3 times the straight-line distance
ROAD_KMH = 30.0  # average speed, hill roads and stops included
NIGHTFALL = time(18, 0)  # IST
TIGHT_WITHIN = timedelta(hours=12)  # less spare time than this is flagged as tight

LATE, TIGHT, ON_TIME, CLEAR, NO_FORECAST = "late", "tight", "on_time", "clear", "no_forecast"


@dataclass(frozen=True)
class ColdArrival:
    """When the cold reaches one city."""

    level: str  # the city's cold-wave outlook level
    label: str
    night: date  # the first night from today that meets the criteria
    deliver_by: datetime  # nightfall that day


def cold_arrivals(outlook: Outlook, today: date) -> dict[str, ColdArrival | None]:
    """City name -> when the cold arrives, or None when its forecast has no cold-wave night.
    Cities without a forecast are left out."""
    arrivals: dict[str, ColdArrival | None] = {}
    for city in all_cities():
        forecast = outlook.forecasts.get(city.name)
        if forecast is None or not forecast.nights:
            continue
        report = assess(city, forecast)
        nights = (date.fromisoformat(n["date"]) for n in report["nights"] if n["level"] != NORMAL)
        night = next((n for n in nights if n >= today), None)
        arrivals[city.name] = (
            None
            if night is None
            else ColdArrival(report["level"], report["label"], night, datetime.combine(night, NIGHTFALL, tzinfo=IST))
        )
    return arrivals


@dataclass(frozen=True)
class Context:
    """What every deadline in one response is worked out from."""

    arrivals: dict[str, ColdArrival | None]
    now: datetime
    source: str = "typical"  # where the forecast came from: live | demo | typical (none)


def context(now: datetime | None = None) -> Context:
    """The current outlook (the same one the radar shows) and the time."""
    now = now or datetime.now(UTC)
    outlook = weather.get_outlook()
    return Context(cold_arrivals(outlook, weather.today_ist(now)), now, outlook.source)


def road_hours(distance_km: float) -> float:
    return distance_km * ROAD_FACTOR / ROAD_KMH


# --- Wording ------------------------------------------------------------------------------


def _clock(moment: datetime) -> str:
    """'7:30 am' or '6 pm', in IST."""
    local = moment.astimezone(IST)
    minutes = f":{local.minute:02d}" if local.minute else ""
    return f"{local.hour % 12 or 12}{minutes} {'am' if local.hour < 12 else 'pm'}"


def _when(moment: datetime, now: datetime) -> str:
    """'today, 7:30 pm', 'tomorrow, 6 am' or 'Mon 21 Dec, 7:30 am', in IST."""
    target, today = moment.astimezone(IST).date(), now.astimezone(IST).date()
    if target == today:
        name = "today"
    elif target == today + timedelta(days=1):
        name = "tomorrow"
    else:
        name = day(target)
    return f"{name}, {_clock(moment)}"


def _trip(hours: float) -> str:
    if hours < 1:
        return "under an hour"
    return f"about {round(hours)} h" if hours < 36 else f"about {round(hours / 24)} days"


def _half_hour(moment: datetime, *, up: bool) -> datetime:
    """Round to a half hour (IST is UTC+5:30, so half hours line up in both)."""
    floor = moment.replace(minute=moment.minute // 30 * 30, second=0, microsecond=0)
    return floor + timedelta(minutes=30) if up and floor < moment else floor


# --- The deadline -------------------------------------------------------------------------


def deadline_for(
    *,
    city: str,
    pickup_city: str,
    distance_km: float,
    on_road_since: datetime | None,
    arrivals: dict[str, ColdArrival | None],
    now: datetime,
) -> dict:
    """The deadline of one allocation that has not been delivered. `on_road_since` is when it
    was picked up, or None while it waits for pickup."""
    known = get_city(city)
    name = known.name if known else city
    hours = road_hours(distance_km)
    deadline = {
        "city": name,
        "road_hours": round(hours, 1),
        "level": None,
        "label": None,
        "cold_from": None,
        "deliver_by": None,
        "leave_by": None,
        "expected_at": None,
    }
    if name not in arrivals:
        return {
            **deadline,
            "state": NO_FORECAST,
            "headline": "No forecast in use",
            "summary": f"No forecast is in use for {name}, so there is no cold-wave deadline.",
        }
    arrival = arrivals[name]
    if arrival is None:
        return {
            **deadline,
            "state": CLEAR,
            "headline": "No cold wave forecast",
            "summary": f"No night in {name}'s forecast meets the cold-wave criteria, so there is no deadline yet.",
        }

    deadline |= {
        "level": arrival.level,
        "label": arrival.label,
        "cold_from": arrival.night,
        "deliver_by": arrival.deliver_by,
    }
    cold = f"the cold reaches {name} at nightfall on {day(arrival.night)}"
    trip = _trip(hours)

    if on_road_since is None:
        leave_by = _half_hour(arrival.deliver_by - timedelta(hours=hours), up=False)
        deadline["leave_by"] = leave_by
        if now >= arrival.deliver_by:
            state, headline = LATE, "The cold is already there"
            summary = f"The cold reached {name} at nightfall on {day(arrival.night)}. Deliver as soon as possible."
        elif now > leave_by:
            state, headline = LATE, "May arrive after the cold"
            summary = (
                f"Even leaving now, the trip from {pickup_city} ({trip}) would end after {cold}. "
                "A closer donation could get there first."
            )
        else:
            state = TIGHT if leave_by - now < TIGHT_WITHIN else ON_TIME
            if hours < 1:  # a trip within the city
                headline = f"Deliver by {_when(leave_by, now)}"
                summary = f"Deliver by {_when(leave_by, now)}, within {name}: {cold}."
            else:
                headline = f"Leave {pickup_city} by {_when(leave_by, now)}"
                summary = f"Leave {pickup_city} by {_when(leave_by, now)}: the trip takes {trip}, and {cold}."
        return {**deadline, "state": state, "headline": headline, "summary": summary}

    remaining = max(timedelta(0), timedelta(hours=hours) - (now - as_utc(on_road_since)))
    expected = _half_hour(now + remaining, up=True)
    deadline["expected_at"] = expected
    if remaining == timedelta(0):
        headline, lead = "Expected any time now", "On the road and due any time now"
    else:
        headline = f"Expected {_when(expected, now)}"
        lead = f"On the road, expected around {_when(expected, now)}"
    if expected > arrival.deliver_by:
        state, headline = LATE, "Expected after the cold"
        summary = f"{lead}, after {cold}."
    elif arrival.deliver_by - expected < TIGHT_WITHIN:
        state, summary = TIGHT, f"{lead}, only hours before {cold}."
    else:
        state, summary = ON_TIME, f"{lead}, well before {cold}."
    return {**deadline, "state": state, "headline": headline, "summary": summary}


def sort_key(deadline: dict | None) -> tuple:
    """Soonest cold first, then allocations on their way with no cold-wave deadline, then
    finished ones (no deadline at all). Python's sort is stable, so ties keep their order."""
    if deadline is None:
        return (2,)
    if deadline["deliver_by"] is None:
        return (1,)
    return (0, deadline["deliver_by"], deadline["leave_by"] or deadline["expected_at"])
