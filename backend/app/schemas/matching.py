"""Response and request bodies for AI classification, matching, distribution and volunteer tasks."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.enums import (
    AssignmentStatus,
    DistributionStatus,
    ItemCategory,
    ItemCondition,
    RecommendationStatus,
    RequestStatus,
    Urgency,
)
from app.schemas.common import Text, UtcDatetime
from app.schemas.relief_request import RequestItemOut
from app.schemas.user import UserBrief

# --- AI classification ---------------------------------------------------------------


class ClassifyRequest(BaseModel):
    description: Text(3, 1000)


class ClassifiedItem(BaseModel):
    category: ItemCategory
    label: str
    quantity: int | None
    condition: ItemCondition | None
    condition_label: str | None
    evidence: str


class ClassificationCheck(BaseModel):
    category: ItemCategory
    level: str = Field(description="ok | info | warning")
    message: str


class EngineRunOut(BaseModel):
    runtime: str = Field(description="local (in the backend) | aws-lambda (the Lambda function, run by AWS SAM)")
    note: str | None = Field(default=None, description="Why the Lambda was not used, when it fell back.")


class EngineStatusOut(BaseModel):
    mode: str = Field(description="local | aws-lambda, from the AI_ENGINE setting")
    engine: str
    lambda_url: str | None
    lambda_reachable: bool | None
    detail: str | None


class ClassificationOut(BaseModel):
    engine: str
    status: str = Field(description="parsed | consistent | review | unclear")
    confidence: float = Field(description="Heuristic agreement score from 0 to 1 (not a probability).")
    summary: str
    items: list[ClassifiedItem]
    overall_condition: ItemCondition | None
    warnings: list[str]
    checks: list[ClassificationCheck]
    engine_run: EngineRunOut | None = None


# --- Bol ke bataiye: a request said or typed in Hindi, Hinglish or English -----------


class ParseRequestIn(BaseModel):
    text: Text(3, 1000) = Field(description="What the organization said (speech turned into text by the browser) or typed.")


class DraftItem(BaseModel):
    category: ItemCategory
    label: str
    quantity: int | None = Field(description="None when no count was said.")
    evidence: str = Field(description="The words this was read from, as written.")


class RequestDraftOut(BaseModel):
    engine: str
    language: str = Field(description="hi (Devanagari) | hinglish (Hindi in Roman script) | en")
    language_label: str
    items: list[DraftItem]
    people_affected: int | None = Field(description="A stated total, or children, elderly people, ... added up.")
    families: int | None = Field(description="Families or households mentioned; never turned into a head count.")
    people_evidence: list[str]
    urgency: Urgency | None
    urgency_evidence: str | None
    city: str | None
    city_evidence: str | None
    place: str | None = Field(description="night shelter | children's home | old-age home | slum settlement | ...")
    title: str = Field(description="A suggested title, in English.")
    summary_en: str = Field(description="What was understood, in English, for the reviewing administrator.")
    notes: list[str] = Field(description="What the organization should check or fill in.")
    status: str = Field(description="parsed | review | unclear")
    confidence: float = Field(description="Heuristic completeness score from 0 to 1 (not a probability).")
    engine_run: EngineRunOut | None = None


# --- Shared pieces -------------------------------------------------------------------


class Factor(BaseModel):
    key: str
    label: str
    points: float
    max_points: int
    detail: str


class OrganizationRef(BaseModel):
    id: int
    name: str
    city: str


class AssignmentBrief(BaseModel):
    id: int
    status: AssignmentStatus
    volunteer: UserBrief
    notes: str | None
    created_at: UtcDatetime
    accepted_at: UtcDatetime | None
    picked_up_at: UtcDatetime | None
    delivered_at: UtcDatetime | None


class DonationRef(BaseModel):
    id: int
    pickup_city: str
    donor: UserBrief | None = Field(description="Shown to admins and the assigned volunteer only.")


class RequestRef(BaseModel):
    id: int
    title: str
    city: str
    urgency: Urgency
    organization: OrganizationRef
    contact: UserBrief | None = Field(description="Shown to admins and the assigned volunteer only.")


class DeliveryDeadline(BaseModel):
    """Deliver before the cold (services/deadlines.py)."""

    state: Literal["late", "tight", "on_time", "clear", "no_forecast"] = Field(
        description="late: cannot arrive before the cold; tight: under 12 hours to spare; on_time; "
        "clear: no cold-wave night in the destination's forecast; no_forecast."
    )
    city: str
    level: str | None = Field(description="The destination's cold-wave outlook level.")
    label: str | None
    cold_from: date | None = Field(description="The first night that meets IMD's cold-wave criteria.")
    deliver_by: UtcDatetime | None = Field(description="Nightfall (18:00 IST) that day.")
    leave_by: UtcDatetime | None = Field(description="Latest departure from the pickup city (awaiting pickup only).")
    expected_at: UtcDatetime | None = Field(description="Estimated arrival (on the road only).")
    road_hours: float = Field(description="1.3 x the straight-line distance at 30 km/h.")
    headline: str
    summary: str
    source: Literal["live", "demo", "typical"] = Field(description="Where the forecast came from.")


class DistributionOut(BaseModel):
    id: int
    status: DistributionStatus
    category: ItemCategory
    label: str
    condition: ItemCondition
    quantity: int
    distance_km: float
    created_at: UtcDatetime
    delivered_at: UtcDatetime | None
    donation: DonationRef
    request: RequestRef
    assignment: AssignmentBrief | None = Field(description="The active assignment, otherwise the latest one.")
    deadline: DeliveryDeadline | None = Field(
        default=None, description="For allocations on their way, on the distribution and task lists."
    )


# --- Matching ------------------------------------------------------------------------


class RecommendedDonation(BaseModel):
    id: int
    item_id: int
    pickup_city: str
    condition: ItemCondition
    condition_label: str
    available: int
    donor_name: str | None


class RecommendationOut(BaseModel):
    id: int
    request_item_id: int
    category: ItemCategory
    label: str
    rank: int
    quantity: int
    score: float
    distance_km: float
    factors: list[Factor]
    explanation: str
    status: RecommendationStatus
    stale: bool = Field(description="Stock or need changed since the run; run matching again before approving.")
    donation: RecommendedDonation


class MatchingRequestOut(BaseModel):
    id: int
    title: str
    description: str
    city: str
    urgency: Urgency
    people_affected: int | None
    status: RequestStatus
    created_at: UtcDatetime
    organization: OrganizationRef
    items: list[RequestItemOut]
    priority: dict[str, Any] | None
    match_summary: dict[str, Any] | None
    matched_at: UtcDatetime | None
    recommendations: list[RecommendationOut]
    distributions: list[DistributionOut]


class StockLine(BaseModel):
    category: ItemCategory
    label: str
    available: int
    eligible: int = Field(description="Available stock that the condition rules allow to be matched.")


class MatchingStats(BaseModel):
    open_requests: int
    pending_recommendations: int
    units_recommended: int
    units_unmet: int
    units_available: int


class MatchingOverviewOut(BaseModel):
    last_run_at: UtcDatetime | None
    last_run_engine: EngineRunOut | None = None
    stats: MatchingStats
    stock: list[StockLine]
    requests: list[MatchingRequestOut]


class MatchingRunOut(BaseModel):
    requests_analysed: int
    recommendations: int
    units_recommended: int
    units_unmet: int
    engine_run: EngineRunOut


# --- Distribution and volunteer tasks -------------------------------------------------


class AssignVolunteerBody(BaseModel):
    volunteer_id: int


class VolunteerOption(BaseModel):
    id: int
    full_name: str
    email: str
    active_tasks: int
    completed_tasks: int


class DeclineBody(BaseModel):
    reason: Text(3, 300) | None = None


class TaskOut(BaseModel):
    id: int
    status: AssignmentStatus
    notes: str | None
    created_at: UtcDatetime
    accepted_at: UtcDatetime | None
    picked_up_at: UtcDatetime | None
    delivered_at: UtcDatetime | None
    assigned_by: UserBrief
    distribution: DistributionOut
