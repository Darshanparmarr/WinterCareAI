"""Cold-Wave Radar data: night-time low forecasts for every supported city.

The WEATHER setting (backend/.env) picks the source:
- live: one batched request to Open-Meteo's free forecast API for all cities (no API key;
  non-commercial use; data under CC BY 4.0, credited wherever it is shown), cached for
  WEATHER_CACHE_MINUTES. If the request fails, the radar and priorities use typical January
  lows and say why, and the request is retried after five minutes.
- demo: a bundled, invented cold-wave scenario dated from today, so a demo works offline and
  looks the same every time. It is labelled as a demo wherever it appears.
- off: no forecast. Priorities use each city's typical January low.

The network call lives here, not in app/ai: the engine receives the forecast as an input.
"""

import json
import logging
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, timezone

from app.ai.coldwave import LEVELS, Forecast, Night, assess
from app.core.config import get_settings
from app.core.locations import City, all_cities, get_city

logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30), "IST")
FORECAST_NIGHTS = 7
RETRY_AFTER_FAILURE_SECONDS = 5 * 60

ATTRIBUTION = {
    "text": "Weather data by Open-Meteo.com",
    "url": "https://open-meteo.com/",
    "license": "CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
}
CRITERIA = {"text": "IMD cold-wave criteria", "url": "https://internal.imd.gov.in/section/nhac/dynamic/faq.pdf"}
SOURCE_LABELS = {
    "live": "Live forecast from Open-Meteo",
    "demo": "Demo scenario, not a real forecast",
    "typical": "Typical January lows, no forecast in use",
}

# Invented for demonstrations: a cold wave over the north-west plains and the western
# Himalaya, peaking three to four nights from today, while the north-east stays near
# normal. Night-time lows in °C, from tonight onwards. Under IMD's criteria this gives
# severe cold waves in Delhi, Manali and Leh; cold waves in Chandigarh, Lucknow, Dehradun,
# Shimla and Srinagar; one-night watches in Jaipur and Mussoorie; nothing elsewhere.
DEMO_SCENARIO: dict[str, tuple[float, ...]] = {
    "Delhi": (8.2, 6.1, 3.6, 1.9, 1.6, 3.2, 5.8),
    "Chandigarh": (7.0, 5.2, 3.1, 2.4, 1.8, 4.4, 6.0),
    "Lucknow": (9.0, 7.8, 5.4, 3.8, 3.5, 4.9, 6.6),
    "Jaipur": (9.5, 8.1, 6.0, 4.6, 3.9, 5.2, 7.4),
    "Jammu": (9.1, 8.4, 6.9, 5.8, 6.2, 7.5, 8.0),
    "Dehradun": (6.2, 4.9, 3.4, 2.6, 3.0, 4.1, 5.0),
    "Shimla": (3.1, 1.0, -2.0, -3.6, -4.8, -1.5, 0.8),
    "Manali": (-2.0, -4.1, -7.2, -10.1, -9.8, -6.0, -4.2),
    "Srinagar": (-1.0, -3.2, -5.4, -7.0, -6.8, -4.0, -2.5),
    "Leh": (-12.5, -13.8, -16.0, -19.2, -21.0, -20.4, -17.0),
    "Dharamshala": (6.0, 4.5, 2.8, 1.2, 0.9, 2.5, 4.0),
    "Mussoorie": (2.8, 1.5, -0.8, -2.6, -2.0, 0.5, 1.8),
    "Nainital": (3.0, 2.2, 0.4, -1.1, -0.6, 1.2, 2.4),
    "Gangtok": (5.2, 4.8, 5.0, 4.6, 4.1, 4.4, 5.1),
    "Darjeeling": (4.0, 3.6, 3.2, 3.5, 2.9, 3.3, 3.8),
    "Shillong": (5.1, 4.9, 4.6, 4.2, 4.4, 4.8, 5.3),
}


class ForecastUnavailable(Exception):
    """The live forecast could not be used; the message says why (shown in the app)."""


@dataclass(frozen=True)
class Outlook:
    """Forecasts for every city from one source, and why there are none if the source failed."""

    mode: str  # the WEATHER setting: live | demo | off
    source: str  # where these forecasts came from: live | demo | typical (none)
    forecasts: dict[str, Forecast] = field(default_factory=dict)  # by city name
    fetched_at: datetime | None = None
    note: str | None = None

    def forecast_for(self, city_name: str) -> Forecast | None:
        city = get_city(city_name)
        return self.forecasts.get(city.name) if city else None


def today_ist(now: datetime | None = None) -> date:
    return (now or datetime.now(UTC)).astimezone(IST).date()


def demo_forecasts(start: date) -> dict[str, Forecast]:
    return {
        name: Forecast("demo", tuple(Night(start + timedelta(days=i), low) for i, low in enumerate(lows)))
        for name, lows in DEMO_SCENARIO.items()
    }


# --- Open-Meteo -----------------------------------------------------------------------


def _forecast_url(cities: list[City]) -> str:
    query = urllib.parse.urlencode(
        {
            "latitude": ",".join(f"{city.latitude:.4f}" for city in cities),
            "longitude": ",".join(f"{city.longitude:.4f}" for city in cities),
            "daily": "temperature_2m_min",
            "timezone": "Asia/Kolkata",
            "forecast_days": FORECAST_NIGHTS,
        },
        safe=",",
    )
    return f"{get_settings().weather_api_url}?{query}"


def _parse(body, cities: list[City]) -> dict[str, Forecast]:
    """One forecast per city from Open-Meteo's response (a list when several places are asked for)."""
    locations = body if isinstance(body, list) else [body]
    if len(locations) != len(cities):
        raise ForecastUnavailable("Open-Meteo returned an unexpected response")
    forecasts: dict[str, Forecast] = {}
    try:
        for city, location in zip(cities, locations, strict=True):
            # Results come back in request order, snapped to the model grid; a big jump means a mix-up.
            if abs(location["latitude"] - city.latitude) > 0.5 or abs(location["longitude"] - city.longitude) > 0.5:
                raise ForecastUnavailable("Open-Meteo returned locations in an unexpected order")
            daily = location["daily"]
            nights = []
            for day, low in zip(daily["time"], daily["temperature_2m_min"], strict=True):
                if low is None:  # no value for that day: skip it
                    continue
                if isinstance(low, bool) or not isinstance(low, (int, float)) or not -90 <= low <= 60:
                    raise ForecastUnavailable("Open-Meteo returned an implausible temperature")
                nights.append(Night(date.fromisoformat(day), float(low)))
            if nights:
                forecasts[city.name] = Forecast("live", tuple(nights))
    except (KeyError, TypeError, ValueError):
        raise ForecastUnavailable("Open-Meteo returned an unexpected response") from None
    if not forecasts:
        raise ForecastUnavailable("Open-Meteo returned no temperatures")
    return forecasts


def fetch_live() -> dict[str, Forecast]:
    cities = all_cities()
    request = urllib.request.Request(
        _forecast_url(cities), headers={"Accept": "application/json", "User-Agent": "WinterCare-AI/0.1 (cold-wave radar)"}
    )
    try:
        with urllib.request.urlopen(request, timeout=get_settings().weather_timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise ForecastUnavailable(f"Open-Meteo answered HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ForecastUnavailable("Open-Meteo could not be reached") from None
    except ValueError:
        raise ForecastUnavailable("Open-Meteo returned invalid JSON") from None
    return _parse(body, cities)


# --- Outlook --------------------------------------------------------------------------

_lock = threading.Lock()
_cache: dict = {"outlook": None, "expires": 0.0, "url": None}


def clear_cache() -> None:
    with _lock:
        _cache.update(outlook=None, expires=0.0, url=None)


def _live_outlook() -> Outlook:
    """Cached; one request at a time, so concurrent callers share a single fetch."""
    settings = get_settings()
    with _lock:
        now = time.monotonic()
        if _cache["outlook"] is not None and now < _cache["expires"] and _cache["url"] == settings.weather_api_url:
            return _cache["outlook"]
        try:
            outlook = Outlook("live", "live", fetch_live(), fetched_at=datetime.now(UTC))
            ttl = settings.weather_cache_minutes * 60
        except ForecastUnavailable as error:
            logger.warning("Cold-Wave Radar: no live forecast because %s", error)
            outlook = Outlook("live", "typical", note=f"{error}, so typical January lows are used. Retrying in 5 minutes.")
            ttl = RETRY_AFTER_FAILURE_SECONDS
        _cache.update(outlook=outlook, expires=now + ttl, url=settings.weather_api_url)
        return outlook


def get_outlook() -> Outlook:
    mode = get_settings().weather
    if mode == "live":
        return _live_outlook()
    if mode == "demo":
        return Outlook("demo", "demo", demo_forecasts(today_ist()))
    return Outlook("off", "typical")


def cold_outlook() -> dict:
    """Every city's cold-wave outlook, most severe first (GET /api/weather/cold-outlook)."""
    outlook = get_outlook()
    cities = [assess(city, outlook.forecasts.get(city.name)) for city in all_cities()]
    cities.sort(
        key=lambda c: (-LEVELS.index(c["level"]), c["coldest"]["low_c"] if c["coldest"] else c["normal_low_c"], c["city"])
    )
    return {
        "mode": outlook.mode,
        "source": outlook.source,
        "source_label": SOURCE_LABELS[outlook.source],
        "fetched_at": outlook.fetched_at,
        "note": outlook.note,
        "nights": FORECAST_NIGHTS,
        "attribution": ATTRIBUTION if outlook.source == "live" else None,
        "criteria": CRITERIA,
        "counts": {level: sum(1 for c in cities if c["level"] == level) for level in LEVELS},
        "cities": cities,
    }
