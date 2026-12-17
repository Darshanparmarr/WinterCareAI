from fastapi import APIRouter, status

from app.api.deps import AdminUser, DbSession, DonorOrAdmin, DonorUser
from app.core.enums import DonationStatus
from app.schemas.common import ReasonBody
from app.schemas.donation import DonationCreate, DonationJourneyOut, DonationOut
from app.services import donations as service
from app.services import journey

router = APIRouter(prefix="/donations", tags=["donations"])


@router.post("", response_model=DonationOut, status_code=status.HTTP_201_CREATED)
def create_donation(body: DonationCreate, db: DbSession, donor: DonorUser):
    """Donor submits a donation. It starts as PENDING until an admin reviews it."""
    return service.create_donation(db, donor, body)


@router.get("", response_model=list[DonationOut])
def list_donations(db: DbSession, user: DonorOrAdmin, status: DonationStatus | None = None):
    """Donors see their own donations; admins see all (optionally filtered by status)."""
    return service.list_donations(db, user, status)


@router.get("/{donation_id}", response_model=DonationOut)
def get_donation(donation_id: int, db: DbSession, user: DonorOrAdmin):
    return service.get_donation(db, user, donation_id)


@router.get("/{donation_id}/journey", response_model=DonationJourneyOut)
def donation_journey(donation_id: int, db: DbSession, user: DonorOrAdmin):
    """Donor Warmth Journey: where each part of the donation went, why WinterCare AI matched it
    there (priority and the city's cold-wave outlook at the time) and each step so far.
    No volunteer names or contact details."""
    return journey.donation_journey(db, user, donation_id)


@router.post("/{donation_id}/approve", response_model=DonationOut)
def approve_donation(donation_id: int, db: DbSession, admin: AdminUser):
    """PENDING -> APPROVED. Its items enter inventory and become available for matching."""
    return service.approve_donation(db, admin, donation_id)


@router.post("/{donation_id}/reject", response_model=DonationOut)
def reject_donation(donation_id: int, body: ReasonBody, db: DbSession, admin: AdminUser):
    """PENDING -> REJECTED, with a reason shown to the donor."""
    return service.reject_donation(db, admin, donation_id, body.reason)


@router.post("/{donation_id}/cancel", response_model=DonationOut)
def cancel_donation(donation_id: int, db: DbSession, donor: DonorUser):
    """Donor withdraws a PENDING or APPROVED donation that has not been allocated."""
    return service.cancel_donation(db, donor, donation_id)
