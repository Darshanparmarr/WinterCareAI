"""Donor Warmth Journey: GET /api/donations/{id}/journey."""

import json

import pytest
from sqlalchemy import select

from app.core.enums import UserRole
from app.models import AIRecommendation, Donation, User
from app.seed import seed


@pytest.fixture
def demo(db, auth):
    """The worked example, plus an Authorization header per demo account (by email prefix)."""
    seed(db)

    def headers(prefix: str) -> dict[str, str]:
        return auth(db.scalar(select(User).where(User.email == f"{prefix}@wintercare.demo")))

    return headers


def donation_id(db, description_start: str) -> int:
    return db.scalar(select(Donation.id).where(Donation.description.startswith(description_start)))


def journey(client, headers, donation: int) -> dict:
    response = client.get(f"/api/donations/{donation}/journey", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def done(route: dict) -> list[str]:
    return [step["key"] for step in route["steps"] if step["at"]]


def allocate_priyas_blankets(client, db, admin) -> int:
    """Run AI matching and approve its 15-blanket recommendation (Priya's donation A)."""
    client.post("/api/matching/run", headers=admin)
    rec_id = db.scalar(select(AIRecommendation.id).where(AIRecommendation.recommended_quantity == 15))
    return client.post(f"/api/matching/recommendations/{rec_id}/approve", headers=admin).json()["id"]


def assign_rohan(client, db, admin, allocation: int) -> int:
    rohan = db.scalar(select(User.id).where(User.email == "volunteer@wintercare.demo"))
    assigned = client.post(f"/api/distributions/{allocation}/assign", json={"volunteer_id": rohan}, headers=admin)
    return assigned.json()["assignment"]["id"]


def test_follows_a_donation_from_ai_match_to_delivery(client, db, demo, use_weather):
    use_weather("demo")
    admin, donor, rohan = demo("admin"), demo("donor"), demo("volunteer")
    a = donation_id(db, "15 warm blankets")
    allocation = allocate_priyas_blankets(client, db, admin)

    trip = journey(client, donor, a)
    assert (trip["status"], trip["pickup_city"]) == ("ASSIGNED", "Shimla")
    assert trip["totals"] == {
        "pledged": 15,
        "in_stock": 0,
        "waiting_for_pickup": 15,
        "on_the_way": 0,
        "delivered": 0,
        "requests_reached": 0,
        "people_reached": 0,
        "cities": ["Shimla"],
    }
    [route] = trip["routes"]
    assert (route["organization_name"], route["city"], route["quantity"], route["label"]) == (
        "Snowline Relief Collective", "Shimla", 15, "Blankets"
    )
    assert (route["request_title"], route["people_affected"], route["distance_km"]) == (
        "Blankets for the Ridge night shelter", 40, 4.0
    )
    assert done(route) == ["matched", "approved"]
    assert [step["key"] for step in route["steps"]] == ["matched", "approved", "assigned", "picked_up", "delivered"]

    # Why it went there, as the AI saw it when it matched: the demo cold wave over Shimla.
    why = route["why"]
    assert why["rank"] == 1 and why["score"] > 0
    assert "4.0 km from Snowline Relief Collective" in why["explanation"]
    assert why["priority_summary"].startswith(why["priority_level"].capitalize() + " priority")
    assert why["cold_outlook"] == {"source": "demo", "level": "cold_wave", "label": "Cold wave", "coldest_low_c": -4.8}

    task = assign_rohan(client, db, admin, allocation)
    assert done(journey(client, donor, a)["routes"][0]) == ["matched", "approved", "assigned"]
    for step in ("accept", "pickup"):
        client.post(f"/api/tasks/{task}/{step}", headers=rohan)
    trip = journey(client, donor, a)
    assert (trip["totals"]["on_the_way"], done(trip["routes"][0])[-1]) == (15, "picked_up")
    client.post(f"/api/tasks/{task}/deliver", headers=rohan)

    trip = journey(client, donor, a)
    assert trip["status"] == "DELIVERED"
    assert (trip["totals"]["delivered"], trip["totals"]["requests_reached"], trip["totals"]["people_reached"]) == (15, 1, 40)
    [route] = trip["routes"]
    assert route["status"] == "DELIVERED"
    assert done(route) == ["matched", "approved", "assigned", "picked_up", "delivered"]
    times = [step["at"] for step in route["steps"]]
    assert times == sorted(times)
    assert route["steps"][-1]["label"] == "Delivered to Snowline Relief Collective in Shimla"


def test_journey_names_no_volunteer_and_no_contact_details(client, db, demo):
    admin, donor, rohan = demo("admin"), demo("donor"), demo("volunteer")
    a = donation_id(db, "15 warm blankets")
    task = assign_rohan(client, db, admin, allocate_priyas_blankets(client, db, admin))
    for step in ("accept", "pickup", "deliver"):
        client.post(f"/api/tasks/{task}/{step}", headers=rohan)

    text = json.dumps(journey(client, donor, a))
    for private in ("Rohan", "Verma", "Kavya", "@", "Asha"):  # volunteer, organization contact, admin, emails
        assert private not in text


def test_without_a_forecast_the_journey_keeps_the_priority_but_no_cold_wave(client, db, demo):
    admin, donor = demo("admin"), demo("donor")
    allocate_priyas_blankets(client, db, admin)  # the suite runs with WEATHER=off
    [route] = journey(client, donor, donation_id(db, "15 warm blankets"))["routes"]
    assert route["why"]["cold_outlook"] is None
    assert "priority" in route["why"]["priority_summary"]


def test_a_match_made_before_journeys_existed_still_shows_its_explanation(client, db, demo):
    admin, donor = demo("admin"), demo("donor")
    allocate_priyas_blankets(client, db, admin)
    rec = db.scalar(select(AIRecommendation).where(AIRecommendation.recommended_quantity == 15))
    rec.factors = {key: value for key, value in rec.factors.items() if key != "context"}
    db.commit()

    why = journey(client, donor, donation_id(db, "15 warm blankets"))["routes"][0]["why"]
    assert "Snowline Relief Collective" in why["explanation"]
    assert (why["priority_summary"], why["cold_outlook"]) == (None, None)


def test_before_and_without_a_match(client, db, demo):
    donor = demo("donor")
    pending = journey(client, donor, donation_id(db, "6 winter jackets"))
    assert pending["status"] == "PENDING"
    assert (pending["reviewed_at"], pending["routes"], pending["totals"]["in_stock"]) == (None, [], 0)
    assert pending["totals"]["pledged"] == 18

    approved = journey(client, donor, donation_id(db, "15 warm blankets"))
    assert approved["status"] == "APPROVED" and approved["reviewed_at"]
    assert (approved["routes"], approved["totals"]["in_stock"]) == ([], 15)


def test_a_cancelled_allocation_is_left_out_and_its_stock_counts_again(client, db, demo):
    admin, donor = demo("admin"), demo("donor")
    allocation = allocate_priyas_blankets(client, db, admin)
    client.post(f"/api/distributions/{allocation}/cancel", headers=admin)
    trip = journey(client, donor, donation_id(db, "15 warm blankets"))
    assert (trip["routes"], trip["totals"]["in_stock"], trip["totals"]["cities"]) == ([], 15, [])


def test_a_declined_task_waits_for_another_volunteer(client, db, demo):
    admin, donor, rohan = demo("admin"), demo("donor"), demo("volunteer")
    task = assign_rohan(client, db, admin, allocate_priyas_blankets(client, db, admin))
    client.post(f"/api/tasks/{task}/decline", json={"reason": "Vehicle broke down."}, headers=rohan)
    [route] = journey(client, donor, donation_id(db, "15 warm blankets"))["routes"]
    assert done(route) == ["matched", "approved"]


def test_only_the_donor_and_admins_can_follow_a_donation(client, db, demo, make_user, auth):
    a = donation_id(db, "15 warm blankets")
    assert client.get(f"/api/donations/{a}/journey", headers=demo("admin")).status_code == 200
    assert client.get(f"/api/donations/{a}/journey", headers=demo("neha")).status_code == 404  # another donor's
    assert client.get("/api/donations/9999/journey", headers=demo("donor")).status_code == 404
    for role in (UserRole.ORGANIZATION, UserRole.VOLUNTEER):
        assert client.get(f"/api/donations/{a}/journey", headers=auth(make_user(role))).status_code == 403
    assert client.get(f"/api/donations/{a}/journey").status_code == 401
