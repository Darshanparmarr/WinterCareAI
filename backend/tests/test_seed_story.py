"""The cold-wave story layer of the demo data (app/seed_story.py)."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.core.enums import DistributionStatus
from app.database.base import utcnow
from app.models import DistributionRecord, Donation, ReliefRequest, User
from app.seed import seed
from app.services import matching
from app.services.ai_analysis import as_utc
from app.services.journey import donation_journey


@pytest.fixture
def admin(db):
    seed(db, story=True)
    return db.scalar(select(User).where(User.email == "admin@wintercare.demo"))


class Recommendations(dict):
    """Request title -> [(pickup city, quantity)]; look up by the start of the title."""

    def __getitem__(self, prefix: str):
        [title] = [t for t in self if t.startswith(prefix)]
        return super().__getitem__(title)


def recommendations(db, admin) -> Recommendations:
    """Run AI matching and return its pending recommendations per request."""
    matching.run_matching(db, admin)
    overview = matching.matching_overview(db, admin)
    return Recommendations(
        {r["title"]: [(rec["donation"]["pickup_city"], rec["quantity"]) for rec in r["recommendations"]] for r in overview["requests"]}
    )


def test_story_adds_people_donations_and_requests(db):
    assert seed(db, story=True) == {"users": 23, "donations": 15, "requests": 10}


def test_worked_example_is_unchanged_by_the_story(db, admin):
    recs = recommendations(db, admin)
    assert recs["Blankets for the Ridge ni"] == [("Shimla", 15), ("Shimla", 5)]
    assert recs["Thermal wear for familie"] == [("Leh", 25)]
    assert recs["Sweaters for the childre"] == [("Lucknow", 25)]
    assert recs["Sleeping bags for shephe"] == []  # nothing donated yet


def test_without_a_forecast_jaipur_waits_longer_and_is_served_first(db, admin, use_weather):
    use_weather("off")
    recs = recommendations(db, admin)
    assert recs["Jackets for families in t"] == [("Chandigarh", 30)]
    assert recs["Jackets for rough sleeper"] == [("Chandigarh", 15)]


def test_with_the_demo_cold_wave_delhi_is_served_first(db, admin, use_weather):
    use_weather("demo")
    recs = recommendations(db, admin)
    assert recs["Jackets for rough sleeper"] == [("Chandigarh", 40)]
    assert recs["Jackets for families in t"] == [("Chandigarh", 5)]


def test_history_is_in_the_past(db, admin):
    records = list(db.scalars(select(DistributionRecord).order_by(DistributionRecord.id)))
    assert [(r.status, r.quantity) for r in records] == [
        (DistributionStatus.DELIVERED, 40),
        (DistributionStatus.IN_TRANSIT, 20),
        (DistributionStatus.DELIVERED, 30),
        (DistributionStatus.DELIVERED, 20),
    ]
    now = utcnow()
    assert all(as_utc(r.delivered_at) < now - timedelta(days=4) for r in records if r.delivered_at)
    jaipur = db.scalar(select(ReliefRequest).where(ReliefRequest.title.startswith("Jackets for families")))
    assert now - as_utc(jaipur.created_at) > timedelta(days=4)
    assert next(f["points"] for f in jaipur.ai_priority_factors["factors"] if f["key"] == "waiting") == 7


def test_past_journeys_read_in_order_and_in_the_past(db, admin):
    """Each past delivery's steps (AI match, approval, volunteer, pickup, delivery) are spread
    out and in order, as a donor's Warmth Journey shows them."""
    imran = db.scalar(select(User).where(User.email == "imran@wintercare.demo"))
    routes = [
        route
        for donation in db.scalars(select(Donation).where(Donation.donor_id == imran.id).order_by(Donation.id))
        for route in donation_journey(db, imran, donation.id)["routes"]
    ]
    assert [(r["quantity"], r["status"], r["city"]) for r in routes] == [
        (40, DistributionStatus.DELIVERED, "Srinagar"),
        (20, DistributionStatus.IN_TRANSIT, "Srinagar"),
    ]
    now = utcnow()
    for route in routes:
        times = [as_utc(step["at"]) for step in route["steps"] if step["at"]]
        assert times == sorted(times) and times[-1] < now
        assert times[-1] - times[0] > timedelta(hours=24)  # a day's work, not one instant
    assert routes[1]["steps"][-1]["at"] is None  # still on the road
