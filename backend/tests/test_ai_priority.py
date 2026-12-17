from datetime import UTC, datetime, timedelta

from app.ai.coldwave import Forecast, Night
from app.ai.priority import PriorityInput, analyse_priority, level_for
from app.core.enums import ItemCategory as C
from app.core.enums import Urgency

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def analyse(**overrides):
    values = {
        "urgency": Urgency.HIGH,
        "people_affected": 40,
        "city": "Shimla",
        "submitted_at": NOW - timedelta(hours=2),
        "description": "Our night shelter near the Ridge is hosting 40 people as temperatures drop below zero.",
        "requested": {C.BLANKET: 20},
        "remaining": {C.BLANKET: 20},
        "eligible_stock": {C.BLANKET: 25},
    }
    values.update(overrides)
    return analyse_priority(PriorityInput(**values), now=NOW)


def points(result, key):
    return next(f["points"] for f in result["factors"] if f["key"] == key)


def test_shelter_request_scores_high_with_six_explained_factors():
    result = analyse()
    assert [f["key"] for f in result["factors"]] == ["urgency", "people", "winter", "essentials", "waiting", "coverage"]
    assert sum(f["max_points"] for f in result["factors"]) == 100
    assert result["score"] == 27 + 13 + 9 + 10 + 2 + 10
    assert result["level"] == "high"
    assert result["human_review"] == "required"
    assert result["summary"].startswith("High priority (71/100)")


def test_extreme_cold_and_more_people_raise_priority():
    leh = analyse(urgency=Urgency.CRITICAL, city="Leh", people_affected=60)
    assert points(leh, "winter") == 15
    assert points(leh, "people") == 16
    assert leh["level"] == "critical"
    assert leh["score"] > analyse()["score"]


def test_missing_information_is_scored_conservatively_and_flagged():
    result = analyse(people_affected=None, description="Need blankets.")
    assert points(result, "people") == 6
    caveats = " ".join(result["caveats"])
    assert "not reported" in caveats
    assert "description is brief" in caveats
    assert "not verified on the ground" in caveats


def test_stock_shortfall_lowers_actionability():
    result = analyse(requested={C.GLOVES: 25}, remaining={C.GLOVES: 25}, eligible_stock={})
    assert points(result, "coverage") == 0
    assert points(result, "essentials") == 5  # accessories count half
    assert "short of gloves" in next(f["detail"] for f in result["factors"] if f["key"] == "coverage")


def test_waiting_time_increases_points():
    assert points(analyse(submitted_at=NOW - timedelta(days=8)), "waiting") == 10
    assert points(analyse(submitted_at=NOW - timedelta(days=4)), "waiting") == 7


def test_difference_from_reported_urgency_is_explained():
    result = analyse(urgency=Urgency.LOW, people_affected=300, city="Leh")
    assert result["level"] != "low"
    assert any("higher than the reported urgency (low)" in c for c in result["caveats"])


def test_level_thresholds():
    assert [level_for(s) for s in (90, 75, 74, 55, 54, 35, 34, 0)] == [
        "critical", "critical", "high", "high", "medium", "medium", "low", "low"
    ]


# --- Cold-Wave Radar forecast -------------------------------------------------------------


def forecast(*lows, source="live"):
    start = NOW.date()
    return Forecast(source, tuple(Night(start + timedelta(days=i), low) for i, low in enumerate(lows)))


def winter_detail(result):
    return next(f["detail"] for f in result["factors"] if f["key"] == "winter")


def test_severe_cold_wave_forecast_raises_winter_severity_to_the_maximum():
    typical = analyse(city="Delhi")
    assert points(typical, "winter") == 4 and typical["cold_outlook"] is None
    severe = analyse(city="Delhi", forecast=forecast(8.2, 6.1, 3.6, 1.9, 1.6, 3.2, 5.8))
    assert points(severe, "winter") == 15
    assert severe["score"] == typical["score"] + 11
    assert "severe cold wave forecast in Delhi" in severe["summary"]
    assert severe["cold_outlook"]["level"] == "severe_cold_wave"
    assert severe["cold_outlook"]["spell"]["nights"] == 4
    assert winter_detail(severe).startswith("Delhi: Severe cold wave expected Sun 20 Dec to Wed 23 Dec")
    assert winter_detail(severe).endswith("Without the forecast: typical January nights around 7 °C (cool nights).")


def test_cold_wave_gives_at_least_12_points():
    # Dehradun's coldest forecast night (2.6 °C) alone would give 9 points.
    result = analyse(city="Dehradun", forecast=forecast(6.2, 4.9, 3.4, 2.6, 3.0, 4.1, 5.0))
    assert result["cold_outlook"]["level"] == "cold_wave"
    assert points(result, "winter") == 12


def test_colder_than_usual_forecast_without_a_cold_wave_still_counts():
    result = analyse(city="Delhi", forecast=forecast(8.0, 7.1, 5.5, 6.0))
    assert result["cold_outlook"]["level"] == "normal"
    assert points(result, "winter") == 6
    assert "the coldest night is Sun 20 Dec at 5.5 °C" in winter_detail(result)


def test_mild_forecast_never_lowers_winter_severity():
    result = analyse(city="Leh", forecast=forecast(-5.0, -6.0, -4.0))
    assert points(result, "winter") == points(analyse(city="Leh"), "winter") == 15


def test_demo_weather_is_flagged_in_the_caveats():
    result = analyse(city="Delhi", forecast=forecast(3.0, 2.0, source="demo"))
    assert any("demo cold-wave scenario, not a real forecast" in c for c in result["caveats"])
    assert "(demo scenario)" in winter_detail(result)


def test_distant_cold_wave_is_flagged_as_less_certain():
    soon = analyse(city="Delhi", forecast=forecast(8, 8, 3.5, 3.6, 8))
    later = analyse(city="Delhi", forecast=forecast(8, 8, 8, 8, 3.5, 3.6, 8))
    assert soon["cold_outlook"]["level"] == later["cold_outlook"]["level"] == "cold_wave"
    assert not any("less certain" in c for c in soon["caveats"])
    assert any("less certain" in c for c in later["caveats"])


def test_forecast_for_an_unknown_city_is_ignored():
    result = analyse(city="Atlantis", forecast=forecast(-30.0, -30.0))
    assert points(result, "winter") == 6 and result["cold_outlook"] is None
