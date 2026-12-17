"""Cold-Wave Radar data (app/services/weather.py) and GET /api/weather/cold-outlook.

Open-Meteo is never called: a stand-in for urllib's urlopen returns canned responses.
"""

import io
import json
import urllib.error
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.enums import UserRole
from app.core.locations import all_cities
from app.models import User
from app.seed import seed
from app.services import weather
from app.services.weather import ForecastUnavailable

START = date(2026, 12, 17)
DEMO_LEVELS = {
    "severe_cold_wave": {"Delhi", "Manali", "Leh"},
    "cold_wave": {"Chandigarh", "Lucknow", "Dehradun", "Shimla", "Srinagar"},
    "watch": {"Jaipur", "Mussoorie"},
    "normal": {"Jammu", "Dharamshala", "Nainital", "Gangtok", "Darjeeling", "Shillong"},
}


@pytest.fixture
def use_weather(monkeypatch):
    """Switch the WEATHER setting for one test (the suite runs with WEATHER=off)."""
    weather.clear_cache()

    def _use(mode: str, **extra):
        settings = get_settings().model_copy(update={"weather": mode, **extra})
        monkeypatch.setattr(weather, "get_settings", lambda: settings)

    yield _use
    weather.clear_cache()


def open_meteo_body(lows: dict[str, list] | None = None) -> list[dict]:
    """What Open-Meteo returns for several locations: one object per location, in request order."""
    lows = lows or {}
    return [
        {
            "latitude": round(city.latitude, 2),
            "longitude": round(city.longitude, 2),
            "elevation": city.elevation_m,
            "timezone": "Asia/Kolkata",
            "daily_units": {"time": "iso8601", "temperature_2m_min": "°C"},
            "daily": {
                "time": [(START + timedelta(days=i)).isoformat() for i in range(7)],
                "temperature_2m_min": lows.get(city.name, [city.winter_low_c + 2.0] * 7),
            },
        }
        for city in all_cities()
    ]


@pytest.fixture
def open_meteo(monkeypatch):
    """Stand-in for Open-Meteo. Set `.body` or `.error`; `.calls` records (url, timeout)."""

    class Fake:
        body = open_meteo_body({"Delhi": [8.2, 6.1, 3.6, 1.9, 1.6, 3.2, 5.8]})
        error = None
        calls: list = []

        def urlopen(self, request, timeout):
            self.calls.append((request.full_url, timeout))
            if self.error:
                raise self.error
            return io.BytesIO(json.dumps(self.body).encode("utf-8"))

    fake = Fake()
    fake.calls = []
    monkeypatch.setattr(weather.urllib.request, "urlopen", fake.urlopen)
    return fake


def levels(outlook: dict) -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for city in outlook["cities"]:
        result.setdefault(city["level"], set()).add(city["city"])
    return result


# --- Modes ----------------------------------------------------------------------------


def test_off_uses_typical_lows_for_every_city(use_weather):
    use_weather("off")
    outlook = weather.cold_outlook()
    assert (outlook["mode"], outlook["source"]) == ("off", "typical")
    assert outlook["source_label"] == "Typical January lows, no forecast in use"
    assert outlook["attribution"] is None and outlook["note"] is None
    assert len(outlook["cities"]) == 16
    assert all(c["label"] == "No forecast" and c["nights"] == [] for c in outlook["cities"])
    assert outlook["counts"] == {"normal": 16, "watch": 0, "cold_wave": 0, "severe_cold_wave": 0}


def test_demo_scenario_is_dated_from_today_and_labelled(use_weather):
    use_weather("demo")
    outlook = weather.cold_outlook()
    assert (outlook["mode"], outlook["source"]) == ("demo", "demo")
    assert outlook["source_label"] == "Demo scenario, not a real forecast"
    assert outlook["attribution"] is None  # no Open-Meteo data is shown
    assert levels(outlook) == DEMO_LEVELS
    assert outlook["counts"] == {"normal": 6, "watch": 2, "cold_wave": 5, "severe_cold_wave": 3}
    # Most severe first, coldest first within a level.
    assert [c["city"] for c in outlook["cities"][:3]] == ["Leh", "Manali", "Delhi"]
    today = weather.today_ist().isoformat()
    assert all(c["nights"][0]["date"] == today and len(c["nights"]) == 7 for c in outlook["cities"])


def test_demo_scenario_covers_every_supported_city():
    assert set(weather.DEMO_SCENARIO) == {city.name for city in all_cities()}
    assert all(len(lows) == weather.FORECAST_NIGHTS for lows in weather.DEMO_SCENARIO.values())


# --- Live (Open-Meteo) ------------------------------------------------------------------


def test_live_fetches_every_city_in_one_cached_request(use_weather, open_meteo):
    use_weather("live", weather_timeout_seconds=4)
    outlook = weather.cold_outlook()
    assert (outlook["mode"], outlook["source"]) == ("live", "live")
    assert outlook["attribution"]["text"] == "Weather data by Open-Meteo.com"
    assert outlook["attribution"]["license"] == "CC BY 4.0"
    assert outlook["fetched_at"] is not None
    assert levels(outlook)["severe_cold_wave"] == {"Delhi"}

    [(url, timeout)] = open_meteo.calls
    assert url.startswith("https://api.open-meteo.com/v1/forecast?")
    assert "daily=temperature_2m_min" in url and "timezone=Asia%2FKolkata" in url and "forecast_days=7" in url
    latitudes = url.split("latitude=")[1].split("&")[0].split(",")
    assert len(latitudes) == 16
    assert timeout == 4

    weather.cold_outlook()
    weather.get_outlook()
    assert len(open_meteo.calls) == 1  # served from the cache


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (urllib.error.URLError("no route to host"), "Open-Meteo could not be reached"),
        (TimeoutError(), "Open-Meteo could not be reached"),
        (urllib.error.HTTPError("https://api.open-meteo.com", 429, "Too Many Requests", {}, None), "Open-Meteo answered HTTP 429"),
    ],
)
def test_live_failure_falls_back_to_typical_lows_and_retries_later(use_weather, open_meteo, error, reason):
    use_weather("live")
    open_meteo.error = error
    outlook = weather.cold_outlook()
    assert (outlook["mode"], outlook["source"]) == ("live", "typical")
    assert outlook["note"] == f"{reason}, so typical January lows are used. Retrying in 5 minutes."
    assert outlook["attribution"] is None

    weather.cold_outlook()
    assert len(open_meteo.calls) == 1  # the failure is cached too, so pages do not wait on every load

    open_meteo.error = None
    weather._cache["expires"] = 0  # five minutes later
    assert weather.cold_outlook()["source"] == "live"


def test_invalid_json_falls_back(use_weather, open_meteo, monkeypatch):
    use_weather("live")
    monkeypatch.setattr(weather.urllib.request, "urlopen", lambda request, timeout: io.BytesIO(b"<html>"))
    assert weather.get_outlook().note.startswith("Open-Meteo returned invalid JSON")


def test_missing_days_are_skipped():
    body = open_meteo_body({"Delhi": [8.2, None, 3.6, 1.9, 1.6, 3.2, 5.8]})
    forecasts = weather._parse(body, all_cities())
    assert len(forecasts["Delhi"].nights) == 6
    assert forecasts["Delhi"].source == "live"


@pytest.mark.parametrize(
    ("mangle", "message"),
    [
        (lambda body: body[:3], "unexpected response"),
        (lambda body: list(reversed(body)), "unexpected order"),
        (lambda body: [{**body[0], "daily": {"time": ["2026-12-17"], "temperature_2m_min": [999]}}, *body[1:]], "implausible"),
        (lambda body: [{**body[0], "daily": {"time": ["2026-12-17"], "temperature_2m_min": [1, 2]}}, *body[1:]], "unexpected response"),
        (lambda body: [{k: v for k, v in loc.items() if k != "daily"} for loc in body], "unexpected response"),
        (lambda body: {"error": True, "reason": "Latitude must be in range of -90 to 90°."}, "unexpected response"),
    ],
)
def test_unexpected_responses_are_rejected(mangle, message):
    with pytest.raises(ForecastUnavailable, match=message):
        weather._parse(mangle(open_meteo_body()), all_cities())


# --- API and priorities ---------------------------------------------------------------------


def test_cold_outlook_endpoint_is_public(client, use_weather):
    use_weather("demo")
    response = client.get("/api/weather/cold-outlook")
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "demo"
    assert body["cities"][0]["level"] == "severe_cold_wave"
    assert body["criteria"]["url"].startswith("https://internal.imd.gov.in/")
    assert set(body["cities"][0]["nights"][0]) == {"date", "low_c", "departure_c", "level"}


def test_submitted_request_is_prioritised_with_its_city_forecast(client, make_user, auth, use_weather):
    use_weather("demo")
    org = make_user(UserRole.ORGANIZATION)
    payload = {
        "title": "Blankets for a Delhi night shelter",
        "description": "Our shelter near the railway station is full and the nights are getting colder.",
        "urgency": "high",
        "people_affected": 40,
        "city": "Delhi",
        "items": [{"category": "blanket", "quantity": 20}],
    }
    body = client.post("/api/requests", json=payload, headers=auth(org)).json()
    priority = body["ai_priority_factors"]
    assert priority["cold_outlook"]["level"] == "severe_cold_wave"
    assert priority["cold_outlook"]["source"] == "demo"
    assert next(f["points"] for f in priority["factors"] if f["key"] == "winter") == 15
    assert any("demo cold-wave scenario" in c for c in priority["caveats"])


def test_matching_run_reanalyses_priorities_with_the_forecast(client, db, auth, use_weather):
    use_weather("off")
    seed(db)
    admin = auth(db.scalar(select(User).where(User.email == "admin@wintercare.demo")))

    def run_and_read() -> dict:
        client.post("/api/matching/run", headers=admin)
        return {r["city"]: r["priority"] for r in client.get("/api/matching", headers=admin).json()["requests"]}

    before = run_and_read()
    assert before["Shimla"]["cold_outlook"] is None

    use_weather("demo")
    after = run_and_read()
    assert after["Shimla"]["cold_outlook"]["level"] == "cold_wave"
    assert after["Leh"]["cold_outlook"]["level"] == "severe_cold_wave"
    assert after["Shimla"]["score"] == before["Shimla"]["score"] + 3  # winter severity 9 -> 12
