"""Import every model so SQLAlchemy registers all tables on Base.metadata."""

from app.models.donation import Donation, DonationItem
from app.models.matching import AIRecommendation, DistributionRecord, InventoryMovement, VolunteerAssignment
from app.models.organization import Organization
from app.models.relief_request import ReliefRequest, RequestItem
from app.models.user import User

__all__ = [
    "AIRecommendation",
    "DistributionRecord",
    "Donation",
    "DonationItem",
    "InventoryMovement",
    "Organization",
    "ReliefRequest",
    "RequestItem",
    "User",
    "VolunteerAssignment",
]
