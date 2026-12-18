"""Deliver before the cold: deadlines for allocations on their way (app/services/deadlines.py)."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models import User
from app.seed import seed
from app.services import deadlines
from app.services.weather import IST, Outlook, demo_forecasts, today_ist

TODAY = date(2026, 12, 19)  # a Saturday; the demo cold wave reaches Delhi on Mon 21 Dec
ARRIVALS = deadlines.cold_arrivals(Outlook("demo", "demo", demo_forecasts(TODAY)), TODAY)


def ist(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=IST)


def deadline(city="Delhi", pickup_city="Chandigarh", km=239.0, on_road_since=None, now=None, arrivals=ARRIVALS):
    return deadlines.deadline_for(
        city=city,
        pickup_city=pickup_city,
        distance_km=km,
        on_road_since=on_road_since,
        arrivals=arrivals,
        now=now or ist(19, 11, 30),
    )


# --- When the cold arrives ----------------------------------------------------------------


def test_the_cold_arrives_on_the_first_night_that_meets_the_criteria():
    delhi = ARRIVALS["Delhi"]
    assert (delhi.night, delhi.level, delhi.label) == (date(2026, 12, 21), "severe_cold_wave", "Severe cold wave")
    assert delhi.deliver_by == ist(21, 18)  # nightfall
    assert ARRIVALS["Jaipur"].night == date(2026, 12, 23)  # a one-night watch counts too
    assert ARRIVALS["Gangtok"] is None  # a forecast, but no cold-wave night
    assert len(ARRIVALS) == 16


def test_nights_already_past_are_ignored():
    outlook = Outlook("demo", "demo", demo_forecasts(TODAY))
    later = deadlines.cold_arrivals(outlook, TODAY + timedelta(days=3))
    assert later["Delhi"].night == date(2026, 12, 22)
    assert deadlines.cold_arrivals(outlook, TODAY + timedelta(days=5))["Jaipur"] is None


def test_without_a_forecast_no_city_has_a_deadline():
    assert deadlines.cold_arrivals(Outlook("off", "typical"), TODAY) == {}
    result = deadline(arrivals={})
    assert (result["state"], result["deliver_by"], result["leave_by"]) == ("no_forecast", None, None)
    assert result["summary"] == "No forecast is in use for Delhi, so there is no cold-wave deadline."


def test_a_city_the_cold_does_not_reach_has_no_deadline():
    result = deadline(city="Gangtok", pickup_city="Darjeeling", km=47)
    assert (result["state"], result["headline"]) == ("clear", "No cold wave forecast")


# --- Waiting for pickup -------------------------------------------------------------------


def test_waiting_for_pickup_says_when_to_leave():
    result = deadline()
    # 239 km x 1.3 at 30 km/h is about 10.4 h; nightfall on Mon 21 Dec minus that, rounded down.
    assert result["road_hours"] == 10.4
    assert result["leave_by"] == ist(21, 7, 30)
    assert result["deliver_by"] == ist(21, 18)
    assert (result["state"], result["cold_from"], result["label"]) == ("on_time", date(2026, 12, 21), "Severe cold wave")
    assert result["headline"] == "Leave Chandigarh by Mon 21 Dec, 7:30 am"
    assert result["summary"] == (
        "Leave Chandigarh by Mon 21 Dec, 7:30 am: the trip takes about 10 h, "
        "and the cold reaches Delhi at nightfall on Mon 21 Dec."
    )
    assert result["expected_at"] is None


def test_less_than_twelve_hours_to_spare_is_tight():
    result = deadline(now=ist(20, 20))
    assert (result["state"], result["headline"]) == ("tight", "Leave Chandigarh by tomorrow, 7:30 am")
    assert deadline(now=ist(21, 6))["headline"] == "Leave Chandigarh by today, 7:30 am"


def test_too_late_to_leave_is_flagged():
    result = deadline(now=ist(21, 8))
    assert (result["state"], result["headline"]) == ("late", "May arrive after the cold")
    assert result["summary"] == (
        "Even leaving now, the trip from Chandigarh (about 10 h) would end after the cold reaches Delhi "
        "at nightfall on Mon 21 Dec. A closer donation could get there first."
    )


def test_after_nightfall_the_cold_is_already_there():
    result = deadline(now=ist(21, 19))
    assert (result["state"], result["headline"]) == ("late", "The cold is already there")


def test_a_trip_within_the_city_is_a_delivery_time():
    result = deadline(city="Lucknow", pickup_city="Lucknow", km=0.0)
    assert result["headline"] == "Deliver by Tue 22 Dec, 6 pm"
    assert result["summary"] == "Deliver by Tue 22 Dec, 6 pm, within Lucknow: the cold reaches Lucknow at nightfall on Tue 22 Dec."


def test_long_trips_are_counted_in_days():
    result = deadline(city="Leh", pickup_city="Delhi", km=1900.0, now=ist(19, 11, 30))
    assert result["state"] == "late"
    assert "(about 3 days)" in result["summary"]


# --- On the road --------------------------------------------------------------------------


def test_on_the_road_long_enough_is_due_any_time_now():
    result = deadline(city="Srinagar", pickup_city="Jammu", km=151.0, on_road_since=ist(18, 11))
    assert (result["state"], result["headline"]) == ("on_time", "Expected any time now")
    assert result["summary"] == (
        "On the road and due any time now, well before the cold reaches Srinagar at nightfall on Tue 22 Dec."
    )
    assert result["leave_by"] is None
    assert result["expected_at"] == ist(19, 11, 30)


def test_on_the_road_the_arrival_is_estimated():
    # Picked up at 10 am in Jammu; about 6.5 h on the road, so around 5 pm, rounded up.
    result = deadline(city="Srinagar", pickup_city="Jammu", km=151.0, on_road_since=ist(19, 10))
    assert result["expected_at"] == ist(19, 17)
    assert result["headline"] == "Expected today, 5 pm"


def test_on_the_road_close_to_nightfall_is_tight_or_late():
    tight = deadline(on_road_since=ist(21, 0), now=ist(21, 0))
    assert (tight["state"], tight["headline"]) == ("tight", "Expected today, 10:30 am")
    assert tight["summary"].endswith("only hours before the cold reaches Delhi at nightfall on Mon 21 Dec.")
    late = deadline(on_road_since=ist(21, 10), now=ist(21, 10))
    assert (late["state"], late["headline"]) == ("late", "Expected after the cold")


def test_soonest_cold_first_then_no_deadline_then_finished():
    delhi, leh = deadline(), deadline(city="Leh", pickup_city="Leh", km=0.0)
    clear = deadline(city="Gangtok", pickup_city="Darjeeling", km=47)
    rows = [None, clear, leh, delhi]
    assert sorted(rows, key=deadlines.sort_key) == [delhi, leh, clear, None]


# --- Through the API, on the demo story ----------------------------------------------------


@pytest.fixture
def story(db, auth, use_weather):
    use_weather("demo")
    seed(db, story=True)

    def headers(prefix: str) -> dict[str, str]:
        return auth(db.scalar(select(User).where(User.email == f"{prefix}@wintercare.demo")))

    return headers


def approve(client, admin, *titles) -> list[dict]:
    client.post("/api/matching/run", headers=admin)
    overview = client.get("/api/matching", headers=admin).json()
    allocations = []
    for title in titles:
        [request] = [r for r in overview["requests"] if r["title"].startswith(title)]
        allocations += client.post(f"/api/matching/requests/{request['id']}/approve", headers=admin).json()
    return allocations


def test_the_distribution_list_puts_the_soonest_cold_first(client, story):
    admin = story("admin")
    approve(client, admin, "Sweaters for the children", "Jackets for rough sleepers")
    rows = client.get("/api/distributions", headers=admin).json()

    on_the_way = [(r["request"]["city"], r["status"], r["deadline"]["state"]) for r in rows[:3]]
    assert on_the_way == [
        ("Delhi", "ALLOCATED", "on_time"),  # the cold arrives in two nights
        ("Srinagar", "IN_TRANSIT", "on_time"),  # in three; already on the road
        ("Lucknow", "ALLOCATED", "on_time"),  # in three; a trip within the city
    ]
    delhi = rows[0]["deadline"]
    nightfall = datetime.combine(today_ist() + timedelta(days=2), datetime.min.time(), tzinfo=IST) + timedelta(hours=18)
    assert delhi["deliver_by"] == nightfall.astimezone(UTC).isoformat().replace("+00:00", "Z")
    assert delhi["headline"].startswith("Leave Chandigarh by ")
    assert delhi["source"] == "demo"  # the app labels the demo forecast
    assert rows[1]["deadline"]["headline"] == "Expected any time now"
    assert {r["status"] for r in rows[3:]} == {"DELIVERED"}
    assert all(r["deadline"] is None for r in rows[3:])


def test_volunteers_see_their_soonest_deadline_first(client, story):
    admin, fatima = story("admin"), story("fatima")
    [delhi] = approve(client, admin, "Jackets for rough sleepers")
    volunteer_id = client.get("/api/tasks", headers=fatima).json()[0]["distribution"]["assignment"]["volunteer"]["id"]
    assigned = client.post(f"/api/distributions/{delhi['id']}/assign", json={"volunteer_id": volunteer_id}, headers=admin)
    assert assigned.json()["deadline"]["state"] == "on_time"

    tasks = client.get("/api/tasks", headers=fatima).json()
    assert [(t["status"], t["distribution"]["request"]["city"]) for t in tasks] == [
        ("ASSIGNED", "Delhi"),
        ("PICKED_UP", "Srinagar"),
        ("DELIVERED", "Srinagar"),
    ]
    assert tasks[2]["distribution"]["deadline"] is None
    accepted = client.post(f"/api/tasks/{tasks[0]['id']}/accept", headers=fatima).json()
    assert accepted["distribution"]["deadline"]["headline"].startswith("Leave Chandigarh by ")


def test_without_a_forecast_allocations_have_no_deadline(client, story, use_weather):
    use_weather("off")
    rows = client.get("/api/distributions", headers=story("admin")).json()
    assert [(r["status"], r["deadline"] and r["deadline"]["state"]) for r in rows][:2] == [
        ("IN_TRANSIT", "no_forecast"),
        ("DELIVERED", None),
    ]
    assert rows[0]["deadline"]["source"] == "typical"


def test_the_matching_page_is_unchanged(client, story):
    admin = story("admin")
    approve(client, admin, "Jackets for rough sleepers")
    overview = client.get("/api/matching", headers=admin).json()
    [delhi] = [r for r in overview["requests"] if r["title"].startswith("Jackets for rough sleepers")]
    assert delhi["distributions"] and all(d["deadline"] is None for d in delhi["distributions"])
