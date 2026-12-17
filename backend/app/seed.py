"""Seed the database with realistic, reproducible demo data.

Usage (from backend/):
    .\\.venv\\Scripts\\python.exe -m app.seed                     # only if the database is empty
    .\\.venv\\Scripts\\python.exe -m app.seed --reset             # wipe and re-create everything
    .\\.venv\\Scripts\\python.exe -m app.seed --reset --minimal   # the worked example only

The worked example (this file) is what the tests use. The full demo adds the cold-wave
story across 13 cities (app/seed_story.py) for the Warmth Map. All demo accounts use the
password DEMO_PASSWORD. Data is created through the same service functions the API uses,
so it obeys every business rule.
"""

import argparse
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models as _models  # noqa: F401 - registers tables
from app.core.locations import get_city
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models import Organization, User
from app.core.enums import UserRole, WatchTrigger
from app.schemas.donation import DonationCreate
from app.schemas.relief_request import RequestCreate
from app.seed_story import Story, add_history, add_open_needs, add_people
from app.services import donations, relief_requests, watch

DEMO_PASSWORD = "WinterCare@2026"

# Snowline Relief Collective's shelter in Shimla, and two donor pickup points around it:
# A is ~4 km north, B is ~9 km east. AI matching recommends A (15) + B (5) for 20 blankets.
SHIMLA_SHELTER = (31.1048, 77.1734)
PICKUP_A = (31.1408, 77.1734)
PICKUP_B = (31.1048, 77.2677)
PICKUP_C = (31.0880, 77.1520)


def _user(db: Session, email: str, name: str, role: UserRole, password_hash: str) -> User:
    user = User(email=email, full_name=name, role=role, password_hash=password_hash)
    db.add(user)
    return user


def _organization(owner: User, name: str, city_name: str, verified: bool, coords=None) -> None:
    city = get_city(city_name)
    latitude, longitude = coords or (city.latitude, city.longitude)
    owner.organization = Organization(
        name=name, city=city.name, latitude=latitude, longitude=longitude, is_verified=verified
    )


def seed(db: Session, *, story: bool = False) -> dict[str, int]:
    """The worked example; with `story`, also the cold-wave story layer (app/seed_story.py)."""
    password_hash = hash_password(DEMO_PASSWORD)  # hash once, reuse for every demo account

    admin = _user(db, "admin@wintercare.demo", "Asha Iyer", UserRole.ADMIN, password_hash)
    priya = _user(db, "donor@wintercare.demo", "Priya Mehta", UserRole.DONOR, password_hash)
    neha = _user(db, "neha@wintercare.demo", "Neha Sharma", UserRole.DONOR, password_hash)
    vikram = _user(db, "vikram@wintercare.demo", "Vikram Singh", UserRole.DONOR, password_hash)
    _user(db, "volunteer@wintercare.demo", "Rohan Verma", UserRole.VOLUNTEER, password_hash)
    _user(db, "sana@wintercare.demo", "Sana Qureshi", UserRole.VOLUNTEER, password_hash)
    kavya = _user(db, "ngo@wintercare.demo", "Kavya Nair", UserRole.ORGANIZATION, password_hash)
    tenzin = _user(db, "tenzin@wintercare.demo", "Tenzin Dorje", UserRole.ORGANIZATION, password_hash)
    meera = _user(db, "meera@wintercare.demo", "Meera Joshi", UserRole.ORGANIZATION, password_hash)
    _organization(kavya, "Snowline Relief Collective", "Shimla", verified=True, coords=SHIMLA_SHELTER)
    _organization(tenzin, "Frostpeak Community Kitchen", "Leh", verified=True)
    _organization(meera, "Pinewood Night Shelter", "Manali", verified=False)  # awaits admin verification
    if story:
        cold_wave_story = Story(db, admin, add_people(db, password_hash))
    db.commit()
    if story:
        add_history(cold_wave_story)  # before the worked example, so its matching run sees only the history

    def donate(donor, description, city, items, coords=None):
        data = DonationCreate(
            description=description,
            pickup_city=city,
            items=[{"category": c, "condition": q, "quantity": n} for c, q, n in items],
        )
        return donations.create_donation(db, donor, data, coordinates=coords)

    # --- Donations: the worked example (A, B, C) plus pending/rejected/other stock ---
    a = donate(priya, "15 warm blankets, freshly washed and in good condition.", "Shimla", [("blanket", "good", 15)], PICKUP_A)
    b = donate(neha, "10 double blankets, used only a few times.", "Shimla", [("blanket", "like_new", 10)], PICKUP_B)
    c = donate(vikram, "5 hand-knitted woollen sweaters for adults.", "Shimla", [("sweater", "good", 5)], PICKUP_C)
    f = donate(vikram, "25 thermal inner-wear sets, new with tags.", "Leh", [("thermal_wear", "new", 25)])
    # Used thermals: in stock, but the hygiene rule keeps them out of matching (shown with the reason).
    h = donate(neha, "5 thermal tops, used but washed.", "Leh", [("thermal_wear", "good", 5)])
    for donation in (a, b, c, f, h):
        donations.approve_donation(db, admin, donation.id)

    g = donate(priya, "8 old blankets, some with tears.", "Delhi", [("blanket", "fair", 8)])
    donations.reject_donation(db, admin, g.id, "Several blankets are torn. Please donate only items in usable condition.")

    donate(
        priya,
        "6 winter jackets in kids' sizes and 12 pairs of woollen gloves, all brand new.",
        "Chandigarh",
        [("jacket", "new", 6), ("gloves", "new", 12)],
    )
    donate(neha, "2 oil-filled room heaters in working condition.", "Shimla", [("heater", "good", 2)])
    # The description mentions socks that are missing from the item list: the AI check flags it.
    donate(
        vikram,
        "4 sleeping bags rated to -10 °C and 10 pairs of socks, unused.",
        "Manali",
        [("sleeping_bag", "new", 4)],
    )

    # --- Relief requests ---
    def request(owner, title, description, urgency, people, items):
        data = RequestCreate(
            title=title,
            description=description,
            urgency=urgency,
            people_affected=people,
            items=[{"category": cat, "quantity": n} for cat, n in items],
        )
        return relief_requests.create_request(db, owner, data)

    r1 = request(
        kavya,
        "Blankets for the Ridge night shelter",
        "Our night shelter near the Ridge is hosting 40 people as night temperatures drop below zero. "
        "We need a blanket for every bed.",
        "high",
        40,
        [("blanket", 20)],
    )
    relief_requests.start_review(db, admin, r1.id)
    relief_requests.approve_request(db, admin, r1.id)

    r2 = request(
        tenzin,
        "Thermal wear for families in Choglamsar",
        "Sixty people in temporary housing have no thermal layers. Night temperatures are below -15 °C.",
        "critical",
        60,
        [("thermal_wear", 30), ("gloves", 25)],
    )
    relief_requests.start_review(db, admin, r2.id)
    relief_requests.approve_request(db, admin, r2.id)

    request(
        kavya,
        "Caps and socks for school children",
        "Children walking to the government school each morning need woollen caps and warm socks.",
        "medium",
        80,
        [("woollen_cap", 40), ("socks", 60)],
    )
    if story:
        add_open_needs(cold_wave_story)
        watch.run_watch(db, WatchTrigger.SEED)  # tonight's appeals, as the nightly watch would raise them

    return {
        "users": db.scalar(select(func.count(User.id))),
        "donations": len(donations.list_donations(db, admin)),
        "requests": len(relief_requests.list_requests(db, admin)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed WinterCare AI demo data.")
    parser.add_argument("--reset", action="store_true", help="drop all tables and re-create them first")
    parser.add_argument("--minimal", action="store_true", help="only the worked example, without the cold-wave story")
    args = parser.parse_args()

    if args.reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    with SessionLocal() as db:
        if db.scalar(select(func.count(User.id))) and not args.reset:
            print("The database already contains data. Run with --reset to wipe and re-seed it.")
            return 1
        counts = seed(db, story=not args.minimal)

    print(f"Seeded {counts['users']} users, {counts['donations']} donations, {counts['requests']} relief requests.")
    print(f"All demo accounts use the password: {DEMO_PASSWORD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
