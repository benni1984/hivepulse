def test_register(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "a@b.com", "password": "password1", "name": "Alice", "locale": "en"
    })
    assert r.status_code == 201
    data = r.json()
    assert "access_token" in data
    assert data["user"]["email"] == "a@b.com"


def test_register_duplicate(client):
    payload = {"email": "a@b.com", "password": "password1", "name": "Alice", "locale": "en"}
    client.post("/api/v1/auth/register", json=payload)
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_login(client):
    client.post("/api/v1/auth/register", json={
        "email": "a@b.com", "password": "password1", "name": "Alice", "locale": "en"
    })
    r = client.post("/api/v1/auth/login", json={"email": "a@b.com", "password": "password1"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_wrong_password(client):
    client.post("/api/v1/auth/register", json={
        "email": "a@b.com", "password": "password1", "name": "Alice", "locale": "en"
    })
    r = client.post("/api/v1/auth/login", json={"email": "a@b.com", "password": "wrong"})
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_CREDENTIALS"


def test_refresh(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "a@b.com", "password": "password1", "name": "Alice", "locale": "en"
    })
    refresh_token = r.json()["refresh_token"]
    r2 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert r2.status_code == 200
    assert "access_token" in r2.json()


def test_register_pl_locale(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "pl_user@example.com", "password": "password1", "name": "Użytkownik", "locale": "pl"
    })
    assert r.status_code == 201
    assert r.json()["user"]["locale"] == "pl"


def test_register_refuses_a_language_that_is_not_offered(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "it_user@example.com", "password": "password1", "name": "Utente", "locale": "it"
    })
    assert r.status_code == 422


def test_register_es_locale(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "es_user@example.com", "password": "password1", "name": "Usuario", "locale": "es"
    })
    assert r.status_code == 201
    assert r.json()["user"]["locale"] == "es"


def test_ci_setup_creates_admin(client, monkeypatch):
    monkeypatch.setattr("app.routers.auth.settings.ci_setup_token", "testtoken")
    r = client.post("/api/v1/auth/ci-setup", json={
        "email": "ci@example.com", "password": "password123", "token": "testtoken",
    })
    assert r.status_code == 204
    # Should be able to log in
    r2 = client.post("/api/v1/auth/login", json={"email": "ci@example.com", "password": "password123"})
    assert r2.status_code == 200
    assert r2.json()["user"]["is_admin"] is True


def test_ci_setup_updates_existing_user(client, monkeypatch):
    client.post("/api/v1/auth/register", json={
        "email": "ci@example.com", "password": "oldpassword1", "name": "Old", "locale": "en"
    })
    monkeypatch.setattr("app.routers.auth.settings.ci_setup_token", "testtoken")
    r = client.post("/api/v1/auth/ci-setup", json={
        "email": "ci@example.com", "password": "newpassword1", "token": "testtoken",
    })
    assert r.status_code == 204
    r2 = client.post("/api/v1/auth/login", json={"email": "ci@example.com", "password": "newpassword1"})
    assert r2.status_code == 200
    assert r2.json()["user"]["is_admin"] is True


def test_ci_setup_wrong_token(client, monkeypatch):
    monkeypatch.setattr("app.routers.auth.settings.ci_setup_token", "correcttoken")
    r = client.post("/api/v1/auth/ci-setup", json={
        "email": "ci@example.com", "password": "password123", "token": "wrongtoken",
    })
    assert r.status_code == 403


def test_ci_setup_no_token_configured(client):
    # When CI_SETUP_TOKEN is not set, endpoint always returns 403
    r = client.post("/api/v1/auth/ci-setup", json={
        "email": "ci@example.com", "password": "password123", "token": "",
    })
    assert r.status_code == 403


def test_ci_setup_disabled_in_production(client, monkeypatch):
    # Even with a correct token, ci-setup must be a no-op in production —
    # it exists only to let CI provision a demo/admin account on staging.
    monkeypatch.setattr("app.routers.auth.settings.environment", "production")
    monkeypatch.setattr("app.routers.auth.settings.ci_setup_token", "correcttoken")
    r = client.post("/api/v1/auth/ci-setup", json={
        "email": "ci@example.com", "password": "password123", "token": "correcttoken",
    })
    assert r.status_code == 404


def test_login_unknown_email_returns_generic_error(client):
    # Must behave identically to a known-email/wrong-password attempt —
    # no user enumeration via a different status code or message.
    r = client.post("/api/v1/auth/login", json={
        "email": "nobody@example.com", "password": "whatever123",
    })
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_CREDENTIALS"


def test_login_rate_limited_after_threshold(client):
    for _ in range(10):
        r = client.post("/api/v1/auth/login", json={
            "email": "nobody@example.com", "password": "wrong",
        })
        assert r.status_code == 401
    r = client.post("/api/v1/auth/login", json={
        "email": "nobody@example.com", "password": "wrong",
    })
    assert r.status_code == 429


def test_register_rate_limited_after_threshold(client):
    payload = {"email": "a@b.com", "password": "password1", "name": "Alice", "locale": "en"}
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201
    for _ in range(9):
        r = client.post("/api/v1/auth/register", json=payload)
        assert r.status_code == 409  # duplicate email — but still consumes the rate-limit budget
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 429


def test_forgot_password_rate_limited_after_threshold(client):
    for _ in range(5):
        r = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
        assert r.status_code == 204
    r = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert r.status_code == 429


def test_expired_access_token_returns_token_expired_code(client):
    from datetime import datetime, timedelta, timezone
    import jwt

    data = _register(client)
    user_id = data["user"]["id"]
    expired_token = jwt.encode(
        {"sub": user_id, "type": "access", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        "dev-secret-change-me",
        algorithm="HS256",
    )
    r = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "TOKEN_EXPIRED"


# Signed by python-jose 3.5.0, which this backend used before PyJWT: {"sub": ..., "type":
# "access", "exp": 2100-01-01} with the development secret.
_JOSE_TOKEN = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJzdWIiOiIxMTExMTExMS0yMjIyLTMzMzMtNDQ0NC01NTU1NTU1NTU1NTUiLCJ0eXBlIjoiYWNjZXNzIiwiZXhwIjo0MTAyNDQ0ODAwfQ."
    "r2PSRCIG58NtzTU0FPHm6hTtBMRLAQxOM7QIEMLF-Zk"
)


def test_a_token_issued_before_the_library_change_still_verifies(client):
    # Nobody should be signed out by a dependency swap. The user it names does not exist, so
    # getting as far as "no such user" proves signature and claims were accepted.
    r = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {_JOSE_TOKEN}"})

    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "USER_NOT_FOUND"


def test_an_unsigned_token_is_refused(client):
    import jwt

    unsigned = jwt.encode({"sub": _register(client)["user"]["id"], "type": "access"}, None, algorithm="none")
    r = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {unsigned}"})

    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "TOKEN_INVALID"


def test_logout(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "a@b.com", "password": "password1", "name": "Alice", "locale": "en"
    })
    refresh_token = r.json()["refresh_token"]
    r2 = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert r2.status_code == 204
    r3 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert r3.status_code == 401


# ---------------------------------------------------------------------------
# Password reset
# ---------------------------------------------------------------------------

def _register(client, email="user@example.com", password="password1"):
    r = client.post("/api/v1/auth/register", json={
        "email": email, "password": password, "name": "User", "locale": "en"
    })
    assert r.status_code == 201
    return r.json()


def test_forgot_password_returns_204_for_known_email(client):
    _register(client)
    r = client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    assert r.status_code == 204


def test_forgot_password_returns_204_for_unknown_email(client):
    # Must not reveal whether the email exists
    r = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert r.status_code == 204


def test_reset_password_with_valid_token(client, db_session):
    from app.models import PasswordResetToken
    from datetime import datetime, timedelta, timezone
    _register(client)
    client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    prt = db_session.query(PasswordResetToken).first()
    assert prt is not None

    r = client.post("/api/v1/auth/reset-password", json={
        "token": prt.token, "new_password": "newpassword1"
    })
    assert r.status_code == 204

    # Can now log in with new password
    r2 = client.post("/api/v1/auth/login", json={
        "email": "user@example.com", "password": "newpassword1"
    })
    assert r2.status_code == 200


def test_reset_password_old_password_no_longer_works(client, db_session):
    from app.models import PasswordResetToken
    _register(client)
    client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    prt = db_session.query(PasswordResetToken).first()

    client.post("/api/v1/auth/reset-password", json={
        "token": prt.token, "new_password": "newpassword1"
    })
    r = client.post("/api/v1/auth/login", json={
        "email": "user@example.com", "password": "password1"
    })
    assert r.status_code == 401


def test_reset_password_token_can_only_be_used_once(client, db_session):
    from app.models import PasswordResetToken
    _register(client)
    client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    prt = db_session.query(PasswordResetToken).first()

    client.post("/api/v1/auth/reset-password", json={
        "token": prt.token, "new_password": "newpassword1"
    })
    r = client.post("/api/v1/auth/reset-password", json={
        "token": prt.token, "new_password": "anotherpass1"
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "RESET_TOKEN_INVALID"


def test_reset_password_expired_token(client, db_session):
    from app.models import PasswordResetToken
    from datetime import datetime, timedelta, timezone
    _register(client)
    client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    prt = db_session.query(PasswordResetToken).first()
    prt.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()

    r = client.post("/api/v1/auth/reset-password", json={
        "token": prt.token, "new_password": "newpassword1"
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "RESET_TOKEN_INVALID"


def test_reset_password_invalid_token(client):
    r = client.post("/api/v1/auth/reset-password", json={
        "token": "totally-fake-token", "new_password": "newpassword1"
    })
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "RESET_TOKEN_INVALID"


def test_reset_password_too_short(client, db_session):
    from app.models import PasswordResetToken
    _register(client)
    client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    prt = db_session.query(PasswordResetToken).first()

    r = client.post("/api/v1/auth/reset-password", json={
        "token": prt.token, "new_password": "short"
    })
    assert r.status_code == 422


def test_reset_password_revokes_existing_sessions(client, db_session):
    from app.models import PasswordResetToken, RefreshToken
    data = _register(client)
    old_refresh = data["refresh_token"]

    client.post("/api/v1/auth/forgot-password", json={"email": "user@example.com"})
    prt = db_session.query(PasswordResetToken).first()

    client.post("/api/v1/auth/reset-password", json={
        "token": prt.token, "new_password": "newpassword1"
    })

    # Old refresh token must be revoked
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert r.status_code == 401


def test_forgot_password_is_capped_per_address_even_from_new_ips(client):
    """The per-IP limit is blind to the case that actually fills a mailbox.

    Each of these comes from a different address, so the per-IP counter never reaches its
    threshold — only the per-address one does.
    """
    target = {"email": "target@example.com"}
    for i in range(5):
        r = client.post("/api/v1/auth/forgot-password", json=target,
                        headers={"X-Forwarded-For": f"203.0.113.{i}"})
        assert r.status_code == 204, f"request {i} from a fresh IP should pass the IP limit"

    r = client.post("/api/v1/auth/forgot-password", json=target,
                    headers={"X-Forwarded-For": "203.0.113.200"})
    assert r.status_code == 429


def test_the_address_cap_does_not_block_everybody_else(client):
    target = {"email": "victim@example.com"}
    for i in range(5):
        client.post("/api/v1/auth/forgot-password", json=target,
                    headers={"X-Forwarded-For": f"198.51.100.{i}"})

    # Somebody else's reset must still go through from an address that has barely been used.
    r = client.post("/api/v1/auth/forgot-password", json={"email": "bystander@example.com"},
                    headers={"X-Forwarded-For": "198.51.100.1"})
    assert r.status_code == 204


def test_the_address_cap_is_not_fooled_by_capitalisation(client):
    """Email addresses are not case sensitive in practice, and neither is this cap."""
    for i in range(5):
        client.post("/api/v1/auth/forgot-password", json={"email": "mixed@example.com"},
                    headers={"X-Forwarded-For": f"192.0.2.{i}"})

    r = client.post("/api/v1/auth/forgot-password", json={"email": "MiXeD@Example.COM"},
                    headers={"X-Forwarded-For": "192.0.2.77"})
    assert r.status_code == 429


# ---------------------------------------------------------------------------
# A missing Authorization header is an authentication failure, not a validation
# error (#482). It used to come out of FastAPI's request validation as 422 with
# pydantic's list of errors, which a client refreshing its token on 401 would
# sail straight past.
# ---------------------------------------------------------------------------

#: Endpoints behind each of the three auth dependencies in app/deps.py.
_PROTECTED = [
    "/api/v1/users/me",            # get_current_user
    "/api/v1/users/me/reminder",   # get_current_user
    "/api/v1/admin/ping",          # get_current_admin
    "/api/v1/stats/community-heatmap",  # get_current_supporter
]


def _assert_unauthorized_body(response):
    """401 with the project's error body: an object with a code and a sentence."""
    assert response.status_code == 401, response.text
    detail = response.json()["detail"]
    assert isinstance(detail, dict), f"expected the project's error object, got {detail!r}"
    assert detail["code"] == "TOKEN_INVALID"
    assert detail["message"] == "Could not validate credentials."


def test_missing_authorization_header_returns_401(client):
    for path in _PROTECTED:
        _assert_unauthorized_body(client.get(path))


def test_invalid_authorization_header_returns_401(client):
    for path in _PROTECTED:
        _assert_unauthorized_body(client.get(path, headers={"Authorization": "Bearer nonsense"}))


def test_missing_and_invalid_header_answer_the_same(client):
    """The two have to be indistinguishable to a client, body shape included."""
    for path in _PROTECTED:
        missing = client.get(path)
        invalid = client.get(path, headers={"Authorization": "Bearer nonsense"})
        assert missing.status_code == invalid.status_code == 401
        assert missing.json() == invalid.json()


def test_header_without_bearer_prefix_returns_401(client):
    _assert_unauthorized_body(client.get("/api/v1/users/me", headers={"Authorization": "nonsense"}))
    _assert_unauthorized_body(client.get("/api/v1/users/me", headers={"Authorization": ""}))


def test_missing_header_401_is_translated(client):
    """Same route through app.i18n as every other error body."""
    r = client.get("/api/v1/users/me", headers={"Accept-Language": "de"})
    assert r.status_code == 401
    assert r.json()["detail"] == {
        "code": "TOKEN_INVALID",
        "message": "Anmeldeinformationen konnten nicht überprüft werden.",
    }


def test_a_valid_token_still_gets_through(client):
    """The header is optional to FastAPI now, so prove it is still read."""
    data = _register(client, email="still-works@example.com")
    r = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert r.status_code == 200
    assert r.json()["email"] == "still-works@example.com"
