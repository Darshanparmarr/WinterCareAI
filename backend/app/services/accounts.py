"""Admin account management: organization verification and user activation."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.base import utcnow
from app.models import Organization, User
from app.models.enums import UserRole
from app.services.errors import ConflictError, NotFoundError


def list_organizations(db: Session, verified: bool | None = None) -> list[Organization]:
    stmt = select(Organization).options(joinedload(Organization.owner)).order_by(
        Organization.is_verified, Organization.created_at.desc()
    )
    if verified is not None:
        stmt = stmt.where(Organization.is_verified == verified)
    return list(db.scalars(stmt))


def verify_organization(db: Session, admin: User, organization_id: int) -> Organization:
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise NotFoundError("Organization not found.")
    if organization.is_verified:
        raise ConflictError("This organization is already verified.")
    organization.is_verified = True
    organization.verified_at = utcnow()
    organization.verified_by_id = admin.id
    db.commit()
    db.refresh(organization)
    return organization


def list_users(db: Session, role: UserRole | None = None) -> list[User]:
    stmt = select(User).options(joinedload(User.organization)).order_by(User.created_at.desc())
    if role is not None:
        stmt = stmt.where(User.role == role)
    return list(db.scalars(stmt))


def set_user_active(db: Session, admin: User, user_id: int, is_active: bool) -> User:
    if user_id == admin.id:
        raise ConflictError("You cannot change the status of your own account.")
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    user.is_active = is_active
    db.commit()
    db.refresh(user)
    return user
