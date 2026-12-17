"""The cold-wave early warning (app/ai/appeals.py): which cities get an appeal, for what, and how it reads."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from app.ai import ENGINE_VERSION
from app.ai.appeals import RequestInfo, plan_appeals
from app.ai.coldwave import Forecast, Night
from app.ai.matching import Lot, Need
from app.core.enums import ItemCategory, ItemCondition
from app.core.locations import get_city
from app.services.weather import demo_forecasts

TODAY = date(2026, 12, 19)  # a Saturday; in the demo scenario the cold arrives from Mon 21 Dec
FORECASTS = demo_forecasts(TODAY)


def need(request_id: int, item_id: int, city: str, category: str, remaining: int, score: float = 60) -> Need:
    place = get_city(city)
    return Need(
        request_item_id=item_id,
        request_id=request_id,
        category=ItemCategory(category),
        remaining=remaining,
        priority_score=score,
        priority_level="high",
        latitude=place.latitude,
        longitude=place.longitude,
        organization=f"Relief group {request_id}",
        submitted_at=datetime(2026, 12, 17, 4, tzinfo=UTC),
    )


def lot(item_id: int, city: str, category: str, available: int, condition: str = "good") -> Lot:
    place = get_city(city)
    return Lot(
        donation_item_id=item_id,
        donation_id=item_id,
        category=ItemCategory(category),
        condition=ItemCondition(condition),
        available=available,
        latitude=place.latitude,
        longitude=place.longitude,
        city=city,
    )


def plan(needs, lots, requests, forecasts=FORECASTS, blocked=frozenset()):
    return plan_appeals(forecasts, needs, lots, requests, TODAY, blocked)


def test_a_city_at_risk_gets_an_appeal_for_what_stock_cannot_cover():
    report = plan(
        [need(1, 1, "Srinagar", "sleeping_bag", 30)],
        [lot(1, "Jammu", "sleeping_bag", 12)],
        [RequestInfo(1, "Srinagar", 45)],
    )
    assert report["engine"] == ENGINE_VERSION
    assert (report["for_date"], report["forecast_source"]) == ("2026-12-19", "demo")
    [appeal] = report["appeals"]
    assert appeal == {
        "city": "Srinagar",
        "state": "Jammu and Kashmir",
        "level": "cold_wave",
        "label": "Cold wave",
        "starts": "2026-12-22",
        "ends": "2026-12-23",
        "nights_away": 3,
        "coldest_low_c": -7.0,
        "items": [{"category": "sleeping_bag", "label": "Sleeping bags", "short": 18, "needed": 30}],
        "short_total": 18,
        "needed_total": 30,
        "people": 45,
        "requests": 1,
        "message_en": "Cold wave in Srinagar from Tue 22 Dec, with lows down to −7 °C. Still needed: 18 sleeping bags, for 45 people.",
        "message_hi": "श्रीनगर में मंगलवार, 22 दिसंबर से शीत लहर, न्यूनतम तापमान −7 °C तक। अभी भी चाहिए: 18 स्लीपिंग बैग, 45 लोगों के लिए।",
        "rank": 1,
    }


def test_covered_cities_and_cities_without_requests_are_listed_for_the_admin_only():
    report = plan(
        [need(1, 1, "Shimla", "blanket", 20)],
        [lot(1, "Shimla", "blanket", 25)],
        [RequestInfo(1, "Shimla", 30)],
    )
    assert report["appeals"] == []
    assert [(c["city"], c["needed_total"]) for c in report["covered"]] == [("Shimla", 20)]
    # Every other city at risk in the demo scenario has no open request.
    assert {c["city"] for c in report["no_requests"]} == {
        "Delhi", "Manali", "Leh", "Chandigarh", "Lucknow", "Dehradun", "Srinagar", "Jaipur", "Mussoorie",
    }
    assert report["cities_at_risk"] == 10
    assert report["summary"] == "10 cities face cold-wave conditions, and current stock can cover every open need there."


def test_a_shortfall_where_no_cold_wave_is_coming_raises_no_appeal():
    report = plan([need(1, 1, "Gangtok", "jacket", 20)], [], [RequestInfo(1, "Gangtok", 20)])
    assert report["appeals"] == [] and report["covered"] == []
    assert "Gangtok" not in {c["city"] for c in report["no_requests"]}


def test_appeals_rank_by_severity_then_how_soon_then_how_much_is_missing():
    needs = [
        need(1, 1, "Jaipur", "jacket", 90),  # watch: the biggest shortfall, still last
        need(2, 2, "Srinagar", "sleeping_bag", 10),  # cold wave from Tue
        need(3, 3, "Chandigarh", "blanket", 5),  # cold wave from Mon: sooner, so before Srinagar
        need(4, 4, "Leh", "gloves", 3),  # severe cold wave from Tue
        need(5, 5, "Delhi", "blanket", 2),  # severe cold wave from Mon: first
    ]
    requests = [RequestInfo(i, city, 10) for i, city in enumerate(["Jaipur", "Srinagar", "Chandigarh", "Leh", "Delhi"], start=1)]
    report = plan(needs, [], requests)
    assert [(a["rank"], a["city"]) for a in report["appeals"]] == [
        (1, "Delhi"), (2, "Leh"), (3, "Chandigarh"), (4, "Srinagar"), (5, "Jaipur"),
    ]
    assert report["summary"] == (
        "10 cities face cold-wave conditions. Warmth is still missing in Delhi, Leh, Chandigarh, Srinagar and Jaipur."
    )


def test_items_and_people_add_up_per_city():
    report = plan(
        [
            need(1, 1, "Leh", "gloves", 25),
            need(1, 2, "Leh", "thermal_wear", 30),
            need(2, 3, "Leh", "thermal_wear", 10, score=80),  # served first
            need(3, 4, "Leh", "blanket", 5),
        ],
        [lot(1, "Leh", "thermal_wear", 35, "new"), lot(2, "Leh", "blanket", 5)],
        [RequestInfo(1, "Leh", 60), RequestInfo(2, "Leh", 15), RequestInfo(3, "Leh", None)],
    )
    [appeal] = report["appeals"]
    assert [(i["category"], i["short"], i["needed"]) for i in appeal["items"]] == [("gloves", 25, 25), ("thermal_wear", 5, 40)]
    assert (appeal["short_total"], appeal["needed_total"]) == (30, 70)
    # Only request 1 is still short (request 2 is served first, request 3 is covered).
    assert (appeal["requests"], appeal["people"]) == (1, 60)
    assert appeal["message_en"].endswith("Still needed: 25 pairs of gloves and 5 thermal wear sets, for 60 people.")
    assert "25 जोड़ी दस्ताने और 5 थर्मल सेट" in appeal["message_hi"]


def test_singular_wording_and_unknown_people():
    report = plan([need(1, 1, "Leh", "gloves", 1)], [], [RequestInfo(1, "Leh", None)])
    [appeal] = report["appeals"]
    assert appeal["people"] == 0
    assert appeal["message_en"].endswith("Still needed: 1 pair of gloves.")
    assert appeal["message_hi"].endswith("अभी भी चाहिए: 1 जोड़ी दस्ताने।")


def test_a_watch_reads_as_a_single_night_and_tonight_says_tonight():
    tonight = {"Jaipur": Forecast("demo", tuple(Night(TODAY + timedelta(days=i), low) for i, low in enumerate((3.9, 7.0, 8.0))))}
    report = plan([need(1, 1, "Jaipur", "jacket", 5)], [], [RequestInfo(1, "Jaipur", 70)], forecasts=tonight)
    [appeal] = report["appeals"]
    assert (appeal["level"], appeal["nights_away"]) == ("watch", 0)
    assert appeal["message_en"] == "Cold-wave watch in Jaipur tonight, with a low of 3.9 °C. Still needed: 5 jackets, for 70 people."
    assert appeal["message_hi"] == "जयपुर में आज रात शीत लहर की आशंका, न्यूनतम तापमान 3.9 °C। अभी भी चाहिए: 5 जैकेट, 70 लोगों के लिए।"
    assert report["summary"] == "1 city faces cold-wave conditions. Warmth is still missing in Jaipur."


def test_rejected_pairings_stay_rejected_in_the_simulation():
    needs, lots, requests = [need(1, 1, "Delhi", "jacket", 40)], [lot(7, "Chandigarh", "jacket", 45, "new")], [RequestInfo(1, "Delhi", 60)]
    assert plan(needs, lots, requests)["appeals"] == []
    [appeal] = plan(needs, lots, requests, blocked=frozenset({(1, 7)}))["appeals"]
    assert (appeal["city"], appeal["short_total"]) == ("Delhi", 40)


def test_stock_the_condition_rules_exclude_does_not_count():
    """Used socks are never matched, so they cannot cover a need."""
    report = plan([need(1, 1, "Leh", "socks", 20)], [lot(1, "Leh", "socks", 50, "fair")], [RequestInfo(1, "Leh", 20)])
    assert [a["short_total"] for a in report["appeals"]] == [20]


def test_without_a_forecast_there_is_nothing_to_warn_about():
    report = plan([need(1, 1, "Leh", "gloves", 25)], [], [RequestInfo(1, "Leh", 60)], forecasts={})
    assert report["cities_at_risk"] == 0 and report["appeals"] == [] and report["forecast_source"] is None
    assert report["summary"] == "No forecast is in use, so the watch cannot see a cold wave coming."

    mild = {"Leh": replace(FORECASTS["Gangtok"])}  # Gangtok's mild nights, read as Leh's: far above normal
    report = plan([need(1, 1, "Leh", "gloves", 25)], [], [RequestInfo(1, "Leh", 60)], forecasts=mild)
    assert report["summary"] == "No city reaches IMD's cold-wave criteria in the forecast, so there are no appeals tonight."


@pytest.mark.parametrize("city", ["Atlantis", "leh"])
def test_request_cities_are_matched_by_name_and_unknown_ones_skipped(city):
    report = plan([need(1, 1, "Leh", "gloves", 25)], [], [RequestInfo(1, city, 60)])
    assert [a["city"] for a in report["appeals"]] == ([] if city == "Atlantis" else ["Leh"])


def test_planning_changes_nothing_it_is_given():
    needs, lots = [need(1, 1, "Delhi", "jacket", 40)], [lot(7, "Chandigarh", "jacket", 45, "new")]
    before = (list(needs), list(lots))
    plan(needs, lots, [RequestInfo(1, "Delhi", 60)])
    assert (needs, lots) == before and lots[0].available == 45
