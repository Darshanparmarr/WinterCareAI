from fastapi import APIRouter

from app.api.deps import AdminUser, DbSession
from app.models.enums import UserRole
from app.schemas.admin import InventoryOut, OrganizationOut
from app.schemas.user import UserOut, UserStatusUpdate
from app.services import accounts
from app.services.inventory import inventory_summary

router = APIRouter(tags=["admin"])


@router.get("/organizations", response_model=list[OrganizationOut])
def list_organizations(db: DbSession, _admin: AdminUser, verified: bool | None = None):
    """Unverified organizations are listed first."""
    return accounts.list_organizations(db, verified)


@router.post("/organizations/{organization_id}/verify", response_model=OrganizationOut)
def verify_organization(organization_id: int, db: DbSession, admin: AdminUser):
    return accounts.verify_organization(db, admin, organization_id)


@router.get("/users", response_model=list[UserOut])
def list_users(db: DbSession, _admin: AdminUser, role: UserRole | None = None):
    return accounts.list_users(db, role)


@router.patch("/users/{user_id}/status", response_model=UserOut)
def set_user_status(user_id: int, body: UserStatusUpdate, db: DbSession, admin: AdminUser):
    """Activate or deactivate an account. Deactivated users cannot log in."""
    return accounts.set_user_active(db, admin, user_id, body.is_active)


@router.get("/inventory", response_model=InventoryOut)
def get_inventory(db: DbSession, _admin: AdminUser):
    """Stock by category (received, allocated, delivered, available), open demand and recent movements."""
    return inventory_summary(db)
