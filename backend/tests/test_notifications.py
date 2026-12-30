"""Tests for POST /api/v1/notifications/send-reminders."""
from datetime import datetime, timedelta, timezone

import pytest
# The same clock the endpoints use. With date.today() the test and the code disagree
# between midnight local and midnight UTC, which is how #443 surfaced.
from app.clock import today_utc


ENDPOINT = "/api/v1/notifications/send-reminders"
SECRET = "test-cron-secret-abc123"


@pytest.fixture(autouse=True)
def set_cron_secret(monkeypatch):
    """Patch settings.cron_secret for every test in this module."""
    from app import config as cfg
    monkeypatch.setattr(cfg.settings, "cron_secret", SECRET)


def _cron_headers():
    return {"X-Cron-Secret": SECRET}


# ---------------------------------------------------------------------------
# Auth / secret guard
# ---------------------------------------------------------------------------


def test_send_reminders_requires_cron_secret(client):
    r = client.post(ENDPOINT)
    assert r.status_code == 401


def test_send_reminders_wrong_secret_returns_401(client):
    r = client.post(ENDPOINT, headers={"X-Cron-Secret": "wrong-secret"})
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# Skipping logic
# ---------------------------------------------------------------------------


def test_send_reminders_skips_disabled_user(auth_client, db_session):
    """User with reminder_enabled=False must be counted in skipped_disabled."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    user.reminder_enabled = False
    user.push_token_fcm = "fake-fcm-token"
    db_session.commit()

    r = auth_client.post(ENDPOINT, headers=_cron_headers())
    assert r.status_code == 200
    data = r.json()
    assert data["skipped_disabled"] >= 1
    assert data["sent"] == 0


def test_send_reminders_skips_off_season_user(auth_client, db_session, monkeypatch):
    """User whose current month is outside their season window is skipped."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    # Set season Apr–Aug, force current month to January
    user.reminder_season_start = 4
    user.reminder_season_end = 8
    user.push_token_fcm = "fake-fcm-token"
    db_session.commit()

    # Freeze time to January
    import app.routers.notifications as notif_module
    monkeypatch.setattr(
        notif_module,
        "datetime",
        type("_DT", (), {"now": staticmethod(lambda tz=None: datetime(2026, 1, 15, tzinfo=timezone.utc))})(),
    )

    r = auth_client.post(ENDPOINT, headers=_cron_headers())
    assert r.status_code == 200
    data = r.json()
    assert data["skipped_off_season"] >= 1
    assert data["sent"] == 0


def test_send_reminders_skips_user_with_no_channel(auth_client, db_session):
    """User with no push token and email reminders off must be counted in skipped_no_channel."""
    from app.models import User
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    # Year-round season: with the default Apr–Aug window this test was counted as
    # skipped_off_season (and failed) whenever the suite ran from September to March.
    user.reminder_season_start = 1
    user.reminder_season_end = 12
    db_session.commit()

    r = auth_client.post(ENDPOINT, headers=_cron_headers())
    assert r.status_code == 200
    data = r.json()
    # Default user has no push token and reminder_email_enabled defaults to False
    assert data["skipped_no_channel"] >= 1
    assert data["sent"] == 0


def test_send_reminders_email_only_channel_not_skipped(auth_client, db_session, monkeypatch):
    """User with reminder_email_enabled=True and no push token must still be sent to."""
    from app.models import User, Apiary, Hive, QrBatch, QrToken
    import uuid

    user = db_session.query(User).filter(User.email == "test@example.com").first()
    user.reminder_email_enabled = True
    user.reminder_interval_days = 7
    user.reminder_season_start = 1
    user.reminder_season_end = 12

    apiary = Apiary(id=str(uuid.uuid4()), user_id=user.id, name="Test Apiary")
    batch = QrBatch(id=str(uuid.uuid4()), user_id=user.id, count=1)
    qr = QrToken(token=str(uuid.uuid4()), batch_id=batch.id, user_id=user.id)
    hive = Hive(
        id=str(uuid.uuid4()),
        qr_token=qr.token,
        apiary_id=apiary.id,
        user_id=user.id,
        name="Test Hive",
    )
    db_session.add_all([apiary, batch, qr, hive])
    db_session.commit()

    from app.routers import notifications
    monkeypatch.setattr(notifications, "_send_reminder_email", lambda *a: True)

    r = auth_client.post(ENDPOINT, headers=_cron_headers())
    assert r.status_code == 200
    data = r.json()
    assert data["sent"] == 1
    assert data["skipped_no_channel"] == 0


# ---------------------------------------------------------------------------
# Overdue hive detection
# ---------------------------------------------------------------------------


def test_send_reminders_counts_overdue_hives(auth_client, db_session, monkeypatch):
    """User with an overdue hive and a push token → sent increments to 1."""
    from app.models import User, Apiary, Hive, QrBatch, QrToken
    import uuid

    # Give the user a push token
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    user.push_token_fcm = "fake-fcm-token"
    user.reminder_interval_days = 7
    user.reminder_season_start = 1  # always in season
    user.reminder_season_end = 12

    # Create apiary → QR batch → token → hive (no inspection = always overdue)
    apiary = Apiary(id=str(uuid.uuid4()), user_id=user.id, name="Test Apiary")
    batch = QrBatch(id=str(uuid.uuid4()), user_id=user.id, count=1)
    qr = QrToken(token=str(uuid.uuid4()), batch_id=batch.id, user_id=user.id)
    hive = Hive(
        id=str(uuid.uuid4()),
        qr_token=qr.token,
        apiary_id=apiary.id,
        user_id=user.id,
        name="Test Hive",
    )
    db_session.add_all([apiary, batch, qr, hive])
    db_session.commit()

    from app.routers import notifications
    from app.utils.push import PushResult
    monkeypatch.setattr(notifications, "send_fcm", lambda *a: PushResult.SENT)

    r = auth_client.post(ENDPOINT, headers=_cron_headers())
    assert r.status_code == 200
    data = r.json()
    assert data["sent"] == 1


def test_send_reminders_skips_recently_inspected_hives(auth_client, db_session):
    """User whose hive was inspected yesterday must NOT trigger a reminder."""
    from app.models import User, Apiary, Hive, Inspection, QrBatch, QrToken
    import uuid
    from datetime import date

    user = db_session.query(User).filter(User.email == "test@example.com").first()
    user.push_token_fcm = "fake-fcm-token"
    user.reminder_interval_days = 7
    user.reminder_season_start = 1
    user.reminder_season_end = 12

    apiary = Apiary(id=str(uuid.uuid4()), user_id=user.id, name="Test Apiary")
    batch = QrBatch(id=str(uuid.uuid4()), user_id=user.id, count=1)
    qr = QrToken(token=str(uuid.uuid4()), batch_id=batch.id, user_id=user.id)
    hive = Hive(
        id=str(uuid.uuid4()),
        qr_token=qr.token,
        apiary_id=apiary.id,
        user_id=user.id,
        name="Test Hive",
    )
    # Inspection created right now (definitely within interval)
    insp = Inspection(
        id=str(uuid.uuid4()),
        hive_id=hive.id,
        date=today_utc(),
        created_at=datetime.now(timezone.utc),
    )
    db_session.add_all([apiary, batch, qr, hive, insp])
    db_session.commit()

    r = auth_client.post(ENDPOINT, headers=_cron_headers())
    assert r.status_code == 200
    data = r.json()
    assert data["sent"] == 0


# ---------------------------------------------------------------------------
# Result shape
# ---------------------------------------------------------------------------


def test_send_reminders_returns_counts(auth_client):
    """Response must contain all four count keys."""
    r = auth_client.post(ENDPOINT, headers=_cron_headers())
    assert r.status_code == 200
    data = r.json()
    for key in ("sent", "skipped_off_season", "skipped_disabled", "skipped_no_channel"):
        assert key in data
        assert isinstance(data[key], int)


def _overdue_user_with_tokens(db_session):
    """A user whose single hive has never been inspected, reachable on both platforms."""
    from app.models import User, Apiary, Hive, QrBatch, QrToken
    import uuid

    user = db_session.query(User).filter(User.email == "test@example.com").first()
    user.push_token_fcm = "fcm-token"
    user.push_token_apns = "apns-token"
    user.reminder_interval_days = 7
    user.reminder_season_start = 1
    user.reminder_season_end = 12

    apiary = Apiary(id=str(uuid.uuid4()), user_id=user.id, name="Test Apiary")
    batch = QrBatch(id=str(uuid.uuid4()), user_id=user.id, count=1)
    qr = QrToken(token=str(uuid.uuid4()), batch_id=batch.id, user_id=user.id)
    hive = Hive(id=str(uuid.uuid4()), qr_token=qr.token, apiary_id=apiary.id,
                user_id=user.id, name="Test Hive")
    db_session.add_all([apiary, batch, qr, hive])
    db_session.commit()
    return user


def test_reminder_push_goes_to_both_platforms_in_the_users_language(auth_client, db_session, monkeypatch):
    """The stub never sent anything; this pins that both senders are actually called."""
    from app.routers import notifications
    from app.utils.push import PushResult

    user = _overdue_user_with_tokens(db_session)
    user.locale = "de"
    db_session.commit()

    sent = []
    monkeypatch.setattr(notifications, "send_fcm",
                        lambda token, title, body: sent.append(("fcm", token, title)) or PushResult.SENT)
    monkeypatch.setattr(notifications, "send_apns",
                        lambda token, title, body: sent.append(("apns", token, title)) or PushResult.SENT)

    r = auth_client.post(ENDPOINT, headers=_cron_headers())

    assert r.status_code == 200
    assert [channel for channel, _, _ in sent] == ["fcm", "apns"]
    assert all(title == "Durchsicht fällig" for _, _, title in sent)


def test_a_dead_token_is_dropped_instead_of_being_retried_nightly(auth_client, db_session, monkeypatch):
    from app.models import User
    from app.routers import notifications
    from app.utils.push import PushResult

    _overdue_user_with_tokens(db_session)

    monkeypatch.setattr(notifications, "send_fcm", lambda *a: PushResult.UNREGISTERED)
    monkeypatch.setattr(notifications, "send_apns", lambda *a: PushResult.SENT)

    auth_client.post(ENDPOINT, headers=_cron_headers())

    db_session.expire_all()
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    assert user.push_token_fcm is None, "the uninstalled app's token must not be kept"
    assert user.push_token_apns == "apns-token", "the working token stays"


def test_a_failing_push_does_not_stop_the_run(auth_client, db_session, monkeypatch):
    from app.routers import notifications
    from app.utils.push import PushResult

    _overdue_user_with_tokens(db_session)
    monkeypatch.setattr(notifications, "send_fcm", lambda *a: PushResult.FAILED)
    monkeypatch.setattr(notifications, "send_apns", lambda *a: PushResult.FAILED)

    r = auth_client.post(ENDPOINT, headers=_cron_headers())

    assert r.status_code == 200
    assert r.json()["sent"] == 0
    assert r.json()["failed"] == 1


def test_a_reminder_that_reached_nobody_is_tried_again_on_the_next_run(auth_client, db_session, monkeypatch):
    from app.models import User
    from app.routers import notifications
    from app.utils.push import PushResult

    _overdue_user_with_tokens(db_session)
    monkeypatch.setattr(notifications, "send_fcm", lambda *a: PushResult.FAILED)
    monkeypatch.setattr(notifications, "send_apns", lambda *a: PushResult.SKIPPED)
    assert auth_client.post(ENDPOINT, headers=_cron_headers()).json()["failed"] == 1

    db_session.expire_all()
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    assert user.reminded_at is None

    monkeypatch.setattr(notifications, "send_fcm", lambda *a: PushResult.SENT)
    assert auth_client.post(ENDPOINT, headers=_cron_headers()).json()["sent"] == 1


@pytest.mark.parametrize("accepted, sent", [(True, 1), (False, 0)])
def test_the_email_decides_when_the_push_fails(auth_client, db_session, monkeypatch, accepted, sent):
    from app.routers import notifications
    from app.utils.push import PushResult

    user = _overdue_user_with_tokens(db_session)
    user.reminder_email_enabled = True
    db_session.commit()
    monkeypatch.setattr(notifications, "send_fcm", lambda *a: PushResult.FAILED)
    monkeypatch.setattr(notifications, "send_apns", lambda *a: PushResult.FAILED)
    monkeypatch.setattr(notifications, "_send_reminder_email", lambda *a: accepted)

    data = auth_client.post(ENDPOINT, headers=_cron_headers()).json()

    assert (data["sent"], data["failed"]) == (sent, 1 - sent)


# ---------------------------------------------------------------------------
# The daily run from Vercel Cron, and once per morning (#768)
# ---------------------------------------------------------------------------


def _bearer(secret=SECRET):
    return {"Authorization": f"Bearer {secret}"}


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": SECRET},
                                     {"X-Cron-Secret": SECRET}])
def test_the_cron_call_needs_the_bearer_secret(client, headers):
    assert client.get(ENDPOINT, headers=headers).status_code == 401


def test_the_cron_call_is_refused_without_a_configured_secret(client, monkeypatch):
    import app.config as cfg

    monkeypatch.setattr(cfg.settings, "cron_secret", "")
    assert client.get(ENDPOINT, headers={"Authorization": "Bearer "}).status_code == 401


def test_the_cron_call_checks_in_with_sentry_and_the_run_by_hand_does_not(client, monkeypatch):
    import contextlib
    import sentry_sdk.crons

    checked_in = []

    def monitor(monitor_slug, monitor_config):
        checked_in.append((monitor_slug, monitor_config["schedule"]["value"]))
        return contextlib.nullcontext()

    monkeypatch.setattr(sentry_sdk.crons, "monitor", monitor)
    assert client.post(ENDPOINT, headers=_cron_headers()).status_code == 200
    assert checked_in == []
    assert client.get(ENDPOINT, headers=_bearer()).status_code == 200
    assert checked_in == [("send-reminders", "0 6 * * *")]


def test_a_second_run_does_not_remind_again_until_the_next_morning(auth_client, db_session, monkeypatch):
    from app.models import User
    from app.routers import notifications

    _overdue_user_with_tokens(db_session)
    pushes = []
    monkeypatch.setattr(notifications, "_send_push",
                        lambda user, **_: pushes.append(user.id) or {"android": notifications.PushResult.SENT})

    assert auth_client.get(ENDPOINT, headers=_bearer()).json()["sent"] == 1
    assert auth_client.get(ENDPOINT, headers=_bearer()).json()["sent"] == 0
    assert len(pushes) == 1

    user = db_session.query(User).filter(User.email == "test@example.com").first()
    db_session.refresh(user)
    user.reminded_at = user.reminded_at - timedelta(hours=23)
    db_session.commit()
    assert auth_client.get(ENDPOINT, headers=_bearer()).json()["sent"] == 1


def test_vercel_calls_it_every_morning_and_only_in_production():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    crons = json.loads((root / "vercel.json").read_text(encoding="utf-8"))["crons"]
    assert crons == [{"path": ENDPOINT, "schedule": "0 6 * * *"}]

    ci = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    staging = ci[ci.index("  deploy-staging:"):ci.index("  e2e-staging:")]
    assert staging.index("jq 'del(.crons)'") < staging.index("vercel build")
    assert "del(.crons)" not in ci[ci.index("  e2e-staging:"):]

    by_hand = (root / ".github/workflows/send-reminders.yml").read_text(encoding="utf-8")
    assert "schedule:" not in by_hand
