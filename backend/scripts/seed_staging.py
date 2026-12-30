#!/usr/bin/env python3
"""
Idempotent staging seed script.

Run from the backend directory:
    python -m scripts.seed_staging

Requires DATABASE_URL pointing at the staging (Neon) database.
"""

import os
import sys
import uuid
import random
import secrets
from datetime import datetime, date, timedelta

# Make sure app modules are importable when run as a module
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from passlib.context import CryptContext
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.clock import now_utc
from app.utils.scales import varroa_level_from_count
from app.models import (
    Base, User, Apiary, Hive, Inspection, QrBatch, QrToken,
    HornetCatch, HornetNest, HornetSighting, HornetTrap, HornetTrapCatch, HiveMove, PlannedTreatment,
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not set.", file=sys.stderr)
    sys.exit(1)

engine = create_engine(DATABASE_URL)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _uuid():
    return str(uuid.uuid4())

def _hash(pw: str) -> str:
    return pwd_context.hash(pw)

def _trap_code() -> str:
    return secrets.token_urlsafe(6)[:8].upper()

# The same clock the application uses (app/clock.py): the rows this writes are compared against
# now_utc() at runtime, so seeding from the host's local time would put the fixtures a day out on
# any machine that is not UTC (#443).
def _ago(days: int) -> datetime:
    return now_utc() - timedelta(days=days)

def _date_ago(days: int) -> date:
    return (now_utc() - timedelta(days=days)).date()

HIVE_TYPES = ["dadant", "langstroth", "other"]
QUEEN_COLORS = ["white", "yellow", "red", "green", "blue"]
MOODS = ["calm", "nervous", "aggressive"]

# Central European coordinates spread across DE / AT / CH
LOCATIONS = [
    (48.1351, 11.5820, "Munich"),
    (47.3769, 8.5417, "Zurich"),
    (48.2082, 16.3738, "Vienna"),
    (50.9333, 6.9500, "Cologne"),
    (53.5500, 10.0000, "Hamburg"),
    (48.7758, 9.1829, "Stuttgart"),
    (47.8095, 13.0550, "Salzburg"),
    (51.3397, 12.3731, "Leipzig"),
    (47.6779, 11.8609, "Bayrischzell"),
    (47.0707, 15.4395, "Graz"),
]

# ---------------------------------------------------------------------------
# Upsert helpers
# ---------------------------------------------------------------------------

def upsert_user(db: Session, email: str, name: str, password: str,
                is_admin: bool = False, is_supporter: bool = False) -> User:
    user = db.query(User).filter_by(email=email).first()
    if user is None:
        user = User(
            id=_uuid(), email=email, name=name,
            hashed_password=_hash(password),
            is_admin=is_admin, is_supporter=is_supporter,
        )
        db.add(user)
        print(f"  created user {email}")
    else:
        user.name = name
        user.is_admin = is_admin
        user.is_supporter = is_supporter
        print(f"  updated user {email}")
    db.flush()
    return user


def ensure_apiary(db: Session, user: User, name: str, lat: float, lon: float,
                  city: str, is_public: bool = True) -> Apiary:
    apiary = db.query(Apiary).filter_by(user_id=user.id, name=name).first()
    if apiary is None:
        apiary = Apiary(
            id=_uuid(), user_id=user.id, name=name,
            latitude=lat, longitude=lon,
            # city_latitude/city_longitude are normally derived by
            # _maybe_geocode() (backend/app/routers/apiaries.py) when an
            # apiary is created/updated through the API. This script writes
            # straight to the DB, bypassing that router entirely, so those
            # columns must be set here too -- otherwise the apiary counts
            # toward /public/stats totals but never renders as a map pin
            # (public.py only pins apiaries with city_latitude/longitude
            # set). LOCATIONS entries are already city-level coordinates,
            # so no separate geocoding call is needed for seed data.
            city_name=city, city_latitude=lat, city_longitude=lon,
            is_public=is_public,
            created_at=_ago(random.randint(120, 365)),
        )
        db.add(apiary)
        print(f"    created apiary '{name}'")
    return apiary


def ensure_hive(db: Session, apiary: Apiary, user: User, name: str, hive_type: str) -> Hive:
    hive = db.query(Hive).filter_by(apiary_id=apiary.id, name=name).first()
    if hive is None:
        batch = QrBatch(id=_uuid(), user_id=user.id, count=1)
        db.add(batch)
        db.flush()
        token = secrets.token_hex(8)
        qr = QrToken(token=token, batch_id=batch.id, user_id=user.id)
        db.add(qr)
        db.flush()
        hive = Hive(
            id=_uuid(), apiary_id=apiary.id, user_id=user.id, name=name,
            qr_token=token,
            hive_type=hive_type,
            created_at=_ago(random.randint(60, 180)),
        )
        db.add(hive)
        print(f"      created hive '{name}'")
    return hive


NOTES = [
    "Volk in guter Verfassung", "Weisel vorhanden",
    "Futterreserven prüfen", "Ableger gebildet",
]


def seed_inspections(db: Session, hive: Hive, count: int = 5, varroa_range: tuple = (0, 12)):
    # Visits seeded before the level was written carry a count only, and the hive page
    # shows "—" for them. Fill those in even when there is nothing left to add.
    for old in db.query(Inspection).filter_by(hive_id=hive.id, varroa_level=None).all():
        old.varroa_level = varroa_level_from_count(old.varroa_count)
    existing = db.query(Inspection).filter_by(hive_id=hive.id).count()
    if existing >= count:
        return
    for i in range(count - existing):
        days_ago = random.randint(5 + i * 12, 15 + i * 14)
        varroa = random.randint(*varroa_range)
        insp = Inspection(
            id=_uuid(), hive_id=hive.id,
            date=_date_ago(days_ago),
            # The newest visit is what the "Last visit" card on the hive page shows (#656), so
            # it is never a card with nothing on it: the queen seen and a note written.
            queen_seen=True if i == 0 else random.choice([True, False]),
            queen_color=random.choice(QUEEN_COLORS + [None, None]),
            brood_frames=random.randint(2, 8),
            honey_frames=random.randint(0, 6),
            varroa_count=varroa,
            # The API derives this from the count; this script writes past it.
            varroa_level=varroa_level_from_count(varroa),
            mood=random.choice(MOODS),
            notes=random.choice(NOTES if i == 0 else NOTES + [None, None, None]),
            created_at=_ago(days_ago),
        )
        db.add(insp)


# ---------------------------------------------------------------------------
# Hornet tracker seed (always recreated for clean state)
# ---------------------------------------------------------------------------

# NOTE: these are hotlinked Wikimedia Commons thumbnails, verified reachable
# as of this edit. Wikimedia occasionally renames/deletes files or changes
# its thumbnail-serving rules (this exact list broke once already — the
# previous three files were deleted from Commons, which made every seeded
# sighting photo return HTTP 400), so if sighting photos go blank again in
# the future, re-verify these three URLs first before assuming a code bug.
SIGHTING_PHOTOS = [
    "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c8/Vespa_velutina_nigrithorax_MHNT_dos.jpg/960px-Vespa_velutina_nigrithorax_MHNT_dos.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cc/Asian_hornet_%28Vespa_velutina%29.jpg/960px-Asian_hornet_%28Vespa_velutina%29.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/thumb/6/66/Asian_hornet_%2833283876513%29_%282%29.jpg/960px-Asian_hornet_%2833283876513%29_%282%29.jpg",
]

def seed_hornet_tracker(db: Session):
    print("\n  Clearing hornet tracker data …")
    db.query(HornetTrapCatch).delete()
    db.query(HornetTrap).delete()
    db.query(HornetSighting).delete()
    db.query(HornetNest).delete()
    db.query(HornetCatch).delete()
    db.flush()

    # --- Catches ---
    catch_locs = LOCATIONS[:8]
    for i, (lat, lon, city) in enumerate(catch_locs):
        jitter = lambda: random.uniform(-0.05, 0.05)
        db.add(HornetCatch(
            id=_uuid(),
            latitude=lat + jitter(),
            longitude=lon + jitter(),
            count=random.randint(1, 15),
            reporter_name=random.choice(["Klaus B.", "Marie L.", "Hans W.", None, None]),
            created_at=_ago(random.randint(1, 60)),
        ))
    print(f"    created {len(catch_locs)} catches")

    # --- Nests ---
    nest_data = [
        (48.15, 11.60, "found", "Nest in Birke, ca. 4 m Höhe"),
        (47.38, 8.55, "destruction_ordered", "Unterm Dachvorsprung"),
        (48.21, 16.38, "destroyed", "Vernichtet durch Feuerwehr"),
        (50.94, 6.96, "found", None),
        (53.56, 10.01, "destruction_ordered", "Im Schrebergarten"),
    ]
    for lat, lon, status, notes in nest_data:
        db.add(HornetNest(
            id=_uuid(), latitude=lat, longitude=lon,
            status=status, notes=notes,
            created_at=_ago(random.randint(5, 90)),
        ))
    print(f"    created {len(nest_data)} nests")

    # --- Sightings ---
    sightings_data = [
        ("pending",   2, 0, SIGHTING_PHOTOS[0]),
        ("pending",   1, 1, SIGHTING_PHOTOS[1]),
        ("confirmed", 8, 1, SIGHTING_PHOTOS[0]),
        ("confirmed", 5, 0, SIGHTING_PHOTOS[2]),
        ("rejected",  0, 4, SIGHTING_PHOTOS[1]),
        ("confirmed", 3, 0, SIGHTING_PHOTOS[0]),
        ("pending",   0, 0, SIGHTING_PHOTOS[2]),
    ]
    for status, yes_v, no_v, photo in sightings_data:
        lat, lon, city = random.choice(LOCATIONS)
        db.add(HornetSighting(
            id=_uuid(),
            latitude=lat + random.uniform(-0.02, 0.02),
            longitude=lon + random.uniform(-0.02, 0.02),
            photo_url=photo,
            status=status,
            yes_votes=yes_v,
            no_votes=no_v,
            reporter_name=random.choice(["Anna K.", "Peter S.", None]),
            created_at=_ago(random.randint(1, 30)),
        ))
    print(f"    created {len(sightings_data)} sightings")

    # --- Traps ---
    trap_data = [
        (48.14, 11.59, "Garten Nord", "Flaschenumleimfalle"),
        (47.37, 8.54, "Obstgarten Süd", None),
        (48.22, 16.39, "Weinberg Ost", "Zuckerwasser"),
        (50.93, 6.95, "Schrebergarten", None),
        (53.55, 10.00, "Balkon 3.OG", "Anis-Lockstoff"),
    ]
    for lat, lon, name, notes in trap_data:
        code = _trap_code()
        trap = HornetTrap(
            id=_uuid(), access_code=code,
            name=name, latitude=lat, longitude=lon,
            notes=notes, owner_name=random.choice(["Demo User", None]),
            created_at=_ago(random.randint(10, 60)),
        )
        db.add(trap)
        db.flush()
        # 3–8 daily catches per trap
        caught_dates = set()
        for _ in range(random.randint(3, 8)):
            d = _date_ago(random.randint(1, 30))
            if d not in caught_dates:
                caught_dates.add(d)
                db.add(HornetTrapCatch(
                    id=_uuid(), trap_id=trap.id,
                    count=random.randint(1, 10),
                    caught_on=d,
                    created_at=_ago(random.randint(1, 30)),
                ))
    print(f"    created {len(trap_data)} traps with catches")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Store screenshot accounts
# ---------------------------------------------------------------------------
#
# The demo account cannot be photographed for a store listing: the staging E2E suite signs
# in as demo and leaves its apiaries behind, so the list reads "e2e-apiary-1790951543272"
# seven times over. These accounts exist only to be photographed. Nothing else signs in as
# them, so nothing else writes to them.
#
# One per store language, because a German apiary name in the Spanish listing is the same
# mistake as an English interface there. The data is fixed rather than random: the same run
# must produce the same pictures, or every capture quietly changes the listing.

SCREENSHOT_PASSWORD = "demo1234"  # staging-only, same class as the demo account

SCREENSHOT_ACCOUNTS = {
    "de": {
        "name": "Imkerei Sonnenhang",
        "hive": "Volk",
        "apiaries": ["Hausgarten", "Streuobstwiese", "Waldrand"],
        "notes": ["Volk in guter Verfassung", "Weisel gesehen, schönes Brutnest",
                  "Honigraum aufgesetzt", "Futterreserven reichen"],
    },
    "en": {
        "name": "Sunnyside Apiaries",
        "hive": "Colony",
        "apiaries": ["Home Garden", "Old Orchard", "Woodland Edge"],
        "notes": ["Colony in good shape", "Queen seen, solid brood pattern",
                  "Added a honey super", "Stores look sufficient"],
    },
    "fr": {
        "name": "Rucher du Coteau",
        "hive": "Ruche",
        "apiaries": ["Jardin", "Vieux verger", "Lisière du bois"],
        "notes": ["Colonie en bonne forme", "Reine vue, beau couvain",
                  "Hausse posée", "Réserves suffisantes"],
    },
    "es": {
        "name": "Colmenar Solana",
        "hive": "Colmena",
        "apiaries": ["Huerto", "Olivar viejo", "Linde del bosque"],
        "notes": ["Colonia en buena forma", "Reina vista, buena puesta",
                  "Alza colocada", "Reservas suficientes"],
    },
    "pl": {
        "name": "Pasieka Słoneczna",
        "hive": "Rodzina",
        "apiaries": ["Ogród", "Stary sad", "Skraj lasu"],
        "notes": ["Rodzina w dobrej kondycji", "Matka widziana, zwarty czerw",
                  "Dołożono nadstawkę", "Zapasów wystarczy"],
    },
}

# Six visits across a season, newest first. A listing should show a well-kept colony, so the
# varroa count falls after a treatment and the mood settles — the demo data showed six
# "aggressive / high varroa" rows in a row, which reads like a warning, not an advertisement.
SCREENSHOT_VISITS = [
    # days_ago, brood, honey, varroa, mood,       queen_seen
    (6,         8,     6,      1,      "calm",     True),
    (20,        7,     5,      2,      "calm",     True),
    (34,        7,     4,      3,      "calm",     False),
    (48,        6,     3,      6,      "nervous",  True),
    (62,        5,     2,      9,      "nervous",  False),
    (76,        4,     1,      4,      "calm",     True),
]


# The tools that came with the home summary need something to show, or their screens are empty
# pages: the map of moves, the move history, the planned treatments. Hive and apiary are given as
# positions in the lists above (apiary 0 is the home yard), so the data reads the same in every
# language. Days are counted back from today; a negative number is still to come.
SCREENSHOT_MOVES = [
    # (to apiary, hive in it, from apiary, days ago, forage key)
    (0, 1, 1, 24, "rapeseed"),
    (0, 2, 2, 52, "acacia"),
    (1, 1, 0, 10, "rapeseed"),
]

SCREENSHOT_TREATMENTS = {
    # language: (for a whole apiary, for one hive)
    "en": ("Oxalic acid trickling", "Formic acid"),
    "de": ("Oxalsäure träufeln", "Ameisensäure"),
    "fr": ("Acide oxalique, dégouttement", "Acide formique"),
    "es": ("Ácido oxálico por goteo", "Ácido fórmico"),
    "pl": ("Kwas szczawiowy, podkraplanie", "Kwas mrówkowy"),
}


def seed_screenshot_account(db: Session, language: str) -> User:
    spec = SCREENSHOT_ACCOUNTS[language]
    user = upsert_user(db, f"screenshots-{language}@apiscan.app", spec["name"],
                       SCREENSHOT_PASSWORD, is_supporter=True)
    db.flush()

    apiaries, hives = [], {}
    for index, apiary_name in enumerate(spec["apiaries"]):
        lat, lon, city = LOCATIONS[index]
        # Deliberately not public: these colonies are props and must not move the community
        # map, the heatmap or the member statistics.
        apiary = ensure_apiary(db, user, apiary_name, lat, lon, city, is_public=False)
        db.flush()
        apiaries.append(apiary)

        for number in range(1, 4 if index == 0 else 3):
            hive = ensure_hive(db, apiary, user, f"{spec['hive']} {number}",
                               HIVE_TYPES[number % len(HIVE_TYPES)])
            db.flush()
            hives[(index, number)] = hive
            seed_screenshot_visits(db, hive, spec["notes"])

    seed_screenshot_moves(db, user, apiaries, hives)
    seed_screenshot_treatments(db, user, language, apiaries, hives)

    # One batch worth photographing. ensure_hive creates a batch of a single code per hive,
    # which makes the QR screen a list of ones.
    batch = db.query(QrBatch).filter_by(user_id=user.id, count=12).first()
    if batch is None:
        batch = QrBatch(id=_uuid(), user_id=user.id, count=12)
        db.add(batch)
        db.flush()
        for _ in range(12):
            db.add(QrToken(token=secrets.token_hex(8), batch_id=batch.id, user_id=user.id))
        print(f"    created a QR batch of 12 for {language}")

    return user


def seed_screenshot_moves(db: Session, user: User, apiaries: list, hives: dict):
    """Rewrite the move history of these props, like the visits: the list above is the authority."""
    for hive in hives.values():
        for move in db.query(HiveMove).filter_by(hive_id=hive.id).all():
            db.delete(move)
    db.flush()

    for to_index, number, from_index, days_ago, forage in SCREENSHOT_MOVES:
        hive, origin, target = hives[(to_index, number)], apiaries[from_index], apiaries[to_index]
        db.add(HiveMove(
            id=_uuid(), hive_id=hive.id,
            from_apiary_id=origin.id, to_apiary_id=target.id,
            moved_on=_date_ago(days_ago), forage=forage,
            # Both ends are copied into the row when a move is made, so the history survives a
            # renamed apiary; this script writes the row itself and has to copy them too.
            from_name=origin.name, from_latitude=origin.latitude, from_longitude=origin.longitude,
            to_name=target.name, to_latitude=target.latitude, to_longitude=target.longitude,
            created_by_id=user.id, created_at=_ago(days_ago),
        ))


def seed_screenshot_treatments(db: Session, user: User, language: str, apiaries: list, hives: dict):
    """Two planned treatments and one that is done, so the list shows all three states."""
    for treatment in db.query(PlannedTreatment).filter_by(created_by_id=user.id).all():
        db.delete(treatment)
    db.flush()

    for_apiary, for_hive = SCREENSHOT_TREATMENTS[language]
    db.add(PlannedTreatment(id=_uuid(), apiary_id=apiaries[0].id, product=for_apiary,
                            due_on=_date_ago(-6), created_by_id=user.id))
    db.add(PlannedTreatment(id=_uuid(), hive_id=hives[(0, 1)].id, product=for_hive,
                            due_on=_date_ago(-18), created_by_id=user.id))
    db.add(PlannedTreatment(id=_uuid(), apiary_id=apiaries[1].id, product=for_apiary,
                            due_on=_date_ago(40), done_on=_date_ago(38), created_by_id=user.id))


def seed_screenshot_visits(db: Session, hive: Hive, notes: list):
    """Rewrite the visits rather than skipping them when some already exist.

    These are props, so the list above is the authority: when it changes — a varroa level
    added, a mood softened — the next seed must carry that through. The ordinary demo data
    is left alone; only these accounts are rewritten, and the row count stays the same, so
    reseeding still changes nothing that anybody can see.
    """
    existing = db.query(Inspection).filter_by(hive_id=hive.id).all()
    for inspection in existing:
        db.delete(inspection)
    db.flush()

    for position, (days_ago, brood, honey, varroa, mood, queen_seen) in enumerate(SCREENSHOT_VISITS):
        db.add(Inspection(
            id=_uuid(), hive_id=hive.id,
            date=_date_ago(days_ago),
            queen_seen=queen_seen,
            # The SICAMM colour for a queen of this season; a different colour per hive would
            # look like a yard whose queens were all bought in different years.
            queen_color="blue" if queen_seen else None,
            brood_frames=brood,
            honey_frames=honey,
            varroa_count=varroa,
            # The router derives this from the count when an inspection comes through the
            # API; this script writes straight to the database and has to do it itself, or
            # the hive list shows no varroa reading at all. Same helper, so the two agree.
            varroa_level=varroa_level_from_count(varroa),
            mood=mood,
            notes=notes[position % len(notes)] if position < 3 else None,
            created_at=_ago(days_ago),
        ))


def main():
    print("=== HivePulse Staging Seed ===\n")

    with Session(engine) as db:
        # --- Demo user ---
        print("Users:")
        demo = upsert_user(db, "demo@apiscan.app", "Demo Beekeeper", "demo1234",
                           is_supporter=True)

        # --- Admin user ---
        admin = upsert_user(db, "admin@apiscan.app", "Admin User", "admin1234",
                            is_admin=True, is_supporter=True)

        # --- Public apiaries (spread across all LOCATIONS for map/heatmap coverage) ---
        # (name, LOCATIONS index, owner, varroa_range) -- varroa ranges are
        # deliberately spread across low(<2)/medium(2-5)/high(>5) so the
        # public heatmap actually shows all three legend colors instead of
        # clustering around one tier, and locations cover most of LOCATIONS
        # instead of just 3 cities, so the heatmap has enough spatial spread
        # to look like a real heatmap rather than a couple of isolated dots.
        print("\nPublic apiaries (map + heatmap coverage):")
        apiary_defs = [
            ("Stadtimkerei München", 0, demo, (0, 1)),
            ("Zürcher Hofimkerei", 1, demo, (6, 10)),
            ("Wiener Dachimkerei", 2, demo, (2, 4)),
            ("Versuchsbienenstand Köln", 3, admin, (7, 11)),
            ("Hafenimkerei Hamburg", 4, admin, (0, 1)),
            ("Schwabenimkerei Stuttgart", 5, admin, (3, 5)),
            ("Alpenhof Salzburg", 6, demo, (1, 2)),
            ("Messeimkerei Leipzig", 7, admin, (8, 12)),
            ("Bergimkerei Bayrischzell", 8, demo, (3, 4)),
            ("Almimkerei Graz", 9, admin, (0, 2)),
        ]
        for apiary_name, loc_idx, owner, varroa_range in apiary_defs:
            lat, lon, city = LOCATIONS[loc_idx]
            apiary = ensure_apiary(db, owner, apiary_name, lat, lon, city)
            for j in range(random.randint(2, 4)):
                hive = ensure_hive(db, apiary, owner, f"Volk {j + 1}", random.choice(HIVE_TYPES))
                seed_inspections(db, hive, count=random.randint(5, 8), varroa_range=varroa_range)

        # --- Store screenshot accounts (one per listing language) ---
        print("\nStore screenshot accounts:")
        for language in SCREENSHOT_ACCOUNTS:
            seed_screenshot_account(db, language)

        # --- Hornet tracker ---
        print("\nHornet tracker:")
        seed_hornet_tracker(db)

        db.commit()

    print("\n=== Seeding complete ===")
    print("  demo@apiscan.app  / demo1234  (supporter)")
    print("  admin@apiscan.app / admin1234 (admin + supporter)")
    for language in SCREENSHOT_ACCOUNTS:
        print(f"  screenshots-{language}@apiscan.app / {SCREENSHOT_PASSWORD} (store screenshots)")


if __name__ == "__main__":
    main()
