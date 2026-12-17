"""The cold-wave story layer of the demo data (python -m app.seed adds it; --minimal leaves it out).

It spreads WinterCare across 13 cities so the Warmth Map has something to show, without
touching the worked example in app/seed.py (Shimla's 20 blankets, Leh's thermal wear):
its open needs use other item categories, and its past deliveries used up their own stock.

- History: deliveries Jammu -> Srinagar (thermal wear; one batch still on the road),
  Dehradun -> Mussoorie (blankets) and Darjeeling -> Gangtok (jackets), 6 to 14 days ago.
- Scarcity: Delhi and Jaipur both need jackets and Chandigarh holds 45. Jaipur has waited
  longer; Delhi faces the demo cold wave. Without a forecast AI matching serves Jaipur
  first; with WEATHER=demo it serves Delhi first.
- Unmet need: Srinagar shepherd families need sleeping bags nobody has donated yet.
- A local match: a Lucknow donor's sweaters for a Lucknow children's home.

Created through the same services as the API. Only the timestamps of past events are moved
back afterwards (seed-only), so the history reads as history.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import MovementType, UserRole
from app.core.locations import get_city
from app.models import DistributionRecord, Donation, InventoryMovement, Organization, ReliefRequest, User, VolunteerAssignment
from app.schemas.donation import DonationCreate
from app.schemas.relief_request import RequestCreate
from app.services import donations, fulfilment, matching, relief_requests

# (email prefix, name, role, organization name or None, city)
PEOPLE = [
    ("harpreet", "Harpreet Kaur", UserRole.DONOR, None, "Chandigarh"),
    ("imran", "Imran Bhat", UserRole.DONOR, None, "Jammu"),
    ("ritu", "Ritu Agarwal", UserRole.DONOR, None, "Dehradun"),
    ("dawa", "Dawa Sherpa", UserRole.DONOR, None, "Darjeeling"),
    ("anil", "Anil Srivastava", UserRole.DONOR, None, "Lucknow"),
    ("arjun", "Arjun Rawat", UserRole.VOLUNTEER, None, "Dehradun"),
    ("fatima", "Fatima Wani", UserRole.VOLUNTEER, None, "Srinagar"),
    ("pema", "Pema Lepcha", UserRole.VOLUNTEER, None, "Gangtok"),
    ("raghav", "Raghav Malhotra", UserRole.ORGANIZATION, "Hearthlight Shelter Trust", "Delhi"),
    ("sunita", "Sunita Rathore", UserRole.ORGANIZATION, "Desert Rose Community Aid", "Jaipur"),
    ("bilal", "Bilal Mir", UserRole.ORGANIZATION, "Chinar Warmth Circle", "Srinagar"),
    ("farah", "Farah Siddiqui", UserRole.ORGANIZATION, "Riverside Children's Home", "Lucknow"),
    ("deepak", "Deepak Negi", UserRole.ORGANIZATION, "Hilltop Shelter Society", "Mussoorie"),
    ("karma", "Karma Bhutia", UserRole.ORGANIZATION, "Cloud Forest Relief", "Gangtok"),
]


@dataclass
class Story:
    db: Session
    admin: User
    people: dict[str, User]

    def __getitem__(self, key: str) -> User:
        return self.people[key]

    def donate(self, donor: str, description: str, city: str, items: list[tuple[str, str, int]]) -> Donation:
        data = DonationCreate(
            description=description,
            pickup_city=city,
            items=[{"category": c, "condition": q, "quantity": n} for c, q, n in items],
        )
        donation = donations.create_donation(self.db, self[donor], data)
        return donations.approve_donation(self.db, self.admin, donation.id)

    def request(self, owner: str, title: str, description: str, urgency: str, people: int, items, *, days_ago: int = 0):
        data = RequestCreate(
            title=title,
            description=description,
            urgency=urgency,
            people_affected=people,
            items=[{"category": c, "quantity": n} for c, n in items],
        )
        request = relief_requests.create_request(self.db, self[owner], data)
        if days_ago:  # before review, so its priority counts the time waiting
            move_back(self.db, days_ago, self.db.get(ReliefRequest, request.id), only=_SUBMITTED)
        relief_requests.start_review(self.db, self.admin, request.id)
        return relief_requests.approve_request(self.db, self.admin, request.id)

    def deliver(self, request: ReliefRequest, volunteer: str, *, in_transit: set[int] = frozenset()) -> list[int]:
        """Approve the request's recommendations and hand them to a volunteer, who delivers them
        (or, for allocations listed in `in_transit`, has picked them up and is on the way)."""
        allocations = matching.approve_request_recommendations(self.db, self.admin, request.id)
        for index, allocation in enumerate(allocations):
            assigned = fulfilment.assign_volunteer(self.db, self.admin, allocation["id"], self[volunteer].id)
            task_id = assigned["assignment"]["id"]
            fulfilment.accept_task(self.db, self[volunteer], task_id)
            fulfilment.pickup_task(self.db, self[volunteer], task_id)
            if index not in in_transit:
                fulfilment.deliver_task(self.db, self[volunteer], task_id)
        return [allocation["id"] for allocation in allocations]


def move_back(db: Session, days: float, *records, only: tuple[str, ...] | None = None) -> None:
    """Seed-only: shift the timestamps of these records `days` into the past (all of them, or
    just the columns in `only`)."""
    delta = timedelta(days=days)
    for record in records:
        for column in record.__table__.columns:
            value = getattr(record, column.key, None)
            if isinstance(value, datetime) and (only is None or column.key in only):
                setattr(record, column.key, value - delta)
    db.commit()


_SUBMITTED = ("created_at", "reviewed_at")  # when a request or donation came in and was reviewed


def _history_of(db: Session, distribution_ids: list[int]) -> list:
    """The allocation records, the AI recommendations behind them and everything they created:
    assignments and ledger entries."""
    records = list(db.scalars(select(DistributionRecord).where(DistributionRecord.id.in_(distribution_ids))))
    recommendations = [record.recommendation for record in records if record.recommendation]
    assignments = list(db.scalars(select(VolunteerAssignment).where(VolunteerAssignment.distribution_id.in_(distribution_ids))))
    movements = list(db.scalars(select(InventoryMovement).where(InventoryMovement.distribution_id.in_(distribution_ids))))
    return [*records, *recommendations, *assignments, *movements]


def pace(db: Session, distribution_ids: list[int]) -> None:
    """Seed-only: spread the steps of a past delivery over a day and a bit, counting back from
    its last step, so a donor's Warmth Journey reads like real work rather than one instant."""
    hour = timedelta(hours=1)
    for record in db.scalars(select(DistributionRecord).where(DistributionRecord.id.in_(distribution_ids))):
        if record.recommendation:
            record.recommendation.created_at -= 30 * hour  # the AI matching run
            record.recommendation.reviewed_at -= 27 * hour
        record.created_at -= 27 * hour  # an admin approves the match
        for assignment in record.assignments:
            assignment.created_at -= 26 * hour
            if assignment.accepted_at:
                assignment.accepted_at -= 22 * hour
            if assignment.picked_up_at and assignment.delivered_at:  # still on the road: picked up last
                assignment.picked_up_at -= 5 * hour
        for movement in db.scalars(
            select(InventoryMovement).where(
                InventoryMovement.distribution_id == record.id, InventoryMovement.movement_type == MovementType.ALLOCATED
            )
        ):
            movement.created_at -= 27 * hour
    db.commit()


def add_people(db: Session, password_hash: str) -> dict[str, User]:
    people = {}
    for key, name, role, organization, city_name in PEOPLE:
        user = User(email=f"{key}@wintercare.demo", full_name=name, role=role, password_hash=password_hash)
        if organization:
            city = get_city(city_name)
            user.organization = Organization(
                name=organization, city=city.name, latitude=city.latitude, longitude=city.longitude, is_verified=True
            )
        db.add(user)
        people[key] = user
    return people


def add_history(story: Story) -> None:
    """Past deliveries. Runs before the worked example exists, so its matching run sees only these."""
    db = story.db
    jammu_first = story.donate("imran", "40 thermal inner-wear sets, new, from our shop's winter stock.", "Jammu", [("thermal_wear", "new", 40)])
    jammu_second = story.donate("imran", "20 more thermal sets, new, packed and labelled.", "Jammu", [("thermal_wear", "new", 20)])
    dehradun = story.donate("ritu", "30 cotton-filled blankets, washed and folded.", "Dehradun", [("blanket", "good", 30)])
    darjeeling = story.donate("dawa", "20 padded jackets, adult sizes, worn once or twice.", "Darjeeling", [("jacket", "like_new", 20)])

    srinagar = story.request(
        "bilal",
        "Thermal wear for houseboat families",
        "Sixty people living on houseboats have no thermal layers, and the lake edges are freezing at night.",
        "critical",
        60,
        [("thermal_wear", 60)],
    )
    mussoorie = story.request(
        "deepak",
        "Blankets for the hilltop night shelter",
        "Thirty people sleep at our shelter each night and we have only a few old blankets.",
        "high",
        30,
        [("blanket", 30)],
    )
    gangtok = story.request(
        "karma",
        "Jackets for porters' families",
        "Porters' families in the upper wards walk to work before dawn without warm jackets.",
        "high",
        20,
        [("jacket", 20)],
    )

    matching.run_matching(db, story.admin)
    srinagar_ids = story.deliver(srinagar, "fatima", in_transit={1})  # 40 delivered, 20 on the road
    mussoorie_ids = story.deliver(mussoorie, "arjun")
    gangtok_ids = story.deliver(gangtok, "pema")

    # Seed-only: move the past into the past. Deliveries 11, 8 and 5 days ago (one batch picked
    # up yesterday), each spread over the day and a bit before; requests and donations came in a
    # few days before.
    for days, distribution_ids in ((11, srinagar_ids[:1]), (1, srinagar_ids[1:]), (8, mussoorie_ids), (5, gangtok_ids)):
        move_back(db, days, *_history_of(db, distribution_ids))
        pace(db, distribution_ids)
    for model, record, days in (
        (ReliefRequest, srinagar, 14),
        (ReliefRequest, mussoorie, 10),
        (ReliefRequest, gangtok, 7),
        (Donation, jammu_first, 15),
        (Donation, jammu_second, 15),
        (Donation, dehradun, 11),
        (Donation, darjeeling, 8),
    ):
        move_back(db, days, db.get(model, record.id), only=_SUBMITTED)


def add_open_needs(story: Story) -> None:
    """Open requests and stock for the demo's AI matching run (after the worked example)."""
    story.donate("harpreet", "45 new winter jackets in adult sizes, still in their packaging.", "Chandigarh", [("jacket", "new", 45)])
    story.donate("anil", "25 woollen sweaters for children aged 6 to 12, gently used.", "Lucknow", [("sweater", "good", 25)])

    story.request(
        "raghav",
        "Jackets for rough sleepers at the night shelter",
        "Sixty people sleep in and around our night shelter. Most have no jacket, and nights are getting colder fast.",
        "high",
        60,
        [("jacket", 40)],
    )
    story.request(
        "sunita",
        "Jackets for families in the railway colony",
        "Seventy people in the railway colony have been without warm clothing since their homes were cleared.",
        "high",
        70,
        [("jacket", 30)],
        days_ago=5,
    )
    story.request(
        "bilal",
        "Sleeping bags for shepherd families",
        "Shepherd families camping on the city's edge with their flocks need sleeping bags for the coldest nights.",
        "high",
        45,
        [("sleeping_bag", 30)],
        days_ago=2,
    )
    story.request(
        "farah",
        "Sweaters for the children's home",
        "Thirty-five children at our home need sweaters for school mornings.",
        "medium",
        35,
        [("sweater", 25)],
        days_ago=1,
    )
