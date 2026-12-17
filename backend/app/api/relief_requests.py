from fastapi import APIRouter, status

from app.api.deps import AdminUser, DbSession, OrganizationOrAdmin, OrganizationUser
from app.models.enums import RequestStatus
from app.schemas.common import ReasonBody
from app.schemas.relief_request import ReliefRequestOut, RequestCreate
from app.services import relief_requests as service

router = APIRouter(prefix="/requests", tags=["relief requests"])


@router.post("", response_model=ReliefRequestOut, status_code=status.HTTP_201_CREATED)
def create_request(body: RequestCreate, db: DbSession, user: OrganizationUser):
    """A verified organization submits a relief request (status SUBMITTED)."""
    return service.create_request(db, user, body)


@router.get("", response_model=list[ReliefRequestOut])
def list_requests(db: DbSession, user: OrganizationOrAdmin, status: RequestStatus | None = None):
    """Organizations see their own requests; admins see all (optionally filtered by status)."""
    return service.list_requests(db, user, status)


@router.get("/{request_id}", response_model=ReliefRequestOut)
def get_request(request_id: int, db: DbSession, user: OrganizationOrAdmin):
    return service.get_request(db, user, request_id)


@router.post("/{request_id}/review", response_model=ReliefRequestOut)
def start_review(request_id: int, db: DbSession, admin: AdminUser):
    """SUBMITTED -> UNDER_REVIEW."""
    return service.start_review(db, admin, request_id)


@router.post("/{request_id}/approve", response_model=ReliefRequestOut)
def approve_request(request_id: int, db: DbSession, admin: AdminUser):
    """UNDER_REVIEW -> APPROVED. The request becomes eligible for AI matching."""
    return service.approve_request(db, admin, request_id)


@router.post("/{request_id}/reject", response_model=ReliefRequestOut)
def reject_request(request_id: int, body: ReasonBody, db: DbSession, admin: AdminUser):
    return service.reject_request(db, admin, request_id, body.reason)


@router.post("/{request_id}/cancel", response_model=ReliefRequestOut)
def cancel_request(request_id: int, db: DbSession, user: OrganizationUser):
    return service.cancel_request(db, user, request_id)
