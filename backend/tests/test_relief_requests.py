import pytest

from app.models.enums import UserRole

NEW_REQUEST = {
    "title": "Blankets for night shelter",
    "description": "Forty people are sleeping at our shelter and need blankets.",
    "urgency": "high",
    "people_affected": 40,
    "items": [{"category": "blanket", "quantity": 20}],
}


@pytest.fixture
def org(make_user):
    return make_user(UserRole.ORGANIZATION)


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


def submit(client, headers, payload=NEW_REQUEST):
    return client.post("/api/requests", json=payload, headers=headers)


def test_verified_organization_submits_request(client, org, auth):
    response = submit(client, auth(org))

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "SUBMITTED"
    assert body["city"] == "Shimla"  # defaults to the organization's city
    assert body["items"][0]["quantity_remaining"] == 20
    assert 0 <= body["ai_priority_score"] <= 100  # AI priority is analysed on submission
    assert body["ai_priority_factors"]["human_review"] == "required"


def test_unverified_organization_cannot_submit(client, make_user, auth):
    unverified = make_user(UserRole.ORGANIZATION, verified=False)

    response = submit(client, auth(unverified))

    assert response.status_code == 403
    assert "verified" in response.json()["detail"]


@pytest.mark.parametrize("role", [UserRole.DONOR, UserRole.VOLUNTEER, UserRole.ADMIN])
def test_only_organizations_can_submit(client, make_user, auth, role):
    assert submit(client, auth(make_user(role))).status_code == 403


@pytest.mark.parametrize(
    "change",
    [
        {"items": [{"category": "blanket", "quantity": 0}]},
        {"items": [{"category": "blanket", "quantity": 2}, {"category": "blanket", "quantity": 3}]},
        {"urgency": "whenever"},
        {"people_affected": 0},
        {"city": "Atlantis"},
    ],
)
def test_invalid_requests_are_rejected(client, org, auth, change):
    assert submit(client, auth(org), {**NEW_REQUEST, **change}).status_code == 422


def test_review_then_approve(client, org, admin, auth):
    request_id = submit(client, auth(org)).json()["id"]

    assert client.post(f"/api/requests/{request_id}/approve", headers=auth(admin)).status_code == 409  # must review first
    assert client.post(f"/api/requests/{request_id}/review", headers=auth(admin)).json()["status"] == "UNDER_REVIEW"
    approved = client.post(f"/api/requests/{request_id}/approve", headers=auth(admin))
    assert approved.json()["status"] == "APPROVED"

    inventory = client.get("/api/inventory", headers=auth(admin)).json()
    blanket = next(c for c in inventory["categories"] if c["category"] == "blanket")
    assert blanket["open_demand"] == 20
    assert blanket["shortfall"] == 20  # nothing in stock yet


def test_organizations_only_see_their_own_requests(client, make_user, auth):
    first, second = make_user(UserRole.ORGANIZATION), make_user(UserRole.ORGANIZATION)
    own = submit(client, auth(first)).json()
    submit(client, auth(second))

    assert [r["id"] for r in client.get("/api/requests", headers=auth(first)).json()] == [own["id"]]
    assert client.get(f"/api/requests/{own['id']}", headers=auth(second)).status_code == 404


def test_reject_and_cancel(client, org, admin, auth):
    first = submit(client, auth(org)).json()["id"]
    second = submit(client, auth(org)).json()["id"]

    rejected = client.post(f"/api/requests/{first}/reject", json={"reason": "Duplicate request."}, headers=auth(admin))
    assert rejected.json()["status"] == "REJECTED"
    assert client.post(f"/api/requests/{first}/cancel", headers=auth(org)).status_code == 409

    assert client.post(f"/api/requests/{second}/cancel", headers=auth(org)).json()["status"] == "CANCELLED"


def test_admin_filters_by_status(client, org, admin, auth):
    submitted = submit(client, auth(org)).json()["id"]
    reviewed = submit(client, auth(org)).json()["id"]
    client.post(f"/api/requests/{reviewed}/review", headers=auth(admin))

    listed = client.get("/api/requests", params={"status": "SUBMITTED"}, headers=auth(admin)).json()
    assert [r["id"] for r in listed] == [submitted]
