"""Warmth Map data: by city, where warmth is needed, where it is held and where it has moved.

- GET /api/public/warmth-map (anyone; the landing page and every signed-in dashboard):
  city totals and city-to-city flows of approved allocations. No names, organizations or
  contact details.
- GET /api/warmth-map (admins): adds the flows AI matching proposes and a what-if cold snap.
  The what-if makes every city's nights `colder_by` °C colder (with no forecast in use, the
  typical January low stands in for each night), re-reads them with IMD's criteria and
  re-scores every open request. Nothing is saved.
"""

from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.ai.coldwave import COLD_WAVE, LEVELS, SEVERE, WATCH, Forecast, Night, assess
from app.ai.priority import analyse_priority
from app.core.enums import CATEGORY_LABELS, DistributionStatus, RecommendationStatus
from app.core.locations import all_cities
from app.database.base import utcnow
from app.models import AIRecommendation, DistributionRecord, DonationItem, ReliefRequest, RequestItem
from app.services import weather
from app.services.ai_analysis import as_utc, eligible_stock, matchable_items, priority_input
from app.services.inventory import OPEN_REQUEST_STATUSES

DELIVERED, ON_THE_WAY, PROPOSED = "delivered", "on_the_way", "proposed"
FLOW_ORDER = (DELIVERED, ON_THE_WAY, PROPOSED)
MAX_COLDER_BY = 10


def what_if_forecasts(outlook: weather.Outlook, colder_by: float) -> dict[str, Forecast]:
    """Every city's nights `colder_by` °C colder. Without a forecast, each of the next nights
    starts from the city's typical January low."""
    start = weather.today_ist()
    shifted = {}
    for city in all_cities():
        current = outlook.forecasts.get(city.name)
        nights = (
            current.nights
            if current
            else tuple(Night(start + timedelta(days=i), float(city.winter_low_c)) for i in range(weather.FORECAST_NIGHTS))
        )
        shifted[city.name] = Forecast("what_if", tuple(Night(n.date, round(n.low_c - colder_by, 1)) for n in nights))
    return shifted


def _open_requests(db: Session) -> list[ReliefRequest]:
    """Open requests that still need something."""
    requests = db.scalars(
        select(ReliefRequest)
        .where(ReliefRequest.status.in_(OPEN_REQUEST_STATUSES))
        .options(selectinload(ReliefRequest.items), joinedload(ReliefRequest.organization))
        .order_by(ReliefRequest.id)
    ).unique()
    return [r for r in requests if any(item.quantity_remaining > 0 for item in r.items)]


def _flows(db: Session, *, admin: bool) -> list[dict]:
    """Units moved (or on their way, or proposed) from each pickup city to each request city."""
    totals: dict[tuple[str, str, str], dict] = defaultdict(lambda: {"units": 0, "categories": set()})

    records = db.scalars(
        select(DistributionRecord)
        .where(DistributionRecord.status != DistributionStatus.CANCELLED)
        .options(
            joinedload(DistributionRecord.donation_item).joinedload(DonationItem.donation),
            joinedload(DistributionRecord.request_item).joinedload(RequestItem.request),
        )
    ).unique()
    for record in records:
        status = DELIVERED if record.status == DistributionStatus.DELIVERED else ON_THE_WAY
        flow = totals[(record.donation_item.donation.pickup_city, record.request_item.request.city, status)]
        flow["units"] += record.quantity
        flow["categories"].add(record.donation_item.category)

    if admin:
        pending = db.scalars(
            select(AIRecommendation)
            .where(AIRecommendation.status == RecommendationStatus.PENDING)
            .options(
                joinedload(AIRecommendation.donation_item).joinedload(DonationItem.donation),
                joinedload(AIRecommendation.request_item).joinedload(RequestItem.request),
            )
        ).unique()
        for rec in pending:
            flow = totals[(rec.donation_item.donation.pickup_city, rec.request_item.request.city, PROPOSED)]
            flow["units"] += rec.recommended_quantity
            flow["categories"].add(rec.donation_item.category)

    rows = [
        {
            "from_city": source,
            "to_city": target,
            "status": status,
            "units": flow["units"],
            "categories": sorted(CATEGORY_LABELS[c] for c in flow["categories"]),
        }
        for (source, target, status), flow in totals.items()
    ]
    return sorted(rows, key=lambda f: (FLOW_ORDER.index(f["status"]), -f["units"], f["from_city"], f["to_city"]))


def _what_if_priorities(requests: list[ReliefRequest], stock, outlook: weather.Outlook, shifted: dict[str, Forecast]) -> list[dict]:
    """Each open request's AI priority now and under the cold snap, with its place in the
    order AI matching serves requests (highest score first, then longest waiting)."""
    rows = []
    for request in requests:
        now = analyse_priority(priority_input(request, stock, outlook.forecast_for(request.city)))
        colder = analyse_priority(priority_input(request, stock, shifted.get(request.city)))
        rows.append(
            {
                "request_id": request.id,
                "title": request.title,
                "city": request.city,
                "organization": request.organization.name,
                "score_now": now["score"],
                "level_now": now["level"],
                "score_what_if": colder["score"],
                "level_what_if": colder["level"],
                "_submitted": as_utc(request.created_at),
            }
        )
    for key, rank in (("score_now", "rank_now"), ("score_what_if", "rank_what_if")):
        for position, row in enumerate(sorted(rows, key=lambda r: (-r[key], r["_submitted"], r["request_id"])), start=1):
            row[rank] = position
    rows.sort(key=lambda r: r["rank_what_if"])
    return [{k: v for k, v in row.items() if not k.startswith("_")} for row in rows]


def warmth_map(db: Session, *, admin: bool = False, colder_by: float = 0) -> dict:
    outlook = weather.get_outlook()
    shifted = what_if_forecasts(outlook, colder_by) if admin and colder_by > 0 else None

    cities = {}
    for city in all_cities():
        actual = assess(city, outlook.forecasts.get(city.name))
        shown = assess(city, shifted[city.name]) if shifted else actual
        cities[city.name] = {
            "city": city.name,
            "state": city.state,
            "latitude": city.latitude,
            "longitude": city.longitude,
            "hilly": city.hilly,
            "level": shown["level"],
            "label": shown["label"],
            "forecast_level": actual["level"],
            "coldest_low_c": shown["coldest"]["low_c"] if shown["coldest"] else None,
            "summary": shown["summary"],
            "open_requests": 0,
            "people_waiting": 0,
            "units_needed": 0,
            "units_in_stock": 0,
            "units_delivered": 0,
            "units_on_the_way": 0,
        }

    requests = _open_requests(db)
    for request in requests:
        row = cities[request.city]
        row["open_requests"] += 1
        row["people_waiting"] += request.people_affected or 0
        row["units_needed"] += sum(item.quantity_remaining for item in request.items)

    items = matchable_items(db)
    for item in items:
        cities[item.donation.pickup_city]["units_in_stock"] += item.quantity_available

    flows = _flows(db, admin=admin)
    for flow in flows:
        if flow["status"] == DELIVERED:
            cities[flow["to_city"]]["units_delivered"] += flow["units"]
        elif flow["status"] == ON_THE_WAY:
            cities[flow["to_city"]]["units_on_the_way"] += flow["units"]

    rows = sorted(cities.values(), key=lambda c: (-LEVELS.index(c["level"]), -c["units_needed"], c["city"]))
    return {
        "generated_at": utcnow(),
        "weather": {
            "mode": outlook.mode,
            "source": outlook.source,
            "source_label": weather.SOURCE_LABELS[outlook.source],
            "note": outlook.note,
            "attribution": weather.ATTRIBUTION if outlook.source == "live" else None,
            "nights": weather.FORECAST_NIGHTS,
        },
        "colder_by": colder_by if shifted else 0,
        "cities": rows,
        "flows": flows,
        "totals": {
            "units_delivered": sum(c["units_delivered"] for c in rows),
            "units_on_the_way": sum(c["units_on_the_way"] for c in rows),
            "open_requests": len(requests),
            "people_waiting": sum(c["people_waiting"] for c in rows),
            "units_needed": sum(c["units_needed"] for c in rows),
            "units_in_stock": sum(c["units_in_stock"] for c in rows),
            "cities_in_cold_wave": sum(1 for c in rows if c["level"] in (COLD_WAVE, SEVERE)),
            "cities_on_watch": sum(1 for c in rows if c["level"] == WATCH),
            # Cities where something is needed, held, given or received.
            "cities_active": len(
                {c["city"] for c in rows if c["open_requests"] or c["units_in_stock"]}
                | {f["from_city"] for f in flows if f["status"] != PROPOSED}
                | {f["to_city"] for f in flows if f["status"] != PROPOSED}
            ),
        },
        "what_if": _what_if_priorities(requests, eligible_stock(items), outlook, shifted) if shifted else None,
    }
