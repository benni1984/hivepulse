"""Notification router — inspection reminder push + email notifications.

/send-reminders runs daily at 06:00 UTC: Vercel Cron calls it with GET and
`Authorization: Bearer CRON_SECRET` (vercel.json). POST with X-Cron-Secret is the run by hand. Push goes out through
app/utils/push.py (FCM and APNs), set up as docs/push-setup.md says.
Email delivery (opt-in via reminder_email_enabled) is fully functional today
via Resend, the same provider already used for password-reset emails -- it's
the only channel available to web-only users, since push tokens are only
ever registered by the iOS/Android apps.
"""
import logging
import secrets
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import or_

from typing import Optional

from app.access import Scope
from app.config import settings
from app.utils import entitlements, paddle_key
from app.notifications_i18n import reminder_email, reminder_push
from app.utils.push import PushResult, send_apns, send_fcm
from app.database import get_db
from app.deps import DB
from app.models import Apiary, Hive, Inspection, User
from app.schemas import ReminderSendResult

router = APIRouter(prefix="/notifications", tags=["notifications"])
logger = logging.getLogger(__name__)

#: Vercel may deliver one cron event twice, and somebody may run it by hand. Shorter than a day,
#: so that a morning run which started a little earlier than yesterday's still reminds.
REMIND_GAP = timedelta(hours=20)

#: Sentry raises an issue when the morning run does not check in.
MONITOR = {
    "schedule": {"type": "crontab", "value": "0 6 * * *"},
    "timezone": "UTC",
    "checkin_margin": 60,
    "max_runtime": 10,
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _send_push(user, title: str, body: str, db) -> dict[str, PushResult]:
    """Deliver to whichever device tokens the account has, and forget dead ones.

    A token the platform reports as unregistered (app uninstalled, token replaced) would
    otherwise be retried on every cron run forever.

    Returns what became of each token there was, keyed "android" / "ios".
    """
    results: dict[str, PushResult] = {}
    if user.push_token_fcm:
        results["android"] = send_fcm(user.push_token_fcm, title, body)
        if results["android"] is PushResult.UNREGISTERED:
            logger.info("Dropping dead FCM token for user %s", user.id)
            user.push_token_fcm = None
    if user.push_token_apns:
        results["ios"] = send_apns(user.push_token_apns, title, body)
        if results["ios"] is PushResult.UNREGISTERED:
            logger.info("Dropping dead APNs token for user %s", user.id)
            user.push_token_apns = None
    db.commit()
    return results


def _send_reminder_email(to_email: str, overdue_count: int, locale: Optional[str] = None) -> bool:
    """Send an inspection-reminder email via Resend.

    Same provider/pattern as the password-reset email (auth.py's
    _send_reset_email) -- logs and returns rather than raising when
    RESEND_API_KEY is absent, since this must never break the cron run for
    every other user just because one email failed to send. True when Resend accepted it.
    """
    if not settings.resend_api_key:
        logger.warning("RESEND_API_KEY not configured — skipping reminder email to %s", to_email)
        return False
    subject, html = reminder_email(overdue_count, settings.app_base_url, locale)
    try:
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={
                "from": "HivePulse <noreply@multihead.de>",
                "to": [to_email],
                "subject": subject,
                "html": html,
            },
            timeout=10,
        )
        if resp.status_code >= 400:
            logger.error("Resend API error %s: %s", resp.status_code, resp.text)
        else:
            logger.info("Reminder email sent to %s (id=%s)", to_email, resp.json().get("id"))
            return True
    except Exception as exc:
        logger.error("Failed to send reminder email: %s", exc)
    return False


def _get_overdue_hive_count(user: User, interval_days: int, db) -> int:
    """Count hives the user can work on that have not been inspected within interval_days.

    That includes hives other beekeepers shared with them, so two people on the same hive both
    get the reminder.
    """
    from sqlalchemy import func, select

    cutoff = datetime.now(timezone.utc) - timedelta(days=interval_days)

    # Subquery: latest inspection created_at per hive
    latest_by_hive = (
        select(Inspection.hive_id, func.max(Inspection.created_at).label("latest"))
        .group_by(Inspection.hive_id)
        .subquery()
    )

    # Select of hive IDs the user can work on
    user_hive_sel = select(Hive.id).where(Scope(db, user).hive_filter())

    # Hives with no inspection at all
    never_inspected = (
        db.query(Hive.id)
        .filter(Hive.id.in_(user_hive_sel))
        .outerjoin(latest_by_hive, Hive.id == latest_by_hive.c.hive_id)
        .filter(latest_by_hive.c.latest.is_(None))
        .count()
    )

    # Hives whose latest inspection is older than cutoff
    overdue = (
        db.query(Hive.id)
        .filter(Hive.id.in_(user_hive_sel))
        .join(latest_by_hive, Hive.id == latest_by_hive.c.hive_id)
        .filter(latest_by_hive.c.latest < cutoff)
        .count()
    )

    return never_inspected + overdue


def _claim(db, user_id: str) -> bool:
    """Marks the account as reminded now; False when it already was. One statement, so two runs
    at the same moment cannot both win."""
    now = datetime.now(timezone.utc)
    claimed = (
        db.query(User)
        .filter(User.id == user_id, or_(User.reminded_at.is_(None), User.reminded_at < now - REMIND_GAP))
        .update({User.reminded_at: now}, synchronize_session=False)
    )
    db.commit()
    return claimed == 1


def _release(db, user_id: str, previous: Optional[datetime]) -> None:
    """Takes back a claim whose message reached nobody, so that the next run tries again."""
    db.query(User).filter(User.id == user_id).update({User.reminded_at: previous}, synchronize_session=False)
    db.commit()


def _require_secret(incoming: str) -> None:
    # Protect against empty cron_secret in dev by requiring non-empty match
    if not settings.cron_secret or not secrets.compare_digest(
        incoming.encode(), settings.cron_secret.encode()
    ):
        raise HTTPException(status_code=401, detail="Unauthorized")


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post("/send-reminders", response_model=ReminderSendResult)
def send_reminders(request: Request, db: DB) -> ReminderSendResult:
    """The run by hand — same work as the cron, protected by the X-Cron-Secret header."""
    _require_secret(request.headers.get("X-Cron-Secret", ""))
    return _run(db)


@router.get("/send-reminders", response_model=ReminderSendResult, include_in_schema=False)
def send_reminders_cron(request: Request, db: DB) -> ReminderSendResult:
    """What Vercel Cron calls. Only this one checks in with Sentry, so a run by hand cannot
    hide a morning that was missed."""
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    _require_secret(token if scheme == "Bearer" else "")

    import sentry_sdk
    from sentry_sdk.crons import monitor

    try:
        with monitor(monitor_slug="send-reminders", monitor_config=MONITOR):
            return _run(db)
    finally:
        # The function is frozen once it has answered, with the check-in still in the queue.
        sentry_sdk.flush(timeout=2)


def _run(db) -> ReminderSendResult:
    """Check all users and send overdue inspection reminders."""
    current_month = datetime.now(timezone.utc).month
    users = db.query(User).all()

    sent = 0
    failed = 0
    skipped_off_season = 0
    skipped_disabled = 0
    skipped_no_channel = 0

    for user in users:
        if not user.reminder_enabled:
            skipped_disabled += 1
            continue

        start = user.reminder_season_start
        end = user.reminder_season_end
        if start <= end:
            in_season = start <= current_month <= end
        else:
            # Season wraps the year boundary (e.g. Oct → Feb)
            in_season = current_month >= start or current_month <= end

        if not in_season:
            skipped_off_season += 1
            continue

        has_push_token = bool(user.push_token_fcm or user.push_token_apns)
        if not has_push_token and not user.reminder_email_enabled:
            skipped_no_channel += 1
            continue

        overdue = _get_overdue_hive_count(user, user.reminder_interval_days, db)
        previous = user.reminded_at
        if overdue > 0 and _claim(db, user.id):
            delivered = False
            # Independent channels -- a user with both a push token and
            # reminder_email_enabled gets both, not one-or-the-other.
            if has_push_token:
                title, body = reminder_push(overdue, user.locale)
                results = _send_push(user, title=title, body=body, db=db)
                delivered = PushResult.SENT in results.values()
            if user.reminder_email_enabled:
                delivered = _send_reminder_email(user.email, overdue, user.locale) or delivered
            if delivered:
                sent += 1
            else:
                _release(db, user.id, previous)
                failed += 1

    # The same daily run closes the gap a lost subscription webhook leaves. It lives here rather
    # than in a cron of its own because this one already runs every day and an extra schedule is
    # an extra thing to forget; the cost is that this endpoint does slightly more than its name
    # says (#17).
    lapsed = entitlements.sweep_expired(db)
    if lapsed:
        db.commit()

    # And the one thing no request path can discover: the Paddle API key has an expiry date, and
    # when it passes RevenueCat loses Paddle while this server carries on answering (#528). Same
    # reasoning as the sweep above -- this run already happens every morning.
    paddle_key.warn_if_expiring()

    return ReminderSendResult(
        sent=sent,
        failed=failed,
        skipped_off_season=skipped_off_season,
        skipped_disabled=skipped_disabled,
        skipped_no_channel=skipped_no_channel,
        subscriptions_lapsed=lapsed,
    )
