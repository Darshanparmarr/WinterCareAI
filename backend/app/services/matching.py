"""AI matching use cases: run the matcher, show its recommendations, and turn approved
recommendations into allocations (distribution records).

Safety rules:
- A run supersedes every pending recommendation, so the pending set always comes from one
  run, which never promises the same stock twice.
- Approval reserves stock with conditional UPDATEs ("only if enough is still available"),
  so even two admins approving competing recommendations at the same moment cannot
  over-allocate. The database CHECK constraints are a second guard.
- A pairing an admin rejected is never recommended again.
"""

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.ai.matching import Lot, Need
from app.ai.policy import condition_problem
from app.database.base import utcnow
from app.models import AIRecommendation, DistributionRecord, Donation, DonationItem, ReliefRequest, RequestItem, User
from app.core.enums import (
    CATEGORY_LABELS,
    CONDITION_LABELS,
    DistributionStatus,
    MovementType,
    RecommendationStatus,
    RequestStatus,
    UserRole,
)
from app.services import ai_engine, weather
from app.services.ai_analysis import (
    MATCHABLE_DONATION_STATUSES,
    as_utc,
    eligible_stock,
    matchable_items,
    refresh_priority,
)
from app.services.errors import ConflictError, NotFoundError, PermissionDeniedError
from app.services.fulfilment import distribution_dict, distribution_options, sync_donation_status
from app.services.inventory import OPEN_REQUEST_STATUSES, record_movement
from app.services.workflow import change_status

# Organizations also see requests that have been fulfilled, as a record of what they received.
_ORGANIZATION_VISIBLE = (*OPEN_REQUEST_STATUSES, RequestStatus.FULFILLED)


def _requests(db: Session, statuses, organization_id: int | None = None) -> list[ReliefRequest]:
    stmt = (
        select(ReliefRequest)
        .where(ReliefRequest.status.in_(statuses))
        .options(selectinload(ReliefRequest.items), joinedload(ReliefRequest.organization))
        .order_by(ReliefRequest.id)
        .execution_options(populate_existing=True)
    )
    if organization_id is not None:
        stmt = stmt.where(ReliefRequest.organization_id == organization_id)
    return list(db.scalars(stmt).unique())


# --- Run ------------------------------------------------------------------------------


def match_context(request: ReliefRequest) -> dict:
    """What the AI saw about the request when it matched: its priority summary and its city's
    cold-wave outlook. Kept with each recommendation, so a donor's Warmth Journey can say why
    their items went there after the forecast has moved on. No dates: a summary like
    "cold wave expected Thu to Sat" would read wrongly later."""
    analysis = request.ai_priority_factors or {}
    outlook = analysis.get("cold_outlook")
    return {
        "priority_level": request.ai_priority_level,
        "priority_summary": analysis.get("summary"),
        "cold_outlook": None
        if not outlook
        else {
            "source": outlook["source"],
            "level": outlook["level"],
            "label": outlook["label"],
            "coldest_low_c": (outlook.get("coldest") or {}).get("low_c"),
        },
    }


def open_requests(db: Session) -> list[ReliefRequest]:
    """Every request that can still receive items, with its items and organization loaded."""
    return _requests(db, OPEN_REQUEST_STATUSES)


def rejected_pairs(db: Session) -> frozenset[tuple[int, int]]:
    """(request item, donation item) pairings an admin rejected: never recommended again."""
    return frozenset(
        (request_item_id, donation_item_id)
        for request_item_id, donation_item_id in db.execute(
            select(AIRecommendation.request_item_id, AIRecommendation.donation_item_id).where(
                AIRecommendation.status == RecommendationStatus.REJECTED
            )
        )
    )


def needs_of(requests: list[ReliefRequest], priorities: dict[int, tuple[float, str]] | None = None) -> list[Need]:
    """The matcher's needs: every requested item still waiting for stock. Priorities are the
    stored AI analysis unless `priorities` gives them (request id -> score, level)."""
    needs = []
    for request in requests:
        score, level = (priorities or {}).get(request.id, (request.ai_priority_score, request.ai_priority_level))
        needs.extend(
            Need(
                request_item_id=item.id,
                request_id=request.id,
                category=item.category,
                remaining=item.quantity_remaining,
                priority_score=score,
                priority_level=level,
                latitude=request.latitude,
                longitude=request.longitude,
                organization=request.organization.name,
                submitted_at=as_utc(request.created_at),
            )
            for item in request.items
            if item.quantity_remaining > 0
        )
    return needs


def lots_of(items: list[DonationItem]) -> list[Lot]:
    """The matcher's stock: the unallocated part of each approved donation item."""
    return [
        Lot(
            donation_item_id=item.id,
            donation_id=item.donation_id,
            category=item.category,
            condition=item.condition,
            available=item.quantity_available,
            latitude=item.donation.pickup_latitude,
            longitude=item.donation.pickup_longitude,
            city=item.donation.pickup_city,
        )
        for item in items
    ]


def run_matching(db: Session, admin: User) -> dict:
    """Re-analyse priorities and generate fresh recommendations for every open request.

    All reads, the forecast and the engine call happen before the first write, so no database
    write lock is held during a network call (the forecast with WEATHER=live, the engine with
    AI_ENGINE=lambda).
    """
    outlook = weather.get_outlook()
    blocked = rejected_pairs(db)
    items = matchable_items(db)
    stock = eligible_stock(items)
    requests = open_requests(db)
    for request in requests:
        refresh_priority(request, stock, outlook.forecast_for(request.city))

    needs = needs_of(requests)
    lots = lots_of(items)
    results, engine = ai_engine.recommend_matches(needs, lots, blocked)
    contexts = {request.id: match_context(request) for request in requests}

    db.execute(
        update(AIRecommendation)
        .where(AIRecommendation.status == RecommendationStatus.PENDING)
        .values(status=RecommendationStatus.SUPERSEDED)
    )
    summaries: dict[int, list[dict]] = {}
    for result in results:
        for proposal in result.proposals:
            db.add(
                AIRecommendation(
                    request_item_id=proposal.request_item_id,
                    donation_item_id=proposal.donation_item_id,
                    rank=proposal.rank,
                    recommended_quantity=proposal.quantity,
                    score=proposal.score,
                    factors={
                        "factors": proposal.factors,
                        "distance_km": proposal.distance_km,
                        "context": contexts[result.need.request_id],
                    },
                    explanation=proposal.explanation,
                )
            )
        summaries.setdefault(result.need.request_id, []).append(
            {
                "request_item_id": result.need.request_item_id,
                "category": result.need.category.value,
                "label": CATEGORY_LABELS[result.need.category],
                "remaining": result.need.remaining,
                "recommended": sum(p.quantity for p in result.proposals),
                "unmet": result.unmet,
                "excluded": result.excluded,
            }
        )

    now = utcnow()
    for request in requests:
        lines = summaries.get(request.id, [])
        request.ai_match_summary = {
            "items": lines,
            "recommended": sum(line["recommended"] for line in lines),
            "unmet": sum(line["unmet"] for line in lines),
            "engine_run": engine.as_dict(),
        }
        request.ai_matched_at = now
    db.commit()

    return {
        "requests_analysed": len(requests),
        "recommendations": sum(len(r.proposals) for r in results),
        "units_recommended": sum(p.quantity for r in results for p in r.proposals),
        "units_unmet": sum(r.unmet for r in results),
        "engine_run": engine.as_dict(),
    }


# --- Overview -------------------------------------------------------------------------


def _recommendation_dict(rec: AIRecommendation, *, show_donor: bool) -> dict:
    item, request_item = rec.donation_item, rec.request_item
    stale = rec.status == RecommendationStatus.PENDING and (
        item.quantity_available < rec.recommended_quantity
        or request_item.quantity_remaining < rec.recommended_quantity
        or item.donation.status not in MATCHABLE_DONATION_STATUSES
    )
    return {
        "id": rec.id,
        "request_item_id": rec.request_item_id,
        "category": item.category,
        "label": CATEGORY_LABELS[item.category],
        "rank": rec.rank,
        "quantity": rec.recommended_quantity,
        "score": rec.score,
        "distance_km": rec.factors.get("distance_km", 0),
        "factors": rec.factors.get("factors", []),
        "explanation": rec.explanation,
        "status": rec.status,
        "stale": stale,
        "donation": {
            "id": item.donation_id,
            "item_id": item.id,
            "pickup_city": item.donation.pickup_city,
            "condition": item.condition,
            "condition_label": CONDITION_LABELS[item.condition],
            "available": item.quantity_available,
            "donor_name": item.donation.donor.full_name if show_donor else None,
        },
    }


def matching_overview(db: Session, user: User) -> dict:
    """Admins: every open request, most urgent first. Organizations: their own requests,
    with recommendations shown read-only and without donor details."""
    is_admin = user.role == UserRole.ADMIN
    if is_admin:
        requests = _requests(db, OPEN_REQUEST_STATUSES)
    elif user.role == UserRole.ORGANIZATION and user.organization is not None:
        requests = _requests(db, _ORGANIZATION_VISIBLE, user.organization.id)
    else:
        raise PermissionDeniedError("You do not have permission to view matches.")

    item_ids = [item.id for request in requests for item in request.items]
    pending = db.scalars(
        select(AIRecommendation)
        .where(AIRecommendation.request_item_id.in_(item_ids), AIRecommendation.status == RecommendationStatus.PENDING)
        .options(
            joinedload(AIRecommendation.donation_item).joinedload(DonationItem.donation).joinedload(Donation.donor),
            joinedload(AIRecommendation.request_item),
        )
        .order_by(AIRecommendation.request_item_id, AIRecommendation.rank)
    ).unique().all()
    records = db.scalars(
        select(DistributionRecord)
        .where(DistributionRecord.request_item_id.in_(item_ids), DistributionRecord.status != DistributionStatus.CANCELLED)
        .options(*distribution_options())
        .order_by(DistributionRecord.id)
    ).unique().all()

    item_request = {item.id: request.id for request in requests for item in request.items}
    recs_by_request: dict[int, list[dict]] = {}
    for rec in pending:
        recs_by_request.setdefault(item_request[rec.request_item_id], []).append(
            _recommendation_dict(rec, show_donor=is_admin)
        )
    dist_by_request: dict[int, list[dict]] = {}
    for record in records:
        dist_by_request.setdefault(item_request[record.request_item_id], []).append(
            distribution_dict(record, contacts=is_admin)
        )

    def sort_key(request: ReliefRequest):
        return (-(request.ai_priority_score or 0), request.id) if is_admin else (-request.id,)

    request_rows = [
        {
            "id": request.id,
            "title": request.title,
            "description": request.description,
            "city": request.city,
            "urgency": request.urgency,
            "people_affected": request.people_affected,
            "status": request.status,
            "created_at": request.created_at,
            "organization": {
                "id": request.organization.id,
                "name": request.organization.name,
                "city": request.organization.city,
            },
            "items": request.items,
            "priority": request.ai_priority_factors,
            "match_summary": request.ai_match_summary,
            "matched_at": request.ai_matched_at,
            "recommendations": recs_by_request.get(request.id, []),
            "distributions": dist_by_request.get(request.id, []),
        }
        for request in sorted(requests, key=sort_key)
    ]

    items = matchable_items(db)
    eligible = eligible_stock(items)
    available: dict = {}
    for item in items:
        available[item.category] = available.get(item.category, 0) + item.quantity_available
    stock = [
        {"category": category, "label": label, "available": available.get(category, 0), "eligible": eligible.get(category, 0)}
        for category, label in CATEGORY_LABELS.items()
        if available.get(category)
    ]

    open_rows = [r for r in request_rows if r["status"] in OPEN_REQUEST_STATUSES]
    latest = max((r for r in request_rows if r["matched_at"]), key=lambda r: as_utc(r["matched_at"]), default=None)
    return {
        "last_run_at": latest["matched_at"] if latest else None,
        "last_run_engine": (latest["match_summary"] or {}).get("engine_run") if latest else None,
        "stats": {
            "open_requests": len(open_rows),
            "pending_recommendations": len(pending),
            "units_recommended": sum(rec.recommended_quantity for rec in pending),
            "units_unmet": sum((r["match_summary"] or {}).get("unmet", 0) for r in open_rows),
            "units_available": sum(available.values()),
        },
        "stock": stock,
        "requests": request_rows,
    }


# --- Review ---------------------------------------------------------------------------


def _get_recommendation(db: Session, recommendation_id: int) -> AIRecommendation:
    rec = db.scalars(
        select(AIRecommendation)
        .where(AIRecommendation.id == recommendation_id)
        .options(
            joinedload(AIRecommendation.donation_item).joinedload(DonationItem.donation).selectinload(Donation.items),
            joinedload(AIRecommendation.request_item).joinedload(RequestItem.request),
        )
        .execution_options(populate_existing=True)
    ).unique().one_or_none()
    if rec is None:
        raise NotFoundError("Recommendation not found.")
    return rec


def _approve(db: Session, admin: User, rec: AIRecommendation) -> DistributionRecord:
    """Reserve the recommended stock and create the allocation. Does not commit."""
    item, request_item = rec.donation_item, rec.request_item
    donation, request = item.donation, request_item.request
    label = CATEGORY_LABELS[item.category].lower()
    if request.status not in OPEN_REQUEST_STATUSES:
        raise ConflictError(f"Request #{request.id} is no longer open for allocation.")
    if donation.status not in MATCHABLE_DONATION_STATUSES:
        raise ConflictError(f"Donation #{donation.id} is no longer available.")
    if problem := condition_problem(item.category, item.condition):  # defence in depth
        raise ConflictError(problem)

    change_status(
        db, rec, to=RecommendationStatus.APPROVED, allowed_from={RecommendationStatus.PENDING},
        action="approved", entity="recommendation", reviewed_by_id=admin.id, reviewed_at=utcnow(),
    )
    q = rec.recommended_quantity
    reserved = db.execute(
        update(DonationItem)
        .where(DonationItem.id == item.id, DonationItem.quantity - DonationItem.quantity_allocated >= q)
        .values(quantity_allocated=DonationItem.quantity_allocated + q)
        .execution_options(synchronize_session="fetch")
    )
    if reserved.rowcount != 1:
        db.rollback()
        raise ConflictError(
            f"Donation #{donation.id} no longer has {q} {label} available. Run AI matching again to refresh the recommendations."
        )
    claimed = db.execute(
        update(RequestItem)
        .where(RequestItem.id == request_item.id, RequestItem.quantity_requested - RequestItem.quantity_allocated >= q)
        .values(quantity_allocated=RequestItem.quantity_allocated + q)
        .execution_options(synchronize_session="fetch")
    )
    if claimed.rowcount != 1:
        db.rollback()
        raise ConflictError(
            f"Request #{request.id} no longer needs {q} {label}. Run AI matching again to refresh the recommendations."
        )

    record = DistributionRecord(
        recommendation_id=rec.id, donation_item_id=item.id, request_item_id=request_item.id,
        quantity=q, approved_by_id=admin.id,
    )
    db.add(record)
    db.flush()
    record_movement(db, item, MovementType.ALLOCATED, q, actor=admin,
                    note=f"Reserved for request #{request.id}", distribution_id=record.id)
    sync_donation_status(db, donation)
    return record


def _distribution_result(db: Session, record_ids: list[int]) -> list[dict]:
    records = db.scalars(
        select(DistributionRecord)
        .where(DistributionRecord.id.in_(record_ids))
        .options(*distribution_options())
        .order_by(DistributionRecord.id)
        .execution_options(populate_existing=True)
    ).unique()
    return [distribution_dict(record, contacts=True) for record in records]


def approve_recommendation(db: Session, admin: User, recommendation_id: int) -> dict:
    record = _approve(db, admin, _get_recommendation(db, recommendation_id))
    db.commit()
    return _distribution_result(db, [record.id])[0]


def approve_request_recommendations(db: Session, admin: User, request_id: int) -> list[dict]:
    """Approve every pending recommendation for one request, all or nothing."""
    rec_ids = db.scalars(
        select(AIRecommendation.id)
        .join(RequestItem, AIRecommendation.request_item_id == RequestItem.id)
        .where(RequestItem.request_id == request_id, AIRecommendation.status == RecommendationStatus.PENDING)
        .order_by(AIRecommendation.request_item_id, AIRecommendation.rank)
    ).all()
    if not rec_ids:
        raise ConflictError("There are no pending recommendations for this request. Run AI matching first.")
    try:
        record_ids = [_approve(db, admin, _get_recommendation(db, rec_id)).id for rec_id in rec_ids]
    except ConflictError:
        db.rollback()  # nothing from this batch is kept
        raise
    db.commit()
    return _distribution_result(db, record_ids)


def reject_recommendation(db: Session, admin: User, recommendation_id: int) -> None:
    """Reject a recommendation. The same pairing is not recommended again."""
    rec = _get_recommendation(db, recommendation_id)
    change_status(
        db, rec, to=RecommendationStatus.REJECTED, allowed_from={RecommendationStatus.PENDING},
        action="rejected", entity="recommendation", reviewed_by_id=admin.id, reviewed_at=utcnow(),
    )
    db.commit()
