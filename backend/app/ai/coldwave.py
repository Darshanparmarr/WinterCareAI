"""Cold-Wave Radar: reads a city's night-time low forecast using IMD's cold-wave criteria.

India Meteorological Department (IMD), "FAQ on Cold Wave"
(https://internal.imd.gov.in/section/nhac/dynamic/faq.pdf):

    Cold Wave is considered when minimum temperature of a station drops to 10°C or less
    for plains and 0°C or less for Hilly regions.
    a) Based on Departure from Normal:
       Cold Wave: Departure from normal is -4.5°C to -6.4°C
       Severe Cold Wave: Departure from normal is -6.4°C or less.
    b) Based on Actual Minimum Temperature (For plain stations only)
       Cold Wave: When actual minimum temperature is ≤ 04°C
       Severe Cold Wave: When actual minimum temperature is ≤ 02°C
    If above criteria met at least in 2 stations in a Meteorological sub-division for at
    least two consecutive days and it declared on the second day.

How WinterCare applies them to one city's forecast:
- Each forecast night is checked against (a) and (b). The more severe result counts.
- A cold wave needs the criteria on at least two consecutive nights, as in IMD's rule. It
  is severe when the severe criteria hold on two consecutive nights. A single qualifying
  night is a "watch".
- "Normal" is the city's typical January low (app/core/locations.py), not IMD's normal for
  that exact date. January is the coldest month, so in December this understates
  departures: the radar errs towards missing a cold wave rather than inventing one.
- Hilly means at or above 1,000 m (IMD publishes no cut-off). None of the cities are
  coastal, so IMD's separate coastal rule is not used.
- This is a reading of a forecast. It is not an IMD warning, which is issued per
  meteorological sub-division.

Pure functions: the forecast is an input; fetching it is app/services/weather.py's job.
"""

from dataclasses import dataclass
from datetime import date

from app.core.locations import City

NORMAL, WATCH, COLD_WAVE, SEVERE = "normal", "watch", "cold_wave", "severe_cold_wave"
LEVELS = (NORMAL, WATCH, COLD_WAVE, SEVERE)  # least to most severe
LEVEL_LABELS = {NORMAL: "No cold wave", WATCH: "Cold-wave watch", COLD_WAVE: "Cold wave", SEVERE: "Severe cold wave"}
SOURCES = ("live", "demo")  # live: Open-Meteo forecast; demo: the bundled demo scenario

_PLAINS_MAX_C, _HILLS_MAX_C = 10.0, 0.0
_DEPARTURE_COLD_WAVE, _DEPARTURE_SEVERE = -4.5, -6.4
_ACTUAL_COLD_WAVE, _ACTUAL_SEVERE = 4.0, 2.0
_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass(frozen=True)
class Night:
    date: date
    low_c: float  # forecast minimum temperature at 2 m


@dataclass(frozen=True)
class Forecast:
    """Forecast night-time lows for one city, one per date, earliest first."""

    source: str  # one of SOURCES
    nights: tuple[Night, ...]


def night_level(low_c: float, normal_c: float, hilly: bool) -> str:
    """NORMAL, COLD_WAVE or SEVERE for one night, by IMD's station criteria."""
    if low_c > (_HILLS_MAX_C if hilly else _PLAINS_MAX_C):
        return NORMAL
    departure = round(low_c - normal_c, 1)
    level = SEVERE if departure <= _DEPARTURE_SEVERE else COLD_WAVE if departure <= _DEPARTURE_COLD_WAVE else NORMAL
    if not hilly and level != SEVERE:  # actual-temperature criteria: plains only
        if low_c <= _ACTUAL_SEVERE:
            level = SEVERE
        elif low_c <= _ACTUAL_COLD_WAVE:
            level = COLD_WAVE
    return level


def temp(value: float) -> str:
    """-1.5 -> '−1.5 °C', 7.0 -> '7 °C' (typographic minus, at most one decimal)."""
    return f"{round(value, 1):g} °C".replace("-", "−")


def day(value: date) -> str:
    """'Thu 18 Dec', independent of the system locale."""
    return f"{_DAYS[value.weekday()]} {value.day} {_MONTHS[value.month - 1]}"


def _runs(rows: list[dict]) -> list[list[dict]]:
    """Consecutive-date runs of nights that meet at least the cold-wave criteria."""
    runs: list[list[dict]] = []
    for row in rows:
        if row["level"] == NORMAL:
            continue
        if runs and (row["_date"] - runs[-1][-1]["_date"]).days == 1:
            runs[-1].append(row)
        else:
            runs.append([row])
    return runs


def _run_level(run: list[dict]) -> str:
    if len(run) < 2:
        return WATCH
    severe_pair = any(a["level"] == SEVERE and b["level"] == SEVERE for a, b in zip(run, run[1:]))
    return SEVERE if severe_pair else COLD_WAVE


def _below(departure: float) -> str:
    return f" ({temp(-departure)} below the typical January low)" if departure < 0 else ""


def assess(city: City, forecast: Forecast | None) -> dict:
    """The city's cold-wave outlook: level, the spell, the coldest night and a summary."""
    base = {
        "city": city.name,
        "state": city.state,
        "hilly": city.hilly,
        "normal_low_c": city.winter_low_c,
    }
    if forecast is None or not forecast.nights:
        return {
            **base,
            "source": "typical",
            "level": NORMAL,
            "label": "No forecast",
            "nights": [],
            "coldest": None,
            "spell": None,
            "summary": f"No forecast in use; typical January nights are around {temp(city.winter_low_c)}.",
        }

    rows = [
        {
            "_date": night.date,
            "date": night.date.isoformat(),
            "low_c": round(night.low_c, 1),
            "departure_c": round(night.low_c - city.winter_low_c, 1),
            "level": night_level(night.low_c, city.winter_low_c, city.hilly),
        }
        for night in sorted(forecast.nights, key=lambda n: n.date)
    ]
    coldest = min(rows, key=lambda r: (r["low_c"], r["_date"]))

    level, spell = NORMAL, None
    for run in _runs(rows):  # earliest of the most severe runs
        run_level = _run_level(run)
        if LEVELS.index(run_level) > LEVELS.index(level):
            level, spell = run_level, run

    if spell is None:
        summary = f"No cold wave in the {len(rows)}-night forecast; the coldest night is {day(coldest['_date'])} at {temp(coldest['low_c'])}."
    else:
        low = min(spell, key=lambda r: (r["low_c"], r["_date"]))
        if level == WATCH:
            summary = (
                f"Cold-wave conditions possible on {day(low['_date'])} (one night): low of {temp(low['low_c'])}"
                f"{_below(low['departure_c'])}."
            )
        else:
            summary = (
                f"{LEVEL_LABELS[level]} expected {day(spell[0]['_date'])} to {day(spell[-1]['_date'])}: lows down to "
                f"{temp(low['low_c'])}{_below(low['departure_c'])}. IMD criteria met on {len(spell)} nights in a row."
            )

    def public(row: dict) -> dict:
        return {key: value for key, value in row.items() if not key.startswith("_")}

    return {
        **base,
        "source": forecast.source,
        "level": level,
        "label": LEVEL_LABELS[level],
        "nights": [public(row) for row in rows],
        "coldest": {key: coldest[key] for key in ("date", "low_c", "departure_c")},
        "spell": None
        if spell is None
        else {"start": spell[0]["date"], "end": spell[-1]["date"], "nights": len(spell), "low_c": min(r["low_c"] for r in spell)},
        "summary": summary,
    }
