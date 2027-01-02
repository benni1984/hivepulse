"""Both apps work out the home summary from their local copy (#882). They run the same cases; the
server answers them here, so all three agree. The file exists once per app, so that a change to it
starts that app's CI job."""
import json
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from app.models import Apiary, Hive, Inspection, PlannedTreatment, QrBatch, QrToken, User

ROOT = Path(__file__).resolve().parents[2]
ANDROID = ROOT / "android/app/src/test/resources/home/cases.json"
IOS = ROOT / "ios/HivePulseTests/Fixtures/home_cases.json"
CASES = json.loads(ANDROID.read_text(encoding="utf-8"))["cases"]
API = "/api/v1"


def test_both_apps_run_the_same_home_cases():
    assert ANDROID.read_text(encoding="utf-8") == IOS.read_text(encoding="utf-8")


def _when(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _fill(db, case, user_id):
    db.add(QrBatch(id="batch", user_id=user_id, count=len(case["hives"])))
    for a in case["apiaries"]:
        db.add(Apiary(id=a["id"], user_id=user_id, name=a["name"], created_at=_when(a["created_at"])))
    for h in case["hives"]:
        db.add(QrToken(token=h["qr_token"], batch_id="batch", user_id=user_id))
        db.add(Hive(id=h["id"], qr_token=h["qr_token"], apiary_id=h["apiary_id"], user_id=user_id,
                    name=h["name"], hive_type=h["hive_type"], created_at=_when(h["created_at"])))
    for i in case["inspections"]:
        db.add(Inspection(id=i["id"], hive_id=i["hive_id"], date=date.fromisoformat(i["date"]),
                          created_at=_when(i["created_at"]), varroa_level=i["varroa_level"], mood=i["mood"],
                          queen_seen=i["queen_seen"], swarm_cells_seen=i["swarm_cells_seen"]))
    for t in case["treatments"]:
        target = t["target"]
        db.add(PlannedTreatment(
            id=t["id"], product=t["product"], due_on=date.fromisoformat(t["due_on"]),
            done_on=date.fromisoformat(t["done_on"]) if t["done_on"] else None,
            hive_id=target["id"] if target["type"] == "hive" else None,
            apiary_id=target["id"] if target["type"] == "apiary" else None,
            created_at=_when(t["created_at"])))
    db.commit()


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_the_server_answers_the_cases_as_the_apps_expect(client, db_session, case):
    client.post(f"{API}/auth/register", json={
        "email": "home@example.com", "password": "password123", "name": "Home", "locale": "en"})
    token = client.post(f"{API}/auth/login", json={
        "email": "home@example.com", "password": "password123"}).json()["access_token"]
    user = db_session.query(User).filter(User.email == "home@example.com").first()
    user.reminder_interval_days = case["interval_days"]
    _fill(db_session, case, user.id)

    today = date.fromisoformat(case["today"])
    with patch("app.routers.home.today_utc", return_value=today), \
         patch("app.routers.treatments.today_utc", return_value=today):
        got = client.get(f"{API}/home", headers={"Authorization": f"Bearer {token}"}).json()

    inspections, health, treatments = got["inspections"], got["health"], got["treatments"]
    assert {
        "apiary_count": got["apiary_count"],
        "hive_count": got["hive_count"],
        "overdue_count": inspections["overdue_count"],
        "due_soon_count": inspections["due_soon_count"],
        "next": [[n["hive_id"], n["due_on"], n["overdue_days"], n["last_inspection_on"]] for n in inspections["next"]],
        "ok": health["ok"], "watch": health["watch"], "alert": health["alert"], "unknown": health["unknown"],
        "attention": [[a["hive_id"], a["status"], a["reasons"]] for a in health["attention"]],
        "open_count": treatments["open_count"],
        "treatments_overdue": treatments["overdue_count"],
        "upcoming": [[t["id"], t["overdue"]] for t in treatments["upcoming"]],
    } == case["expected"]
