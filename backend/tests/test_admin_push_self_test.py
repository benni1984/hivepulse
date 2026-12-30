"""POST /api/v1/admin/self-test/push — try the push channel without waiting for the morning."""
from app.models import User
from app.routers import notifications
from app.utils.push import PushResult

ENDPOINT = "/api/v1/admin/self-test/push"


def _admin(db_session, **fields):
    user = db_session.query(User).filter(User.email == "test@example.com").first()
    user.is_admin = True
    for name, value in fields.items():
        setattr(user, name, value)
    db_session.commit()
    return user


def test_it_is_for_admins_only(auth_client):
    assert auth_client.post(ENDPOINT).status_code == 403


def test_it_reports_each_platform_in_the_admins_language(auth_client, db_session, monkeypatch):
    _admin(db_session, locale="de", push_token_fcm="fcm-token")
    sent = []
    monkeypatch.setattr(notifications, "send_fcm",
                        lambda token, title, body: sent.append((token, title)) or PushResult.FAILED)

    r = auth_client.post(ENDPOINT)

    assert r.status_code == 200
    assert r.json() == {"android": "failed", "ios": "no_token"}
    assert sent == [("fcm-token", "Test-Benachrichtigung")]


def test_it_drops_a_dead_token(auth_client, db_session, monkeypatch):
    user = _admin(db_session, push_token_apns="apns-token")
    monkeypatch.setattr(notifications, "send_apns", lambda *a: PushResult.UNREGISTERED)

    assert auth_client.post(ENDPOINT).json() == {"android": "no_token", "ios": "unregistered"}

    db_session.refresh(user)
    assert user.push_token_apns is None
