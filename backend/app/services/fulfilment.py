"""Distribution use cases: assign volunteers, pickup and delivery, cancel allocations.

Quantities change only through conditional UPDATEs, so concurrent actions can never push
stock or fulfilment past its limits; the database CHECK constraints are a second guard.
Donation and request statuses are derived from what has actually happened: a request
becomes FULFILLED only when every requested item has been delivered.
"""

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.ai.geo import distance_km
from app.database.base import utcnow
from app.models import (
    DistributionRecord,
    Donation,
    DonationItem,
    Organization,
    ReliefRequest,
    RequestItem,
    User,
    VolunteerAssignment,
)
from app.core.enums import (
    ACTIVE_ASSIGNMENT_STATUSES,
    CATEGORY_LABELS,
    AssignmentStatus,
    DistributionStatus,
    DonationStatus,
    MovementType,
    RequestStatus,
    UserRole,
)
from app.services import deadlines
from app.services.errors import ConflictError, NotFoundError
from app.services.inventory import record_movement
from app.services.workflow import change_status

# --- Derived statuses -------------------------------------------------------------------


def sync_donation_status(db: Session, donation: Donation) -> None:
    """APPROVED -> ASSIGNED (some stock allocated) -> COLLECTED (all of it picked up) -> DELIVERED."""
    if donation.status not in (DonationStatus.APPROVED, DonationStatus.ASSIGNED, DonationStatus.COLLECTED):
        return
    total = sum(item.quantity for item in donation.items)
    allocated = sum(item.quantity_allocated for item in donation.items)
    delivered = sum(item.quantity_delivered for item in donation.items)
    picked_up = db.scalar(
        select(func.coalesce(func.sum(DistributionRecord.quantity), 0))
        .join(DonationItem, DistributionRecord.donation_item_id == DonationItem.id)
        .where(
            DonationItem.donation_id == donation.id,
            DistributionRecord.status.in_((DistributionStatus.IN_TRANSIT, DistributionStatus.DELIVERED)),
        )
    )
    if delivered >= total:
        donation.status = DonationStatus.DELIVERED
    elif picked_up >= total:
        donation.status = DonationStatus.COLLECTED
    elif allocated > 0:
        donation.status = DonationStatus.ASSIGNED
    else:
        donation.status = DonationStatus.APPROVED


def sync_request_status(request: ReliefRequest) -> None:
    """APPROVED -> PARTIALLY_FULFILLED (something delivered) -> FULFILLED (everything delivered)."""
    if request.status not in (RequestStatus.APPROVED, RequestStatus.PARTIALLY_FULFILLED):
        return
    requested = sum(item.quantity_requested for item in request.items)
    fulfilled = sum(item.quantity_fulfilled for item in request.items)
    if fulfilled >= requested:
        request.status = RequestStatus.FULFILLED
    elif fulfilled > 0:
        request.status = RequestStatus.PARTIALLY_FULFILLED
    else:
        request.status = RequestStatus.APPROVED


# --- Loading and serialising ------------------------------------------------------------


def distribution_options():
    return (
        joinedload(DistributionRecord.donation_item)
        .joinedload(DonationItem.donation)
        .options(joinedload(Donation.donor), selectinload(Donation.items)),
        joinedload(DistributionRecord.request_item)
        .joinedload(RequestItem.request)
        .options(
            joinedload(ReliefRequest.organization).joinedload(Organization.owner),
            selectinload(ReliefRequest.items),
        ),
        selectinload(DistributionRecord.assignments).joinedload(VolunteerAssignment.volunteer),
    )


def _user_brief(user: User) -> dict:
    return {"id": user.id, "full_name": user.full_name, "email": user.email}


def assignment_dict(assignment: VolunteerAssignment | None) -> dict | None:
    if assignment is None:
        return None
    return {
        "id": assignment.id,
        "status": assignment.status,
        "volunteer": _user_brief(assignment.volunteer),
        "notes": assignment.notes,
        "created_at": assignment.created_at,
        "accepted_at": assignment.accepted_at,
        "picked_up_at": assignment.picked_up_at,
        "delivered_at": assignment.delivered_at,
    }


def current_assignment(record: DistributionRecord) -> VolunteerAssignment | None:
    active = [a for a in record.assignments if a.status in ACTIVE_ASSIGNMENT_STATUSES]
    if active:
        return active[-1]
    return record.assignments[-1] if record.assignments else None


def _deadline(record: DistributionRecord, distance: float, context: deadlines.Context) -> dict | None:
    """Deliver before the cold: only for allocations that have not been delivered or cancelled."""
    if record.status not in (DistributionStatus.ALLOCATED, DistributionStatus.IN_TRANSIT):
        return None
    on_road_since = None
    if record.status == DistributionStatus.IN_TRANSIT:
        assignment = current_assignment(record)
        on_road_since = assignment.picked_up_at if assignment and assignment.picked_up_at else record.updated_at
    deadline = deadlines.deadline_for(
        city=record.request_item.request.city,
        pickup_city=record.donation_item.donation.pickup_city,
        distance_km=distance,
        on_road_since=on_road_since,
        arrivals=context.arrivals,
        now=context.now,
    )
    return {**deadline, "source": context.source}


def distribution_dict(
    record: DistributionRecord, *, contacts: bool, context: deadlines.Context | None = None
) -> dict:
    """`contacts` adds donor and organization contact details (admins and the assigned
    volunteer); `context` adds the deliver-before-the-cold deadline."""
    item, request_item = record.donation_item, record.request_item
    donation, request = item.donation, request_item.request
    organization = request.organization
    distance = distance_km(donation.pickup_latitude, donation.pickup_longitude, request.latitude, request.longitude)
    return {
        "id": record.id,
        "status": record.status,
        "category": item.category,
        "label": CATEGORY_LABELS[item.category],
        "condition": item.condition,
        "quantity": record.quantity,
        "distance_km": round(distance, 1),
        "created_at": record.created_at,
        "delivered_at": record.delivered_at,
        "donation": {
            "id": donation.id,
            "pickup_city": donation.pickup_city,
            "donor": _user_brief(donation.donor) if contacts else None,
        },
        "request": {
            "id": request.id,
            "title": request.title,
            "city": request.city,
            "urgency": request.urgency,
            "organization": {"id": organization.id, "name": organization.name, "city": organization.city},
            "contact": _user_brief(organization.owner) if contacts else None,
        },
        "assignment": assignment_dict(current_assignment(record)),
        "deadline": _deadline(record, distance, context) if context else None,
    }


def _get_distribution(db: Session, distribution_id: int) -> DistributionRecord:
    record = db.scalars(
        select(DistributionRecord)
        .where(DistributionRecord.id == distribution_id)
        .options(*distribution_options())
        .execution_options(populate_existing=True)
    ).unique().one_or_none()
    if record is None:
        raise NotFoundError("Allocation not found.")
    return record


# --- Admin: distributions ---------------------------------------------------------------


def list_distributions(db: Session, status: DistributionStatus | None = None) -> list[dict]:
    """Allocations on their way first, soonest cold first (see services/deadlines.py); then
    delivered and cancelled ones, newest first."""
    stmt = (
        select(DistributionRecord)
        .options(*distribution_options())
        .order_by(DistributionRecord.created_at.desc(), DistributionRecord.id.desc())
        .execution_options(populate_existing=True)
    )
    if status is not None:
        stmt = stmt.where(DistributionRecord.status == status)
    context = deadlines.context()
    rows = [distribution_dict(record, contacts=True, context=context) for record in db.scalars(stmt).unique()]
    return sorted(rows, key=lambda row: deadlines.sort_key(row["deadline"]))


def list_volunteers(db: Session) -> list[dict]:
    """Active volunteers with their workload, for the assignment picker."""
    counts = {
        (volunteer_id, status): count
        for volunteer_id, status, count in db.execute(
            select(VolunteerAssignment.volunteer_id, VolunteerAssignment.status, func.count())
            .group_by(VolunteerAssignment.volunteer_id, VolunteerAssignment.status)
        )
    }
    volunteers = db.scalars(
        select(User).where(User.role == UserRole.VOLUNTEER, User.is_active.is_(True)).order_by(User.full_name)
    )
    return [
        {
            "id": v.id,
            "full_name": v.full_name,
            "email": v.email,
            "active_tasks": sum(counts.get((v.id, s), 0) for s in ACTIVE_ASSIGNMENT_STATUSES),
            "completed_tasks": counts.get((v.id, AssignmentStatus.DELIVERED), 0),
        }
        for v in volunteers
    ]


def assign_volunteer(db: Session, admin: User, distribution_id: int, volunteer_id: int) -> dict:
    record = _get_distribution(db, distribution_id)
    if record.status != DistributionStatus.ALLOCATED:
        raise ConflictError("Only allocations that are waiting for pickup can be assigned to a volunteer.")
    volunteer = db.get(User, volunteer_id)
    if volunteer is None or volunteer.role != UserRole.VOLUNTEER:
        raise NotFoundError("Volunteer not found.")
    if not volunteer.is_active:
        raise ConflictError("This volunteer's account is deactivated.")
    if any(a.status in ACTIVE_ASSIGNMENT_STATUSES for a in record.assignments):
        raise ConflictError("A volunteer is already assigned to this allocation.")

    db.add(VolunteerAssignment(distribution_id=record.id, volunteer_id=volunteer.id, assigned_by_id=admin.id))
    try:
        db.commit()
    except IntegrityError:  # the partial unique index: someone else assigned it a moment ago
        db.rollback()
        raise ConflictError("A volunteer was just assigned to this allocation by someone else. Refresh and try again.") from None
    return distribution_dict(_get_distribution(db, distribution_id), contacts=True, context=deadlines.context())


def _shift(db: Session, model, row_id: int, column: str, delta: int, guard) -> None:
    """Atomically add `delta` to `column`, only if `guard` (a SQL condition) holds."""
    attribute = getattr(model, column)
    result = db.execute(
        update(model)
        .where(model.id == row_id, guard)
        .values({column: attribute + delta})
        .execution_options(synchronize_session="fetch")
    )
    if result.rowcount != 1:
        db.rollback()
        raise ConflictError("Quantities changed while this was being saved. Refresh and try again.")


def cancel_distribution(db: Session, admin: User, distribution_id: int) -> dict:
    """Cancel an allocation before pickup: its stock returns to inventory."""
    record = _get_distribution(db, distribution_id)
    change_status(
        db, record, to=DistributionStatus.CANCELLED, allowed_from={DistributionStatus.ALLOCATED},
        action="cancelled", entity="allocation",
    )
    q = record.quantity
    _shift(db, DonationItem, record.donation_item_id, "quantity_allocated", -q,
           DonationItem.quantity_allocated - q >= DonationItem.quantity_delivered)
    _shift(db, RequestItem, record.request_item_id, "quantity_allocated", -q,
           RequestItem.quantity_allocated - q >= RequestItem.quantity_fulfilled)
    for assignment in record.assignments:
        if assignment.status in ACTIVE_ASSIGNMENT_STATUSES:
            assignment.status = AssignmentStatus.CANCELLED
    record_movement(db, record.donation_item, MovementType.RELEASED, q, actor=admin,
                    note=f"Allocation #{record.id} cancelled", distribution_id=record.id)
    sync_donation_status(db, record.donation_item.donation)
    db.commit()
    return distribution_dict(_get_distribution(db, distribution_id), contacts=True)


# --- Volunteer: tasks -------------------------------------------------------------------


def _task_query():
    return (
        select(VolunteerAssignment)
        .options(
            joinedload(VolunteerAssignment.distribution).options(*distribution_options()),
            joinedload(VolunteerAssignment.assigned_by),
            joinedload(VolunteerAssignment.volunteer),
        )
        .execution_options(populate_existing=True)
    )


def task_dict(task: VolunteerAssignment, context: deadlines.Context | None = None) -> dict:
    return {
        "id": task.id,
        "status": task.status,
        "notes": task.notes,
        "created_at": task.created_at,
        "accepted_at": task.accepted_at,
        "picked_up_at": task.picked_up_at,
        "delivered_at": task.delivered_at,
        "assigned_by": _user_brief(task.assigned_by),
        "distribution": distribution_dict(task.distribution, contacts=True, context=context),
    }


def _get_task(db: Session, volunteer: User, task_id: int) -> VolunteerAssignment:
    task = db.scalars(_task_query().where(VolunteerAssignment.id == task_id)).unique().one_or_none()
    # Another volunteer's task is reported as not found (no information leak).
    if task is None or task.volunteer_id != volunteer.id:
        raise NotFoundError("Task not found.")
    return task


def list_tasks(db: Session, volunteer: User) -> list[dict]:
    """Active tasks first, soonest cold first; then the volunteer's history, newest first."""
    tasks = db.scalars(
        _task_query()
        .where(VolunteerAssignment.volunteer_id == volunteer.id)
        .order_by(VolunteerAssignment.created_at.desc(), VolunteerAssignment.id.desc())
    ).unique()
    context = deadlines.context()
    rows = [task_dict(task, context) for task in tasks]

    def key(row: dict) -> tuple:
        active = row["status"] in ACTIVE_ASSIGNMENT_STATUSES
        return (0, *deadlines.sort_key(row["distribution"]["deadline"])) if active else (1,)

    return sorted(rows, key=key)


def _task_result(db: Session, volunteer: User, task_id: int) -> dict:
    return task_dict(_get_task(db, volunteer, task_id), deadlines.context())


def accept_task(db: Session, volunteer: User, task_id: int) -> dict:
    task = _get_task(db, volunteer, task_id)
    change_status(db, task, to=AssignmentStatus.ACCEPTED, allowed_from={AssignmentStatus.ASSIGNED},
                  action="accepted", entity="task", accepted_at=utcnow())
    db.commit()
    return _task_result(db, volunteer, task_id)


def decline_task(db: Session, volunteer: User, task_id: int, reason: str | None) -> dict:
    """The volunteer hands the task back before pickup; an admin can assign someone else."""
    task = _get_task(db, volunteer, task_id)
    change_status(db, task, to=AssignmentStatus.DECLINED,
                  allowed_from={AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED},
                  action="declined", entity="task", notes=reason)
    db.commit()
    return _task_result(db, volunteer, task_id)


def pickup_task(db: Session, volunteer: User, task_id: int) -> dict:
    task = _get_task(db, volunteer, task_id)
    record = task.distribution
    change_status(db, task, to=AssignmentStatus.PICKED_UP, allowed_from={AssignmentStatus.ACCEPTED},
                  action="marked as picked up", entity="task", picked_up_at=utcnow())
    change_status(db, record, to=DistributionStatus.IN_TRANSIT, allowed_from={DistributionStatus.ALLOCATED},
                  action="picked up", entity="allocation")
    sync_donation_status(db, record.donation_item.donation)
    db.commit()
    return _task_result(db, volunteer, task_id)


def deliver_task(db: Session, volunteer: User, task_id: int) -> dict:
    task = _get_task(db, volunteer, task_id)
    record = task.distribution
    now = utcnow()
    change_status(db, task, to=AssignmentStatus.DELIVERED, allowed_from={AssignmentStatus.PICKED_UP},
                  action="marked as delivered", entity="task", delivered_at=now)
    change_status(db, record, to=DistributionStatus.DELIVERED, allowed_from={DistributionStatus.IN_TRANSIT},
                  action="delivered", entity="allocation", delivered_at=now)
    q = record.quantity
    _shift(db, DonationItem, record.donation_item_id, "quantity_delivered", q,
           DonationItem.quantity_delivered + q <= DonationItem.quantity_allocated)
    _shift(db, RequestItem, record.request_item_id, "quantity_fulfilled", q,
           RequestItem.quantity_fulfilled + q <= RequestItem.quantity_allocated)
    request = record.request_item.request
    record_movement(db, record.donation_item, MovementType.DISTRIBUTED, q, actor=volunteer,
                    note=f"Delivered to {request.organization.name}", distribution_id=record.id)
    sync_donation_status(db, record.donation_item.donation)
    sync_request_status(request)
    db.commit()
    return _task_result(db, volunteer, task_id)
