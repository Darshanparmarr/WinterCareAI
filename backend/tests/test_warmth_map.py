"""Warmth Map: GET /api/public/warmth-map and GET /api/warmth-map (app/services/warmth_map.py)."""

import pytest
from sqlalchemy import select

from app.models import ReliefRequest, User
from app.seed import seed


@pytest.fixture
def demo(db, auth):
    seed(db, story=True)

    def headers(prefix: str) -> dict[str, str]:
        return auth(db.scalar(select(User).where(User.email == f"{prefix}@wintercare.demo")))

    return headers


def by_city(body: dict) -> dict[str, dict]:
    return {city["city"]: city for city in body["cities"]}


def flows(body: dict, status: str) -> dict[tuple[str, str], int]:
    return {(f["from_city"], f["to_city"]): f["units"] for f in body["flows"] if f["status"] == status}


def test_public_map_shows_city_totals_and_flows_without_names(client, demo):
    response = client.get("/api/public/warmth-map")
    assert response.status_code == 200
    body = response.json()
    assert len(body["cities"]) == 16
    assert body["what_if"] is None and body["colder_by"] == 0

    assert flows(body, "delivered") == {("Jammu", "Srinagar"): 40, ("Dehradun", "Mussoorie"): 30, ("Darjeeling", "Gangtok"): 20}
    assert flows(body, "on_the_way") == {("Jammu", "Srinagar"): 20}
    assert flows(body, "proposed") == {}  # admins only

    cities = by_city(body)
    srinagar = cities["Srinagar"]
    assert (srinagar["units_delivered"], srinagar["units_on_the_way"]) == (40, 20)
    assert (srinagar["open_requests"], srinagar["people_waiting"], srinagar["units_needed"]) == (1, 45, 30)  # sleeping bags
    assert cities["Chandigarh"]["units_in_stock"] == 45
    assert cities["Shimla"]["units_in_stock"] == 30  # 15 + 10 blankets and 5 sweaters

    assert body["totals"] == {
        "units_delivered": 90,
        "units_on_the_way": 20,
        "open_requests": 6,
        "people_waiting": 310,
        "units_needed": 200,
        "units_in_stock": 130,
        "cities_in_cold_wave": 0,
        "cities_on_watch": 0,
        "cities_active": 12,
    }

    # City totals only: no organization, donor, volunteer or request names.
    for name in ("Hearthlight", "Snowline", "Imran", "Fatima", "Priya", "Jackets for", "@wintercare"):
        assert name not in response.text


def test_public_map_uses_the_forecast(client, demo, use_weather):
    use_weather("demo")
    body = client.get("/api/public/warmth-map").json()
    assert body["weather"]["source_label"] == "Demo scenario, not a real forecast"
    assert by_city(body)["Delhi"]["level"] == "severe_cold_wave"
    assert body["totals"]["cities_in_cold_wave"] == 8
    assert body["cities"][0]["level"] == "severe_cold_wave"


def test_admin_map_needs_an_admin(client, demo):
    assert client.get("/api/warmth-map").status_code == 401
    assert client.get("/api/warmth-map", headers=demo("donor")).status_code == 403


def test_admin_map_adds_the_flows_ai_matching_proposes(client, demo):
    admin = demo("admin")
    client.post("/api/matching/run", headers=admin)
    body = client.get("/api/warmth-map", headers=admin).json()
    assert flows(body, "proposed") == {
        ("Chandigarh", "Jaipur"): 30,
        ("Chandigarh", "Delhi"): 15,
        ("Shimla", "Shimla"): 20,
        ("Leh", "Leh"): 25,
        ("Lucknow", "Lucknow"): 25,
    }
    proposed = next(f for f in body["flows"] if f["status"] == "proposed" and f["to_city"] == "Delhi")
    assert proposed["categories"] == ["Jackets"]


def test_what_if_cold_snap_recomputes_levels_and_priorities_without_saving(client, db, demo):
    admin = demo("admin")
    stored = {r.id: r.ai_priority_score for r in db.scalars(select(ReliefRequest))}

    body = client.get("/api/warmth-map", params={"colder_by": 5}, headers=admin).json()
    assert body["colder_by"] == 5
    cities = by_city(body)
    # No forecast in use: each night starts from the typical January low, 5 °C colder.
    assert cities["Delhi"]["forecast_level"] == "normal"
    assert cities["Delhi"]["level"] == "severe_cold_wave"  # 2 °C on the plains
    assert cities["Jaipur"]["level"] == "cold_wave"  # 3 °C
    assert cities["Shimla"]["level"] == "cold_wave"  # -3 °C, 5 °C below normal in the hills

    rows = body["what_if"]
    assert [r["rank_what_if"] for r in rows] == list(range(1, len(rows) + 1))
    assert sorted(r["rank_now"] for r in rows) == list(range(1, len(rows) + 1))
    assert all(r["score_what_if"] >= r["score_now"] for r in rows)  # colder never lowers priority
    delhi = next(r for r in rows if r["city"] == "Delhi")
    assert (delhi["score_now"], delhi["score_what_if"]) == (69, 80)
    assert delhi["organization"] == "Hearthlight Shelter Trust"

    db.expire_all()
    assert {r.id: r.ai_priority_score for r in db.scalars(select(ReliefRequest))} == stored  # nothing saved


def test_what_if_on_top_of_a_forecast(client, demo, use_weather):
    use_weather("demo")
    body = client.get("/api/warmth-map", params={"colder_by": 2}, headers=demo("admin")).json()
    jaipur = by_city(body)["Jaipur"]
    assert (jaipur["forecast_level"], jaipur["level"]) == ("watch", "cold_wave")  # 4.0, 2.6, 1.9, 3.2 °C


@pytest.mark.parametrize("colder_by", [-1, 10.5, "lots"])
def test_what_if_range_is_validated(client, demo, colder_by):
    assert client.get("/api/warmth-map", params={"colder_by": colder_by}, headers=demo("admin")).status_code == 422
