import pytest
from sqlalchemy.exc import IntegrityError

from app.models import DonationItem, InventoryMovement
from app.models.enums import MovementType, UserRole

NEW_DONATION = {
    "description": "I have 10 warm blankets and 5 woollen sweaters in good condition.",
    "pickup_city": "shimla",
    "items": [
        {"category": "blanket", "condition": "good", "quantity": 10},
        {"category": "sweater", "condition": "good", "quantity": 5},
    ],
}


@pytest.fixture
def donor(make_user):
    return make_user(UserRole.DONOR)


@pytest.fixture
def admin(make_user):
    return make_user(UserRole.ADMIN)


def submit(client, headers, payload=NEW_DONATION):
    return client.post("/api/donations", json=payload, headers=headers)


def test_donor_submits_pending_donation(client, donor, auth):
    response = submit(client, auth(donor))

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["pickup_city"] == "Shimla"
    assert body["total_quantity"] == 15
    assert body["donor"]["id"] == donor.id
    assert {i["category"]: i["quantity_available"] for i in body["items"]} == {"blanket": 10, "sweater": 5}


@pytest.mark.parametrize(
    "change",
    [
        {"items": []},
        {"items": [{"category": "blanket", "condition": "good", "quantity": 0}]},
        {"items": [{"category": "blanket", "condition": "good", "quantity": 1001}]},
        {"items": [{"category": "blanket", "condition": "poor", "quantity": 3}]},
        {"items": [{"category": "laptop", "condition": "good", "quantity": 3}]},
        {
            "items": [
                {"category": "blanket", "condition": "good", "quantity": 3},
                {"category": "blanket", "condition": "good", "quantity": 4},
            ]
        },
        {"pickup_city": "Atlantis"},
        {"description": "hi"},
    ],
)
def test_invalid_donations_are_rejected(client, donor, auth, change):
    assert submit(client, auth(donor), {**NEW_DONATION, **change}).status_code == 422


@pytest.mark.parametrize("role", [UserRole.VOLUNTEER, UserRole.ORGANIZATION, UserRole.ADMIN])
def test_only_donors_can_submit(client, make_user, auth, role):
    assert submit(client, auth(make_user(role))).status_code == 403


def test_donors_only_see_their_own_donations(client, make_user, auth):
    alice, bob = make_user(UserRole.DONOR), make_user(UserRole.DONOR)
    alice_donation = submit(client, auth(alice)).json()
    submit(client, auth(bob))

    listed = client.get("/api/donations", headers=auth(alice)).json()
    assert [d["id"] for d in listed] == [alice_donation["id"]]
    assert client.get(f"/api/donations/{alice_donation['id']}", headers=auth(bob)).status_code == 404


def test_admin_approval_adds_stock_and_records_movements(client, donor, admin, auth, db):
    donation = submit(client, auth(donor)).json()

    response = client.post(f"/api/donations/{donation['id']}/approve", headers=auth(admin))

    assert response.status_code == 200
    assert response.json()["status"] == "APPROVED"
    inventory = {c["category"]: c for c in client.get("/api/inventory", headers=auth(admin)).json()["categories"]}
    assert inventory["blanket"]["available"] == 10
    assert inventory["sweater"]["available"] == 5
    movements = db.query(InventoryMovement).all()
    assert sorted((m.movement_type, m.quantity) for m in movements) == [
        (MovementType.RECEIVED, 5),
        (MovementType.RECEIVED, 10),
    ]


def test_donation_cannot_be_approved_twice(client, donor, admin, auth, db):
    donation = submit(client, auth(donor)).json()
    client.post(f"/api/donations/{donation['id']}/approve", headers=auth(admin))

    second = client.post(f"/api/donations/{donation['id']}/approve", headers=auth(admin))

    assert second.status_code == 409
    assert "approved and cannot be approved" in second.json()["detail"]
    assert db.query(InventoryMovement).count() == 2  # stock was not counted twice


def test_simultaneous_approvals_only_apply_once(client, donor, admin, auth, session_factory):
    """Two admins load the same PENDING donation; the slower one must be refused, not double-count stock."""
    from app.models import Donation
    from app.models.enums import DonationStatus
    from app.services.errors import ConflictError
    from app.services.workflow import change_status

    donation_id = submit(client, auth(donor)).json()["id"]
    slow_session = session_factory()
    stale_copy = slow_session.get(Donation, donation_id)  # still PENDING in this session

    client.post(f"/api/donations/{donation_id}/approve", headers=auth(admin))  # fast admin wins

    with pytest.raises(ConflictError, match="changed by someone else"):
        change_status(
            slow_session, stale_copy, to=DonationStatus.APPROVED, allowed_from={DonationStatus.PENDING}, action="approved"
        )
    slow_session.close()


def test_donor_cannot_approve(client, donor, auth):
    donation = submit(client, auth(donor)).json()
    assert client.post(f"/api/donations/{donation['id']}/approve", headers=auth(donor)).status_code == 403


def test_reject_requires_reason_and_is_final(client, donor, admin, auth):
    donation = submit(client, auth(donor)).json()
    url = f"/api/donations/{donation['id']}"

    assert client.post(f"{url}/reject", json={}, headers=auth(admin)).status_code == 422
    rejected = client.post(f"{url}/reject", json={"reason": "Items are damaged."}, headers=auth(admin))
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "REJECTED"
    assert rejected.json()["rejection_reason"] == "Items are damaged."
    assert client.post(f"{url}/approve", headers=auth(admin)).status_code == 409


def test_cancelling_an_approved_donation_withdraws_stock(client, donor, admin, auth):
    donation = submit(client, auth(donor)).json()
    client.post(f"/api/donations/{donation['id']}/approve", headers=auth(admin))

    cancelled = client.post(f"/api/donations/{donation['id']}/cancel", headers=auth(donor))

    assert cancelled.json()["status"] == "CANCELLED"
    inventory = client.get("/api/inventory", headers=auth(admin)).json()
    assert inventory["totals"]["available"] == 0
    assert inventory["recent_movements"][0]["movement_type"] == "WITHDRAWN"


def test_allocated_donation_cannot_be_cancelled(client, donor, admin, auth, db):
    donation = submit(client, auth(donor)).json()
    client.post(f"/api/donations/{donation['id']}/approve", headers=auth(admin))
    item = db.get(DonationItem, donation["items"][0]["id"])
    item.quantity_allocated = 4
    db.commit()

    response = client.post(f"/api/donations/{donation['id']}/cancel", headers=auth(donor))

    assert response.status_code == 409


def test_database_refuses_over_allocation(client, donor, auth, db):
    """Even buggy code cannot allocate more than a donation item holds - the CHECK constraint blocks it."""
    donation = submit(client, auth(donor)).json()
    item = db.get(DonationItem, donation["items"][0]["id"])
    item.quantity_allocated = item.quantity + 1

    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
