from datetime import UTC, datetime, timedelta

from app.ai.priority import PriorityInput, analyse_priority, level_for
from app.models.enums import ItemCategory as C
from app.models.enums import Urgency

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
