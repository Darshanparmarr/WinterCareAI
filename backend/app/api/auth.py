from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession, SettingsDep
from app.core.config import Settings
from app.core.locations import get_city
from app.core.security import create_access_token, dummy_password_hash, hash_password, verify_password
from app.models import Organization, User
from app.models.enums import UserRole
from app.schemas.user import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_response(user: User, settings: Settings) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.role, settings),
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: DbSession, settings: SettingsDep) -> TokenResponse:
    """Create a donor, volunteer or organization account and sign it in."""
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")

    user = User(email=email, password_hash=hash_password(body.password), full_name=body.full_name, role=body.role)
    if body.role == UserRole.ORGANIZATION:
        city = get_city(body.city)
        user.organization = Organization(
            name=body.organization_name, city=city.name, latitude=city.latitude, longitude=city.longitude
        )

    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two simultaneous registrations with the same email
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.") from None
    db.refresh(user)
    return _token_response(user, settings)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: DbSession, settings: SettingsDep) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None:
        verify_password(body.password, dummy_password_hash())  # equal timing for unknown emails
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been deactivated. Contact an administrator.")
    return _token_response(user, settings)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    """The signed-in user (used by the frontend to restore and refresh a session)."""
    return user
