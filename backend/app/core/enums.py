"""Domain enumerations shared by models, schemas and the AI engine.
Values are part of the API contract - the frontend uses the same strings."""

from enum import StrEnum


class UserRole(StrEnum):
    DONOR = "donor"
    VOLUNTEER = "volunteer"
    ORGANIZATION = "organization"
    ADMIN = "admin"


class ItemCategory(StrEnum):
    BLANKET = "blanket"
    JACKET = "jacket"
    SWEATER = "sweater"
    THERMAL_WEAR = "thermal_wear"
    GLOVES = "gloves"
    SOCKS = "socks"
    WOOLLEN_CAP = "woollen_cap"
    SCARF = "scarf"
    SLEEPING_BAG = "sleeping_bag"
    HEATER = "heater"


CATEGORY_LABELS: dict[ItemCategory, str] = {
    ItemCategory.BLANKET: "Blankets",
    ItemCategory.JACKET: "Jackets",
    ItemCategory.SWEATER: "Sweaters",
    ItemCategory.THERMAL_WEAR: "Thermal wear",
    ItemCategory.GLOVES: "Gloves",
    ItemCategory.SOCKS: "Socks",
    ItemCategory.WOOLLEN_CAP: "Woollen caps",
    ItemCategory.SCARF: "Scarves & shawls",
    ItemCategory.SLEEPING_BAG: "Sleeping bags",
    ItemCategory.HEATER: "Room heaters",
}


class ItemCondition(StrEnum):
    NEW = "new"
    LIKE_NEW = "like_new"
    GOOD = "good"
    FAIR = "fair"


CONDITION_LABELS: dict[ItemCondition, str] = {
    ItemCondition.NEW: "New",
    ItemCondition.LIKE_NEW: "Like new",
    ItemCondition.GOOD: "Good",
    ItemCondition.FAIR: "Fair",
}


class Urgency(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


URGENCY_LABELS: dict[Urgency, str] = {
    Urgency.LOW: "Low",
    Urgency.MEDIUM: "Medium",
    Urgency.HIGH: "High",
    Urgency.CRITICAL: "Critical",
}


class DonationStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    ASSIGNED = "ASSIGNED"
    COLLECTED = "COLLECTED"
    DELIVERED = "DELIVERED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class RequestStatus(StrEnum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    PARTIALLY_FULFILLED = "PARTIALLY_FULFILLED"
    FULFILLED = "FULFILLED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class RecommendationStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"


class DistributionStatus(StrEnum):
    ALLOCATED = "ALLOCATED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class AssignmentStatus(StrEnum):
    ASSIGNED = "ASSIGNED"
    ACCEPTED = "ACCEPTED"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    DECLINED = "DECLINED"  # the volunteer turned the task down; an admin can reassign it
    CANCELLED = "CANCELLED"  # the allocation itself was cancelled by an admin


# A distribution has at most one assignment in one of these states at a time.
ACTIVE_ASSIGNMENT_STATUSES = (AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED, AssignmentStatus.PICKED_UP)


class MovementType(StrEnum):
    RECEIVED = "RECEIVED"  # donation approved: stock enters inventory
    ALLOCATED = "ALLOCATED"  # reserved for a request
    RELEASED = "RELEASED"  # reservation cancelled, stock available again
    DISTRIBUTED = "DISTRIBUTED"  # delivered to the organization
    WITHDRAWN = "WITHDRAWN"  # donor cancelled an approved donation


class WatchTrigger(StrEnum):
    """What started a run of the cold-wave watch."""

    SCHEDULE = "schedule"  # the nightly AWS Lambda function (EventBridge schedule)
    ADMIN = "admin"  # an administrator pressed "Run the watch now"
    SEED = "seed"  # the demo seed
