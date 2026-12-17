from fastapi import APIRouter

from app.api.deps import AdminUser, DbSession, OrganizationOrAdmin
from app.schemas.common import Message
from app.schemas.matching import DistributionOut, MatchingOverviewOut, MatchingRunOut
from app.services import matching as service

router = APIRouter(prefix="/matching", tags=["ai matching"])


@router.get("", response_model=MatchingOverviewOut)
def overview(db: DbSession, user: OrganizationOrAdmin):
    """Admins: open requests ranked by AI priority, with pending recommendations and allocations.
    Organizations: their own requests, recommendations read-only, no donor details."""
    return service.matching_overview(db, user)


@router.post("/run", response_model=MatchingRunOut)
def run(db: DbSession, admin: AdminUser):
    """Re-analyse request priorities and generate fresh recommendations. Earlier pending
    recommendations are superseded; nothing is allocated until an admin approves."""
    return service.run_matching(db, admin)


@router.post("/recommendations/{recommendation_id}/approve", response_model=DistributionOut)
def approve(recommendation_id: int, db: DbSession, admin: AdminUser):
    """Reserve the recommended stock for the request and create an allocation."""
    return service.approve_recommendation(db, admin, recommendation_id)


@router.post("/recommendations/{recommendation_id}/reject", response_model=Message)
def reject(recommendation_id: int, db: DbSession, admin: AdminUser):
    """Reject a recommendation; the same pairing will not be recommended again."""
    service.reject_recommendation(db, admin, recommendation_id)
    return {"detail": "Recommendation rejected."}


@router.post("/requests/{request_id}/approve", response_model=list[DistributionOut])
def approve_all(request_id: int, db: DbSession, admin: AdminUser):
    """Approve every pending recommendation for a request in one step (all or nothing)."""
    return service.approve_request_recommendations(db, admin, request_id)
