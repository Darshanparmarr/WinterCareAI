"""Relief request use cases: submit, list, review (start review / approve / reject) and cancel."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.locations import get_city
from app.database.base import utcnow
from app.models import Organization, ReliefRequest, RequestItem, User
from app.core.enums import RequestStatus, UserRole
from app.schemas.relief_request import RequestCreate
from app.services import weather
from app.services.ai_analysis import eligible_stock, matchable_items, refresh_priority
from app.services.errors import ConflictError, NotFoundError, PermissionDeniedError
from app.services.workflow import change_status


def _query():
    # populate_existing: always return fresh values, even for objects already in the session.
    return (
        select(ReliefRequest)
        .options(selectinload(ReliefRequest.items), joinedload(ReliefRequest.organization))
        .execution_options(populate_existing=True)
    )


def _organization_of(user: User) -> Organization:
    if user.organization is None:
        raise PermissionDeniedError("This account is not linked to an organization.")
    return user.organization


def create_request(db: Session, user: User, data: RequestCreate) -> ReliefRequest:
    organization = _organization_of(user)
    if not organization.is_verified:
        raise PermissionDeniedError(
            "Your organization must be verified by an administrator before it can submit relief requests."
        )
    city = get_city(data.city or organization.city)
    outlook = weather.get_outlook()  # before any write: with WEATHER=live it may be a network call
    # Same city as the organization -> use its precise location; otherwise the city centre.
    same_city = city.name == organization.city
    request = ReliefRequest(
        organization_id=organization.id,
        title=data.title,
        description=data.description,
        city=city.name,
        latitude=organization.latitude if same_city else city.latitude,
        longitude=organization.longitude if same_city else city.longitude,
        urgency=data.urgency,
        people_affected=data.people_affected,
        items=[RequestItem(category=i.category, quantity_requested=i.quantity) for i in data.items],
    )
    db.add(request)
    refresh_priority(request, eligible_stock(matchable_items(db)), outlook.forecast_for(city.name))  # shown to the reviewer
    db.commit()
    return get_request(db, user, request.id)


def list_requests(db: Session, user: User, status: RequestStatus | None = None) -> list[ReliefRequest]:
    stmt = _query().order_by(ReliefRequest.created_at.desc(), ReliefRequest.id.desc())
    if user.role == UserRole.ORGANIZATION:
        stmt = stmt.where(ReliefRequest.organization_id == _organization_of(user).id)
    if status is not None:
        stmt = stmt.where(ReliefRequest.status == status)
    return list(db.scalars(stmt).unique())


def get_request(db: Session, user: User, request_id: int) -> ReliefRequest:
    request = db.scalars(_query().where(ReliefRequest.id == request_id)).unique().one_or_none()
    if request is None or (
        user.role == UserRole.ORGANIZATION and request.organization_id != _organization_of(user).id
    ):
        raise NotFoundError("Relief request not found.")
    return request


def _review(db: Session, admin: User, request_id: int, *, to: RequestStatus, allowed_from: set, action: str, **values):
    outlook = weather.get_outlook()  # before any write: with WEATHER=live it may be a network call
    request = get_request(db, admin, request_id)
    change_status(
        db, request, to=to, allowed_from=allowed_from, action=action, reviewed_by_id=admin.id, reviewed_at=utcnow(), **values
    )
    # Stock and the forecast may have changed since submission.
    refresh_priority(request, eligible_stock(matchable_items(db)), outlook.forecast_for(request.city))
    db.commit()
    return get_request(db, admin, request_id)


def start_review(db: Session, admin: User, request_id: int) -> ReliefRequest:
    return _review(
        db, admin, request_id, to=RequestStatus.UNDER_REVIEW, allowed_from={RequestStatus.SUBMITTED}, action="put under review"
    )


def approve_request(db: Session, admin: User, request_id: int) -> ReliefRequest:
    return _review(
        db, admin, request_id, to=RequestStatus.APPROVED, allowed_from={RequestStatus.UNDER_REVIEW}, action="approved"
    )


def reject_request(db: Session, admin: User, request_id: int, reason: str) -> ReliefRequest:
    return _review(
        db,
        admin,
        request_id,
        to=RequestStatus.REJECTED,
        allowed_from={RequestStatus.SUBMITTED, RequestStatus.UNDER_REVIEW},
        action="rejected",
        rejection_reason=reason,
    )


def cancel_request(db: Session, user: User, request_id: int) -> ReliefRequest:
    request = get_request(db, user, request_id)
    if any(item.quantity_allocated > 0 for item in request.items):
        raise ConflictError("Donations are already allocated to this request, so it cannot be cancelled.")
    change_status(
        db,
        request,
        to=RequestStatus.CANCELLED,
        allowed_from={RequestStatus.SUBMITTED, RequestStatus.UNDER_REVIEW, RequestStatus.APPROVED},
        action="cancelled",
    )
    db.commit()
    return get_request(db, user, request_id)
