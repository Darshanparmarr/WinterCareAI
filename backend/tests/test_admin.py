import pytest

from app.models.enums import UserRole
from app.seed import DEMO_PASSWORD, seed
from app.services.workflow import DONATION_TRANSITIONS, REQUEST_TRANSITIONS
from tests.constants import PASSWORD


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


def test_admin_verifies_organization_which_can_then_submit(client, make_user, admin, auth):
    org_user = make_user(UserRole.ORGANIZATION, verified=False)
    pending = client.get("/api/organizations", params={"verified": False}, headers=auth(admin)).json()
    assert [o["owner"]["id"] for o in pending] == [org_user.id]

    verified = client.post(f"/api/organizations/{pending[0]['id']}/verify", headers=auth(admin))
    assert verified.json()["is_verified"] is True
    assert client.post(f"/api/organizations/{pending[0]['id']}/verify", headers=auth(admin)).status_code == 409

    me = client.get("/api/auth/me", headers=auth(org_user)).json()
    assert me["organization"]["is_verified"] is True


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("get", "/api/organizations"),
        ("post", "/api/organizations/1/verify"),
        ("get", "/api/users"),
        ("get", "/api/inventory"),
    ],
)
@pytest.mark.parametrize("role", [UserRole.DONOR, UserRole.VOLUNTEER, UserRole.ORGANIZATION])
def test_admin_endpoints_reject_other_roles(client, make_user, auth, method, url, role):
    response = getattr(client, method)(url, headers=auth(make_user(role)))
    assert response.status_code == 403


def test_deactivated_user_is_locked_out(client, make_user, admin, auth):
    donor = make_user(UserRole.DONOR)

    response = client.patch(f"/api/users/{donor.id}/status", json={"is_active": False}, headers=auth(admin))

    assert response.json()["is_active"] is False
    assert client.post("/api/auth/login", json={"email": donor.email, "password": PASSWORD}).status_code == 403


def test_admin_cannot_deactivate_themselves(client, admin, auth):
    response = client.patch(f"/api/users/{admin.id}/status", json={"is_active": False}, headers=auth(admin))
    assert response.status_code == 409


def test_transition_tables_cover_every_status():
    from app.models.enums import DonationStatus, RequestStatus

    assert set(DONATION_TRANSITIONS) == set(DonationStatus)
    assert set(REQUEST_TRANSITIONS) == set(RequestStatus)


def test_seed_builds_the_worked_example(client, db):
    counts = seed(db)
    assert counts == {"users": 9, "donations": 9, "requests": 3}

    login = client.post("/api/auth/login", json={"email": "admin@wintercare.demo", "password": DEMO_PASSWORD})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    blankets = next(
        c for c in client.get("/api/inventory", headers=headers).json()["categories"] if c["category"] == "blanket"
    )
    assert blankets["available"] == 25  # Donation A (15) + Donation B (10); the rejected 8 are excluded
    assert blankets["open_demand"] == 20  # the approved shelter request (the Leh request needs no blankets)
    assert blankets["shortfall"] == 0

    pending_orgs = client.get("/api/organizations", params={"verified": False}, headers=headers).json()
    assert [o["name"] for o in pending_orgs] == ["Pinewood Night Shelter"]
