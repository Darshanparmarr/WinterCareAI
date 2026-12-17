"""AI matching through the API: recommendations, approval, volunteer delivery and fulfilment."""

import pytest
from sqlalchemy import select

from app.models import AIRecommendation, Donation, User
from app.core.enums import DonationStatus, RecommendationStatus, UserRole
from app.seed import seed
from app.services.errors import ConflictError


@pytest.fixture
def demo(db, auth):
    """Seeded demo data, plus an Authorization header per demo account (by email prefix)."""
    seed(db)

    def headers(prefix: str) -> dict[str, str]:
        user = db.scalar(select(User).where(User.email == f"{prefix}@wintercare.demo"))
        return auth(user)

    return headers


def donation_id(db, description_start: str) -> int:
    return db.scalar(select(Donation.id).where(Donation.description.startswith(description_start)))


def request_named(overview, title_start):
    return next(r for r in overview["requests"] if r["title"].startswith(title_start))


def test_matching_reproduces_the_worked_example_and_ranks_requests(client, db, demo):
    admin = demo("admin")
    run = client.post("/api/matching/run", headers=admin).json()
    assert run == {
        "requests_analysed": 2,
        "recommendations": 3,
        "units_recommended": 45,
        "units_unmet": 30,
        "engine_run": {"runtime": "local", "note": None},
    }

    overview = client.get("/api/matching", headers=admin).json()
    # The critical Leh request outranks the high-priority Shimla one.
    assert [r["title"][:20] for r in overview["requests"]] == ["Thermal wear for fam", "Blankets for the Rid"]
    assert overview["requests"][0]["priority"]["level"] == "critical"

    shelter = request_named(overview, "Blankets for the Ridge")
    a, b = donation_id(db, "15 warm blankets"), donation_id(db, "10 double blankets")
    assert [(r["donation"]["id"], r["quantity"], r["rank"]) for r in shelter["recommendations"]] == [(a, 15, 1), (b, 5, 2)]
    first = shelter["recommendations"][0]
    assert first["distance_km"] == 4.0
    assert first["donation"]["donor_name"] == "Priya Mehta"
    assert "4.0 km from Snowline Relief Collective" in first["explanation"]

    leh = request_named(overview, "Thermal wear")
    thermal, gloves = leh["match_summary"]["items"]
    assert (thermal["recommended"], thermal["unmet"]) == (25, 5)
    assert "hygiene rule" in thermal["excluded"][0]["reason"]  # the used thermals are kept out
    assert (gloves["recommended"], gloves["unmet"]) == (0, 25)  # gloves are still pending review

    assert overview["stats"]["pending_recommendations"] == 3


def test_full_lifecycle_from_approval_to_fulfilment(client, db, demo):
    admin, rohan, sana, donor = demo("admin"), demo("volunteer"), demo("sana"), demo("donor")
    client.post("/api/matching/run", headers=admin)
    shelter = request_named(client.get("/api/matching", headers=admin).json(), "Blankets for the Ridge")

    allocations = client.post(f"/api/matching/requests/{shelter['id']}/approve", headers=admin).json()
    assert [(d["quantity"], d["status"]) for d in allocations] == [(15, "ALLOCATED"), (5, "ALLOCATED")]

    stock = {c["category"]: c for c in client.get("/api/inventory", headers=admin).json()["categories"]}
    assert (stock["blanket"]["allocated"], stock["blanket"]["available"], stock["blanket"]["open_demand"]) == (20, 5, 0)

    # Fully allocated is not fulfilled: nothing has been delivered yet.
    request = client.get(f"/api/requests/{shelter['id']}", headers=admin).json()
    assert request["status"] == "APPROVED"
    assert db.get(Donation, donation_id(db, "15 warm blankets")).status == DonationStatus.ASSIGNED

    volunteers = {v["full_name"]: v["id"] for v in client.get("/api/distributions/volunteers", headers=admin).json()}
    first, second = allocations
    client.post(f"/api/distributions/{first['id']}/assign", json={"volunteer_id": volunteers["Rohan Verma"]}, headers=admin)
    client.post(f"/api/distributions/{second['id']}/assign", json={"volunteer_id": volunteers["Sana Qureshi"]}, headers=admin)

    [task] = client.get("/api/tasks", headers=rohan).json()
    assert task["distribution"]["donation"]["donor"]["full_name"] == "Priya Mehta"  # pickup contact
    assert task["distribution"]["request"]["contact"]["full_name"] == "Kavya Nair"  # drop-off contact
    assert client.post(f"/api/tasks/{task['id']}/deliver", headers=rohan).status_code == 409  # not picked up yet
    for step in ("accept", "pickup"):
        assert client.post(f"/api/tasks/{task['id']}/{step}", headers=rohan).status_code == 200
    a_status = client.get(f"/api/donations/{donation_id(db, '15 warm blankets')}", headers=donor).json()["status"]
    assert a_status == "COLLECTED"
    delivered = client.post(f"/api/tasks/{task['id']}/deliver", headers=rohan).json()
    assert delivered["status"] == "DELIVERED"
    assert client.get(f"/api/requests/{shelter['id']}", headers=admin).json()["status"] == "PARTIALLY_FULFILLED"

    [task_b] = client.get("/api/tasks", headers=sana).json()
    for step in ("accept", "pickup", "deliver"):
        assert client.post(f"/api/tasks/{task_b['id']}/{step}", headers=sana).status_code == 200

    done = client.get(f"/api/requests/{shelter['id']}", headers=admin).json()
    assert done["status"] == "FULFILLED"
    assert [(i["quantity_fulfilled"], i["quantity_requested"]) for i in done["items"]] == [(20, 20)]

    # Donation A is fully delivered; B delivered 5 and keeps 5 in stock, so it stays assigned.
    a = client.get(f"/api/donations/{donation_id(db, '15 warm blankets')}", headers=donor).json()
    assert a["status"] == "DELIVERED"
    assert [(x["organization_name"], x["quantity"], x["status"]) for x in a["allocations"]] == [
        ("Snowline Relief Collective", 15, "DELIVERED")
    ]
    assert db.get(Donation, donation_id(db, "10 double blankets")).status == DonationStatus.ASSIGNED
    stock = {c["category"]: c for c in client.get("/api/inventory", headers=admin).json()["categories"]}
    assert (stock["blanket"]["delivered"], stock["blanket"]["available"]) == (20, 5)
    ledger = [m["movement_type"] for m in client.get("/api/inventory", headers=admin).json()["recent_movements"][:4]]
    assert ledger == ["DISTRIBUTED", "DISTRIBUTED", "ALLOCATED", "ALLOCATED"]


def test_competing_recommendations_cannot_over_allocate(client, db, demo, session_factory):
    """Two pending recommendations claim the same 15 blankets (e.g. from two overlapping runs)."""
    admin = demo("admin")
    client.post("/api/matching/run", headers=admin)
    original = db.scalars(select(AIRecommendation).where(AIRecommendation.recommended_quantity == 15)).one()
    duplicate = AIRecommendation(
        request_item_id=original.request_item_id, donation_item_id=original.donation_item_id, rank=9,
        recommended_quantity=15, score=50, factors={}, explanation="Duplicate claim on the same stock.",
    )
    db.add(duplicate)
    db.commit()

    assert client.post(f"/api/matching/recommendations/{original.id}/approve", headers=admin).status_code == 200
    refused = client.post(f"/api/matching/recommendations/{duplicate.id}/approve", headers=admin)
    assert refused.status_code == 409
    assert "no longer has 15 blankets available" in refused.json()["detail"]

    stock = {c["category"]: c for c in client.get("/api/inventory", headers=admin).json()["categories"]}
    assert stock["blanket"]["allocated"] == 15  # not 30
    shelter = request_named(client.get("/api/matching", headers=admin).json(), "Blankets for the Ridge")
    assert any(r["stale"] for r in shelter["recommendations"])  # the duplicate is flagged for a re-run


def test_simultaneous_approval_of_one_recommendation_applies_once(client, db, demo, session_factory):
    from app.services.workflow import change_status

    admin = demo("admin")
    client.post("/api/matching/run", headers=admin)
    rec_id = db.scalar(select(AIRecommendation.id).where(AIRecommendation.recommended_quantity == 15))
    slow_session = session_factory()
    stale_copy = slow_session.get(AIRecommendation, rec_id)  # still PENDING in this session

    assert client.post(f"/api/matching/recommendations/{rec_id}/approve", headers=admin).status_code == 200
    with pytest.raises(ConflictError, match="changed by someone else"):
        change_status(
            slow_session, stale_copy, to=RecommendationStatus.APPROVED,
            allowed_from={RecommendationStatus.PENDING}, action="approved",
        )
    slow_session.close()
    assert client.post(f"/api/matching/recommendations/{rec_id}/approve", headers=admin).status_code == 409


def test_rejected_pairing_is_not_recommended_again(client, db, demo):
    admin = demo("admin")
    client.post("/api/matching/run", headers=admin)
    shelter = request_named(client.get("/api/matching", headers=admin).json(), "Blankets for the Ridge")
    first = shelter["recommendations"][0]
    assert client.post(f"/api/matching/recommendations/{first['id']}/reject", headers=admin).status_code == 200

    client.post("/api/matching/run", headers=admin)
    shelter = request_named(client.get("/api/matching", headers=admin).json(), "Blankets for the Ridge")
    assert [r["donation"]["id"] for r in shelter["recommendations"]] == [donation_id(db, "10 double blankets")]
    excluded = shelter["match_summary"]["items"][0]["excluded"]
    assert excluded[0]["reason"] == "An administrator rejected this match earlier."
    assert shelter["match_summary"]["unmet"] == 10


def test_cancelling_an_allocation_returns_stock(client, db, demo):
    admin = demo("admin")
    client.post("/api/matching/run", headers=admin)
    rec_id = db.scalar(select(AIRecommendation.id).where(AIRecommendation.recommended_quantity == 15))
    allocation = client.post(f"/api/matching/recommendations/{rec_id}/approve", headers=admin).json()
    rohan = client.get("/api/distributions/volunteers", headers=admin).json()[0]["id"]
    client.post(f"/api/distributions/{allocation['id']}/assign", json={"volunteer_id": rohan}, headers=admin)

    cancelled = client.post(f"/api/distributions/{allocation['id']}/cancel", headers=admin).json()
    assert cancelled["status"] == "CANCELLED"
    assert cancelled["assignment"]["status"] == "CANCELLED"
    stock = {c["category"]: c for c in client.get("/api/inventory", headers=admin).json()["categories"]}
    assert (stock["blanket"]["allocated"], stock["blanket"]["available"]) == (0, 25)
    assert db.get(Donation, donation_id(db, "15 warm blankets")).status == DonationStatus.APPROVED
    assert client.get("/api/inventory", headers=admin).json()["recent_movements"][0]["movement_type"] == "RELEASED"
    assert client.post(f"/api/distributions/{allocation['id']}/cancel", headers=admin).status_code == 409


def test_one_active_volunteer_per_allocation_and_reassignment_after_decline(client, db, demo):
    admin, rohan_headers = demo("admin"), demo("volunteer")
    client.post("/api/matching/run", headers=admin)
    rec_id = db.scalar(select(AIRecommendation.id).where(AIRecommendation.recommended_quantity == 15))
    allocation = client.post(f"/api/matching/recommendations/{rec_id}/approve", headers=admin).json()
    volunteers = {v["full_name"]: v for v in client.get("/api/distributions/volunteers", headers=admin).json()}
    rohan, sana = volunteers["Rohan Verma"]["id"], volunteers["Sana Qureshi"]["id"]
    url = f"/api/distributions/{allocation['id']}/assign"

    assert client.post(url, json={"volunteer_id": rohan}, headers=admin).status_code == 200
    assert client.post(url, json={"volunteer_id": sana}, headers=admin).status_code == 409

    [task] = client.get("/api/tasks", headers=rohan_headers).json()
    declined = client.post(f"/api/tasks/{task['id']}/decline", json={"reason": "Vehicle broke down."}, headers=rohan_headers)
    assert (declined.json()["status"], declined.json()["notes"]) == ("DECLINED", "Vehicle broke down.")
    reassigned = client.post(url, json={"volunteer_id": sana}, headers=admin).json()
    assert reassigned["assignment"]["volunteer"]["full_name"] == "Sana Qureshi"


def test_volunteers_only_see_and_update_their_own_tasks(client, db, demo):
    admin = demo("admin")
    client.post("/api/matching/run", headers=admin)
    rec_id = db.scalar(select(AIRecommendation.id).where(AIRecommendation.recommended_quantity == 15))
    allocation = client.post(f"/api/matching/recommendations/{rec_id}/approve", headers=admin).json()
    rohan = db.scalar(select(User.id).where(User.email == "volunteer@wintercare.demo"))
    client.post(f"/api/distributions/{allocation['id']}/assign", json={"volunteer_id": rohan}, headers=admin)
    [task] = client.get("/api/tasks", headers=demo("volunteer")).json()

    assert client.get("/api/tasks", headers=demo("sana")).json() == []
    assert client.post(f"/api/tasks/{task['id']}/accept", headers=demo("sana")).status_code == 404


def test_organizations_see_their_matches_without_donor_details(client, demo):
    client.post("/api/matching/run", headers=demo("admin"))
    overview = client.get("/api/matching", headers=demo("ngo")).json()

    assert {r["organization"]["name"] for r in overview["requests"]} == {"Snowline Relief Collective"}
    recs = overview["requests"][0]["recommendations"]
    assert recs and all(r["donation"]["donor_name"] is None for r in recs)
    assert client.get("/api/matching", headers=demo("tenzin")).json()["requests"][0]["title"].startswith("Thermal")


@pytest.mark.parametrize(
    ("method", "url", "role"),
    [
        ("post", "/api/matching/run", UserRole.ORGANIZATION),
        ("post", "/api/matching/recommendations/1/approve", UserRole.ORGANIZATION),
        ("get", "/api/matching", UserRole.DONOR),
        ("get", "/api/matching", UserRole.VOLUNTEER),
        ("get", "/api/distributions", UserRole.VOLUNTEER),
        ("post", "/api/distributions/1/assign", UserRole.ORGANIZATION),
        ("get", "/api/tasks", UserRole.ADMIN),
        ("post", "/api/tasks/1/accept", UserRole.DONOR),
        ("post", "/api/ai/classify", UserRole.VOLUNTEER),
    ],
)
def test_role_permissions(client, make_user, auth, method, url, role):
    body = {"json": {"volunteer_id": 1, "description": "x" * 5}} if method == "post" else {}
    response = getattr(client, method)(url, headers=auth(make_user(role)), **body)
    assert response.status_code == 403


def test_ai_runs_on_submission_and_classify_endpoint_previews(client, make_user, auth):
    donor, org = make_user(UserRole.DONOR), make_user(UserRole.ORGANIZATION)

    donation = client.post(
        "/api/donations",
        json={
            "description": "12 pairs of woollen gloves, brand new",
            "pickup_city": "Shimla",
            "items": [{"category": "gloves", "condition": "new", "quantity": 10}],
        },
        headers=auth(donor),
    ).json()
    assert donation["ai_classification"]["status"] == "review"
    assert "the description says 12, but 10 are listed" in donation["ai_classification"]["checks"][0]["message"]

    preview = client.post("/api/ai/classify", json={"description": "10 blankets and 5 sweaters, good condition"}, headers=auth(donor))
    assert [(i["category"], i["quantity"], i["condition"]) for i in preview.json()["items"]] == [
        ("blanket", 10, "good"), ("sweater", 5, "good")
    ]

    request = client.post(
        "/api/requests",
        json={
            "title": "Gloves for porters",
            "description": "Porters carrying loads over the pass need warm gloves this week.",
            "urgency": "high",
            "people_affected": 30,
            "items": [{"category": "gloves", "quantity": 30}],
        },
        headers=auth(org),
    ).json()
    assert request["ai_priority_level"] in {"medium", "high", "critical"}
    assert [f["key"] for f in request["ai_priority_factors"]["factors"]][0] == "urgency"
