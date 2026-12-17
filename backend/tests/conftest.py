"""Test fixtures: every test gets a fresh in-memory database and its own API client."""

import os

# Must be set before the app is imported (settings are read at import time).
os.environ["SECRET_KEY"] = "pytest-only-secret-key-0123456789-abcdefghijklmnop"
os.environ["DATABASE_URL"] = "sqlite://"
# No forecast unless a test asks for one: no network calls, and priorities use typical lows.
os.environ["WEATHER"] = "off"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import enable_sqlite_foreign_keys, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Organization, User  # noqa: E402
from app.services import weather  # noqa: E402
from app.core.enums import UserRole  # noqa: E402
from tests.constants import PASSWORD  # noqa: E402


@pytest.fixture
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def db(session_factory):
    session = session_factory()
    yield session
    session.close()


@pytest.fixture
def client(session_factory):
    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(db):
    """Create a user directly in the database. Organizations are verified unless told otherwise."""
    counter = {"n": 0}

    def _make(role: UserRole, *, verified: bool = True, city: str = "Shimla", name: str | None = None) -> User:
        counter["n"] += 1
        user = User(
            email=f"{role}{counter['n']}@test.example.org",
            password_hash=hash_password(PASSWORD),
            full_name=name or f"Test {role.title()} {counter['n']}",
            role=role,
        )
        if role == UserRole.ORGANIZATION:
            user.organization = Organization(
                name=f"Test Relief Org {counter['n']}",
                city=city,
                latitude=31.1048,
                longitude=77.1734,
                is_verified=verified,
            )
        db.add(user)
        db.commit()
        return user

    return _make


@pytest.fixture
def auth():
    """Build an Authorization header for a user."""

    def _auth(user: User) -> dict[str, str]:
        token = create_access_token(user.id, user.role, get_settings())
        return {"Authorization": f"Bearer {token}"}

    return _auth


@pytest.fixture
def use_weather(monkeypatch):
    """Switch the WEATHER setting for one test (the suite runs with WEATHER=off)."""
    weather.clear_cache()

    def _use(mode: str, **extra):
        settings = get_settings().model_copy(update={"weather": mode, **extra})
        monkeypatch.setattr(weather, "get_settings", lambda: settings)

    yield _use
    weather.clear_cache()
