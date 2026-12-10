"""Signing in with Apple or Google.

The token is the only evidence that the person is who the client says, so these tests sign
real tokens with a real key and let the real verification run. Mocking the verification away
would leave the one part that matters untested — and this is the part where a mistake hands
somebody another beekeeper's hives.
"""
import base64
import time

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.config import settings
from app.models import User
from app.utils import social_identity
from tests.conftest import make_supporter

GOOGLE_AUDIENCE = "hivepulse-test.apps.googleusercontent.com"
APPLE_AUDIENCE = "com.hivepulse.app"


def _b64(number: int) -> str:
    raw = number.to_bytes((number.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


@pytest.fixture(scope="module")
def signing():
    """One keypair for the module: generating RSA keys per test would dominate the runtime."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    numbers = key.public_key().public_numbers()
    jwks = {"keys": [{
        "kty": "RSA", "kid": "test-key", "use": "sig", "alg": "RS256",
        "n": _b64(numbers.n), "e": _b64(numbers.e),
    }]}

    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    other_pem = other.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    return pem, jwks, other_pem


@pytest.fixture(autouse=True)
def provider_setup(signing, monkeypatch):
    _, jwks, _ = signing
    monkeypatch.setattr(settings, "google_client_ids", GOOGLE_AUDIENCE)
    monkeypatch.setattr(settings, "apple_client_ids", APPLE_AUDIENCE)
    # Stand in for the provider's key endpoint; everything downstream is the real thing.
    monkeypatch.setattr(social_identity, "_signing_keys", lambda url: jwks)
    yield


def _token(private_pem: str, **overrides) -> str:
    claims = {
        "iss": "https://accounts.google.com",
        "aud": GOOGLE_AUDIENCE,
        "sub": "google-subject-1",
        "email": "imker@example.com",
        "email_verified": True,
        "name": "Ada Imker",
        "exp": int(time.time()) + 600,
        "iat": int(time.time()),
    }
    claims.update(overrides)
    return jwt.encode(claims, private_pem, algorithm="RS256", headers={"kid": "test-key"})


def _sign_in(client, token, provider="google", **extra):
    return client.post("/api/v1/auth/social",
                       json={"provider": provider, "id_token": token, **extra})


# ── The happy path ────────────────────────────────────────────────────────────

def test_a_first_sign_in_creates_the_account(client, signing):
    pem, _, _ = signing
    r = _sign_in(client, _token(pem))

    assert r.status_code == 200
    body = r.json()
    assert body["access_token"] and body["refresh_token"]
    assert body["user"]["email"] == "imker@example.com"
    assert body["user"]["name"] == "Ada Imker"


def test_signing_in_again_returns_the_same_account(client, signing):
    pem, _, _ = signing
    first = _sign_in(client, _token(pem, sub="repeat-1", email="repeat@example.com")).json()
    second = _sign_in(client, _token(pem, sub="repeat-1", email="repeat@example.com")).json()

    # A second account for the same person would silently split their hives in two.
    assert first["user"]["id"] == second["user"]["id"]


def test_the_account_has_no_password_at_all(client, signing, db_session):
    pem, _, _ = signing
    _sign_in(client, _token(pem, sub="nopw-1", email="nopw@example.com"))

    user = db_session.query(User).filter(User.email == "nopw@example.com").one()
    assert user.hashed_password is None
    assert user.google_sub == "nopw-1"


def test_apple_takes_the_name_from_the_request(client, signing):
    pem, _, _ = signing
    token = _token(pem, iss="https://appleid.apple.com", aud=APPLE_AUDIENCE,
                   sub="apple-1", email="apple@example.com", name=None)
    r = _sign_in(client, token, provider="apple", name="Grete Imkerin")

    assert r.status_code == 200
    # Apple sends the name once, outside the token. Without the client passing it on there
    # would be nothing to call this person.
    assert r.json()["user"]["name"] == "Grete Imkerin"


# ── Tokens that must not be accepted ──────────────────────────────────────────

def test_a_token_for_another_app_is_refused(client, signing):
    pem, _, _ = signing
    r = _sign_in(client, _token(pem, aud="some-other-app.apps.googleusercontent.com"))

    # Same provider, same signature, different audience: this is a real token, just not ours.
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_IDENTITY_TOKEN"


def test_a_token_signed_by_somebody_else_is_refused(client, signing):
    _, _, other_pem = signing
    r = _sign_in(client, _token(other_pem))

    assert r.status_code == 401


def test_an_expired_token_is_refused(client, signing):
    pem, _, _ = signing
    r = _sign_in(client, _token(pem, exp=int(time.time()) - 60))

    assert r.status_code == 401


def test_a_token_from_the_wrong_issuer_is_refused(client, signing):
    pem, _, _ = signing
    r = _sign_in(client, _token(pem, iss="https://evil.example.com"))

    assert r.status_code == 401


def test_a_token_naming_a_key_the_provider_does_not_publish_is_refused(client, signing):
    pem, _, _ = signing
    token = jwt.encode({"sub": "x"}, pem, algorithm="RS256", headers={"kid": "retired-key"})

    r = _sign_in(client, token)

    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_IDENTITY_TOKEN"


def test_something_that_is_not_a_token_is_refused(client):
    r = _sign_in(client, "not-a-token")

    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_IDENTITY_TOKEN"


def test_a_provider_clock_running_ahead_does_not_lock_people_out(client, signing):
    pem, _, _ = signing
    r = _sign_in(client, _token(pem, sub="skew-1", email="skew@example.com",
                                iat=int(time.time()) + 120))

    assert r.status_code == 200


def test_the_reason_a_token_failed_is_not_handed_back(client, signing):
    pem, _, _ = signing
    detail = _sign_in(client, _token(pem, aud="wrong")).json()["detail"]

    # Telling a forger which part to fix next is a favour nobody needs.
    assert "aud" not in str(detail).lower()
    assert "signature" not in str(detail).lower()


# ── Claiming an existing account ──────────────────────────────────────────────

def test_a_verified_address_claims_its_existing_account(client, signing, db_session):
    pem, _, _ = signing
    client.post("/api/v1/auth/register", json={
        "email": "existing@example.com", "password": "password123", "name": "Alt",
    })

    r = _sign_in(client, _token(pem, sub="link-1", email="existing@example.com"))

    assert r.status_code == 200
    user = db_session.query(User).filter(User.email == "existing@example.com").one()
    assert user.google_sub == "link-1"
    # The password still works: this links an account, it does not replace it.
    assert user.hashed_password is not None


def test_an_unverified_address_cannot_claim_an_account(client, signing, db_session):
    pem, _, _ = signing
    client.post("/api/v1/auth/register", json={
        "email": "target@example.com", "password": "password123", "name": "Ziel",
    })

    r = _sign_in(client, _token(pem, sub="attacker-1", email="target@example.com",
                                email_verified=False))

    # Anybody who can register an unverified address at a provider would otherwise walk
    # straight into somebody else's hives.
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "EMAIL_NOT_VERIFIED"

    user = db_session.query(User).filter(User.email == "target@example.com").one()
    assert user.google_sub is None


def test_apple_sends_email_verified_as_a_string(client, signing):
    pem, _, _ = signing
    token = _token(pem, iss="https://appleid.apple.com", aud=APPLE_AUDIENCE,
                   sub="apple-string-1", email="string@example.com",
                   email_verified="true")

    assert _sign_in(client, token, provider="apple").status_code == 200


def test_anything_other_than_true_counts_as_unverified(client, signing):
    pem, _, _ = signing
    client.post("/api/v1/auth/register", json={
        "email": "sneaky@example.com", "password": "password123", "name": "Ziel",
    })
    token = _token(pem, sub="sneaky-1", email="sneaky@example.com", email_verified="yes")

    assert _sign_in(client, token).status_code == 401


# ── Not configured ────────────────────────────────────────────────────────────

def test_a_provider_without_client_ids_says_so(client, signing, monkeypatch):
    pem, _, _ = signing
    monkeypatch.setattr(settings, "google_client_ids", "")

    r = _sign_in(client, _token(pem))

    # Not a 401: nothing is wrong with the token, the server simply cannot check it.
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "SOCIAL_SIGN_IN_UNCONFIGURED"


def test_an_account_without_a_password_cannot_be_logged_into(client, signing):
    """The password path must refuse it, not fall over it.

    Verifying against a null hash raises rather than returning False, which would turn a
    wrong guess into a 500 and tell the guesser that this address exists and is special.
    """
    pem, _, _ = signing
    _sign_in(client, _token(pem, sub="pwless-1", email="pwless@example.com"))

    r = client.post("/api/v1/auth/login",
                    json={"email": "pwless@example.com", "password": "anything-at-all"})

    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_CREDENTIALS"


def test_providers_names_the_client_id_a_browser_should_use(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_ids", "web-id,ios-id")
    monkeypatch.setattr(settings, "apple_client_ids", "com.hivepulse.app")

    body = client.get("/api/v1/auth/providers").json()

    # The first is the one a browser uses; the rest are other platforms' audiences.
    assert body["google"]["client_id"] == "web-id"
    assert body["apple"]["client_id"] == "com.hivepulse.app"


def test_an_unconfigured_provider_is_null_so_its_button_stays_hidden(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_ids", "")
    monkeypatch.setattr(settings, "apple_client_ids", "com.hivepulse.app")

    body = client.get("/api/v1/auth/providers").json()

    # Offering a button the server would refuse is worse than offering no button.
    assert body["google"] is None
    assert body["apple"] is not None


def test_providers_needs_no_sign_in_of_its_own(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_ids", "web-id")
    # It is read by the login screen, which by definition has no token yet.
    assert client.get("/api/v1/auth/providers").status_code == 200


# ── An account without a password must not meet a screen that assumes one ─────

def _social_user(client, pem, sub="pw-less-1", email="pwless2@example.com"):
    body = _sign_in(client, _token(pem, sub=sub, email=email)).json()
    return {"Authorization": f"Bearer {body['access_token']}"}


def test_the_user_says_whether_there_is_a_password_to_change(client, signing):
    pem, _, _ = signing
    headers = _social_user(client, pem)

    me = client.get("/api/v1/users/me", headers=headers).json()

    # The clients hide "Change password" from this.
    assert me["has_password"] is False


def test_an_account_with_a_password_says_so(client):
    client.post("/api/v1/auth/register", json={
        "email": "withpw@example.com", "password": "password123", "name": "Mit",
    })
    token = client.post("/api/v1/auth/login", json={
        "email": "withpw@example.com", "password": "password123",
    }).json()["access_token"]

    me = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}).json()

    assert me["has_password"] is True


def test_changing_the_password_of_such_an_account_is_refused_not_a_500(client, signing):
    """Verifying against a missing hash raises, so this used to be a server error that every
    tester who found the Settings screen would have hit."""
    pem, _, _ = signing
    headers = _social_user(client, pem, sub="pw-less-2", email="pwless3@example.com")

    r = client.put("/api/v1/users/me", headers=headers,
                   json={"current_password": "whatever", "password": "newpassword123"})

    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "NO_PASSWORD_SET"


def test_the_refusal_is_in_the_readers_language(client, signing):
    pem, _, _ = signing
    headers = _social_user(client, pem, sub="pw-less-3", email="pwless4@example.com")
    headers["Accept-Language"] = "de"

    r = client.put("/api/v1/users/me", headers=headers,
                   json={"current_password": "x", "password": "newpassword123"})

    assert "Apple oder Google" in r.json()["detail"]["message"]


def test_a_name_can_still_be_changed_without_a_password(client, signing):
    pem, _, _ = signing
    headers = _social_user(client, pem, sub="pw-less-4", email="pwless5@example.com")

    r = client.put("/api/v1/users/me", headers=headers, json={"name": "Neuer Name"})

    # Only the password path is closed, not the profile.
    assert r.status_code == 200
    assert r.json()["name"] == "Neuer Name"


# ── Invitations made before the account existed ───────────────────────────────

def _alice_invites(client, monkeypatch, email):
    from app.routers import shares as shares_router
    monkeypatch.setattr(shares_router, "send_email", lambda *a, **k: None)
    client.post("/api/v1/auth/register", json={
        "email": "alice-owner@example.com", "password": "password123", "name": "Alice",
    })
    token = client.post("/api/v1/auth/login", json={
        "email": "alice-owner@example.com", "password": "password123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    apiary = client.post("/api/v1/apiaries", json={"name": "Garden"}, headers=headers).json()
    # The inviter needs the subscription; the person being invited does not, which is the whole
    # point of these tests (#478).
    make_supporter("alice-owner@example.com")
    r = client.post("/api/v1/shares", json={"email": email, "apiary_id": apiary["id"]}, headers=headers)
    assert r.status_code == 201


def test_an_invitation_sent_before_the_account_existed_is_waiting_after_a_verified_sign_in(
        client, signing, monkeypatch):
    pem, _, _ = signing
    _alice_invites(client, monkeypatch, "newcomer@example.com")

    body = _sign_in(client, _token(pem, sub="newcomer-1", email="newcomer@example.com")).json()

    incoming = client.get("/api/v1/shares/incoming",
                          headers={"Authorization": f"Bearer {body['access_token']}"}).json()
    # Pending, not accepted: nobody joins an apiary without saying yes.
    assert [(i["owner_name"], i["target"]["name"]) for i in incoming] == [("Alice", "Garden")]


def test_an_invitation_for_another_address_stays_unbound(client, signing, monkeypatch):
    pem, _, _ = signing
    _alice_invites(client, monkeypatch, "somebody-else@example.com")

    body = _sign_in(client, _token(pem, sub="newcomer-2", email="newcomer2@example.com")).json()

    incoming = client.get("/api/v1/shares/incoming",
                          headers={"Authorization": f"Bearer {body['access_token']}"}).json()
    assert incoming == []
