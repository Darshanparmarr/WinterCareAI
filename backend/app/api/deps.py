"""Shared FastAPI dependencies: database session, current user and role checks."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models import User
from app.models.enums import UserRole

DbSession = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]

_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    db: DbSession,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise _unauthorized("Not authenticated. Please log in.")
    user_id = decode_access_token(credentials.credentials, settings)
    if user_id is None:
        raise _unauthorized("Your session has expired. Please log in again.")
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Your account is not available. Please log in again.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole):
    """Dependency factory: allow only users whose role is in `roles`."""

    def checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have permission to perform this action.")
        return user

    return checker


AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
DonorUser = Annotated[User, Depends(require_roles(UserRole.DONOR))]
OrganizationUser = Annotated[User, Depends(require_roles(UserRole.ORGANIZATION))]
VolunteerUser = Annotated[User, Depends(require_roles(UserRole.VOLUNTEER))]
DonorOrAdmin = Annotated[User, Depends(require_roles(UserRole.DONOR, UserRole.ADMIN))]
OrganizationOrAdmin = Annotated[User, Depends(require_roles(UserRole.ORGANIZATION, UserRole.ADMIN))]
