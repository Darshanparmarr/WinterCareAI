"""Import every model so SQLAlchemy registers all tables on Base.metadata."""

from app.models.donation import Donation, DonationItem
from app.models.matching import AIRecommendation, DistributionRecord, InventoryMovement, VolunteerAssignment
from app.models.organization import Organization
from app.models.relief_request import ReliefRequest, RequestItem
from app.models.user import User
from app.models.watch import ColdWaveWatch

__all__ = [
    "AIRecommendation",
    "ColdWaveWatch",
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
