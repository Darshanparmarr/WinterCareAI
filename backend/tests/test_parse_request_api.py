"""POST /api/ai/parse-request: Bol ke bataiye, the request form drafted from speech or text."""

import pytest

from app.core.enums import UserRole

HINDI = "हमें दिल्ली के रैन बसेरे में 60 लोगों के लिए 40 कंबल और 20 जैकेट चाहिए, तुरंत"


@pytest.mark.parametrize("role", [UserRole.ORGANIZATION, UserRole.ADMIN])
def test_organizations_and_admins_get_a_draft(client, make_user, auth, role):
    response = client.post("/api/ai/parse-request", json={"text": HINDI}, headers=auth(make_user(role)))
    assert response.status_code == 200
    body = response.json()
    assert body["engine_run"] == {"runtime": "local", "note": None}
    assert [(i["category"], i["quantity"], i["evidence"]) for i in body["items"]] == [
        ("blanket", 40, "40 कंबल"), ("jacket", 20, "20 जैकेट"),
    ]
    assert (body["people_affected"], body["urgency"], body["city"], body["language"]) == (60, "critical", "Delhi", "hi")
    assert body["title"] == "Blankets and jackets for 60 people at a night shelter"


@pytest.mark.parametrize(("role", "status"), [(UserRole.DONOR, 403), (UserRole.VOLUNTEER, 403), (None, 401)])
def test_other_roles_cannot_use_it(client, make_user, auth, role, status):
    headers = auth(make_user(role)) if role else {}
    assert client.post("/api/ai/parse-request", json={"text": HINDI}, headers=headers).status_code == status


@pytest.mark.parametrize("text", ["ab", "x" * 1001, ""])
def test_text_length_is_checked(client, make_user, auth, text):
    org = auth(make_user(UserRole.ORGANIZATION))
    assert client.post("/api/ai/parse-request", json={"text": text}, headers=org).status_code == 422


def test_nothing_is_stored(client, make_user, auth, db):
    from sqlalchemy import func, select

    from app.models import ReliefRequest

    org = auth(make_user(UserRole.ORGANIZATION))
    client.post("/api/ai/parse-request", json={"text": HINDI}, headers=org)
    assert db.scalar(select(func.count()).select_from(ReliefRequest)) == 0
