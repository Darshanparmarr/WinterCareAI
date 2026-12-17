from app.models.enums import UserRole
from tests.constants import PASSWORD

DONOR = {"full_name": "Priya Mehta", "email": "Priya@Example.org", "password": "Winter2026", "role": "donor"}


def test_register_donor_returns_token_and_user(client):
    response = client.post("/api/auth/register", json=DONOR)

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "priya@example.org"  # normalised to lower case
    assert body["user"]["role"] == "donor"
    assert body["user"]["organization"] is None
    assert "password" not in str(body).lower()  # hash never leaks


def test_register_organization_creates_unverified_org(client):
    response = client.post(
        "/api/auth/register",
        json={**DONOR, "email": "ngo@example.org", "role": "organization", "organization_name": "Frostline", "city": "manali"},
    )

    assert response.status_code == 201
    org = response.json()["user"]["organization"]
    assert org["name"] == "Frostline"
    assert org["city"] == "Manali"  # canonical city name
    assert org["is_verified"] is False


def test_register_rejects_admin_role(client):
    response = client.post("/api/auth/register", json={**DONOR, "role": "admin"})
    assert response.status_code == 422


def test_register_rejects_weak_password(client):
    response = client.post("/api/auth/register", json={**DONOR, "password": "onlyletters"})
    assert response.status_code == 422


def test_register_organization_requires_supported_city(client):
    response = client.post(
        "/api/auth/register",
        json={**DONOR, "role": "organization", "organization_name": "Frostline", "city": "Atlantis"},
    )
    assert response.status_code == 422


def test_register_duplicate_email_conflicts(client):
    client.post("/api/auth/register", json=DONOR)
    response = client.post("/api/auth/register", json={**DONOR, "email": "PRIYA@example.org"})
    assert response.status_code == 409


def test_login_and_me(client, make_user):
    user = make_user(UserRole.VOLUNTEER)

    login = client.post("/api/auth/login", json={"email": user.email.upper(), "password": PASSWORD})
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["id"] == user.id


def test_login_wrong_password_and_unknown_email_look_the_same(client, make_user):
    user = make_user(UserRole.DONOR)

    wrong_password = client.post("/api/auth/login", json={"email": user.email, "password": "Nope12345"})
    unknown_email = client.post("/api/auth/login", json={"email": "ghost@example.org", "password": "Nope12345"})

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_deactivated_user_cannot_log_in_or_use_token(client, make_user, auth, db):
    user = make_user(UserRole.DONOR)
    headers = auth(user)
    user.is_active = False
    db.commit()

    assert client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD}).status_code == 403
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_me_requires_valid_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


def test_meta_lists_form_options(client):
    body = client.get("/api/meta").json()
    assert {"value": "blanket", "label": "Blankets"} in body["categories"]
    assert [c["value"] for c in body["conditions"]] == ["new", "like_new", "good", "fair"]
    assert any(city["name"] == "Shimla" for city in body["cities"])
