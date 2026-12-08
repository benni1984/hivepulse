"""The two checkout switches, on the one page that can show a half-configured deployment.

Selling on the website needs two things that live in two places: `WEB_CHECKOUT_ENABLED` on this
server, and the public SDK key in the *website's build*. Only the first is visible from here.
Either one missing shows a visitor the same sentence — "cannot be bought here yet" — which is
the truth for them and useless for us, because it does not say which half is missing.

That is how production came to have the flag unset, no public key, and an approved Paddle
domain at the same time, with nothing anywhere saying so. These tests cover this server's half:
the flag is reported as the process received it, and it is not public.

The pairing of flag and key is the admin page's job, because the key is a browser build value
this server never sees: `webCheckoutNotice` in `lib/adminHealthNotices.ts`.
"""
import pytest


@pytest.fixture(autouse=True)
def both_switches_off(monkeypatch):
    """The defaults, which are off — a deployment that was never told to sell does not."""
    from app.config import settings
    monkeypatch.setattr(settings, "web_checkout_enabled", False)
    monkeypatch.setattr(settings, "store_checkout_enabled", False)


class TestTheFlagsReachTheAdminPage:

    def test_both_are_reported_as_the_process_received_them(self, admin_client, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "web_checkout_enabled", True)
        monkeypatch.setattr(settings, "store_checkout_enabled", True)

        body = admin_client.get("/api/v1/admin/health/configuration").json()

        assert body["web_checkout_enabled"] is True
        assert body["store_checkout_enabled"] is True

    def test_an_untold_deployment_reports_both_off(self, admin_client):
        """Not an absence — the whole point of the default is that silence means closed (#530).

        The field is present and False rather than missing, so the page can tell "switched off"
        from "this server is too old to say", and does not read a missing key as permission.
        """
        body = admin_client.get("/api/v1/admin/health/configuration").json()

        assert body["web_checkout_enabled"] is False
        assert body["store_checkout_enabled"] is False

    def test_the_two_switches_are_independent(self, admin_client, monkeypatch):
        """The website and the apps go live on different days, because Paddle approves a domain
        and Apple and Google approve products on three different schedules. One flag for both
        would start selling through a store that has nothing to sell."""
        from app.config import settings
        monkeypatch.setattr(settings, "web_checkout_enabled", True)

        body = admin_client.get("/api/v1/admin/health/configuration").json()

        assert body["web_checkout_enabled"] is True
        assert body["store_checkout_enabled"] is False

    def test_it_is_not_public(self, auth_client):
        """Admin-only, like every other field on this endpoint."""
        assert auth_client.get("/api/v1/admin/health/configuration").status_code == 403
