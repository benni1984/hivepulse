"""The news editor (#614): drafts stay private, publishing needs all five languages."""

LOCALES = ("en", "de", "fr", "es", "pl")


def _entry(**changes):
    entry = {
        "date": "2026-12-10",
        "tag": "fix",
        "text": {loc: {"title": f"Title {loc}", "body": f"One\n\nTwo {loc}"} for loc in LOCALES},
        "published": True,
    }
    entry.update(changes)
    return entry


def test_a_published_entry_is_public(admin_client):
    created = admin_client.post("/api/v1/admin/news", json=_entry())
    assert created.status_code == 201

    admin_client.headers.pop("Authorization")
    public = admin_client.get("/api/v1/public/news")
    assert public.status_code == 200
    [entry] = public.json()
    assert entry["date"] == "2026-12-10"
    assert entry["text"]["pl"] == {"title": "Title pl", "body": "One\n\nTwo pl"}
    assert "published" not in entry


def test_an_entry_is_ordinary_until_marked_important(admin_client):
    admin_client.post("/api/v1/admin/news", json=_entry())
    admin_client.post("/api/v1/admin/news", json=_entry(date="2026-12-11", important=True))

    admin_client.headers.pop("Authorization")
    newest, older = admin_client.get("/api/v1/public/news").json()
    assert newest["important"] is True
    assert older["important"] is False


def test_the_draft_token_cannot_mark_an_entry_important(client, monkeypatch):
    _with_token(monkeypatch)
    body = {**_draft(), "important": True}
    response = client.post("/api/v1/admin/news/draft", json=body, headers={"X-News-Token": TOKEN})
    assert response.status_code == 422


def test_a_draft_may_be_incomplete_and_is_not_public(admin_client):
    draft = _entry(published=False, text={"de": {"title": "Entwurf", "body": ""}})
    assert admin_client.post("/api/v1/admin/news", json=draft).status_code == 201

    assert admin_client.get("/api/v1/public/news").json() == []
    [entry] = admin_client.get("/api/v1/admin/news").json()
    assert entry["published"] is False
    assert entry["text"]["en"] == {"title": "", "body": ""}


def test_publishing_needs_every_language(admin_client):
    entry = _entry()
    entry["text"]["fr"]["body"] = "   "
    response = admin_client.post("/api/v1/admin/news", json=entry)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "NEWS_INCOMPLETE"
    assert admin_client.get("/api/v1/admin/news").json() == []


def test_an_entry_can_be_corrected_unpublished_and_deleted(admin_client):
    news_id = admin_client.post("/api/v1/admin/news", json=_entry()).json()["id"]

    changed = _entry()
    changed["text"]["de"]["title"] = "Berichtigt"
    assert admin_client.put(f"/api/v1/admin/news/{news_id}", json=changed).status_code == 200
    assert admin_client.get("/api/v1/public/news").json()[0]["text"]["de"]["title"] == "Berichtigt"

    assert admin_client.put(f"/api/v1/admin/news/{news_id}", json=_entry(published=False)).status_code == 200
    assert admin_client.get("/api/v1/public/news").json() == []

    assert admin_client.delete(f"/api/v1/admin/news/{news_id}").status_code == 204
    assert admin_client.get("/api/v1/admin/news").json() == []
    assert admin_client.delete(f"/api/v1/admin/news/{news_id}").status_code == 404


def test_the_newest_date_comes_first(admin_client):
    admin_client.post("/api/v1/admin/news", json=_entry(date="2026-11-01"))
    admin_client.post("/api/v1/admin/news", json=_entry(date="2026-12-10"))
    assert [e["date"] for e in admin_client.get("/api/v1/public/news").json()] == ["2026-12-10", "2026-11-01"]


def test_an_unknown_tag_is_refused(admin_client):
    assert admin_client.post("/api/v1/admin/news", json=_entry(tag="gossip")).status_code == 422


def test_only_an_admin_may_write(auth_client):
    assert auth_client.get("/api/v1/admin/news").status_code == 403
    assert auth_client.post("/api/v1/admin/news", json=_entry()).status_code == 403
    assert auth_client.put("/api/v1/admin/news/x", json=_entry()).status_code == 403
    assert auth_client.delete("/api/v1/admin/news/x").status_code == 403


# --- the draft token --------------------------------------------------------------------------

TOKEN = "t" * 40


def _draft():
    entry = _entry()
    del entry["published"]
    return entry


def _with_token(monkeypatch, value=TOKEN):
    from app.config import settings

    monkeypatch.setattr(settings, "news_draft_token", value)


def test_the_draft_endpoint_is_off_until_a_token_is_configured(client):
    response = client.post("/api/v1/admin/news/draft", json=_draft(), headers={"X-News-Token": TOKEN})
    assert response.status_code == 403


def test_a_wrong_or_missing_token_is_refused_alike(client, monkeypatch):
    _with_token(monkeypatch)
    wrong = client.post("/api/v1/admin/news/draft", json=_draft(), headers={"X-News-Token": "x" * 40})
    missing = client.post("/api/v1/admin/news/draft", json=_draft())
    assert wrong.status_code == missing.status_code == 403
    assert wrong.json() == missing.json()


def test_a_short_token_never_switches_the_endpoint_on(client, monkeypatch):
    _with_token(monkeypatch, "short")
    response = client.post("/api/v1/admin/news/draft", json=_draft(), headers={"X-News-Token": "short"})
    assert response.status_code == 403


def test_the_token_files_a_draft_that_is_not_public(client, admin_client, monkeypatch):
    _with_token(monkeypatch)
    created = client.post("/api/v1/admin/news/draft", json=_draft(), headers={"X-News-Token": TOKEN})
    assert created.status_code == 201
    assert created.json()["published"] is False

    assert client.get("/api/v1/public/news").json() == []
    [entry] = admin_client.get("/api/v1/admin/news").json()
    assert entry["id"] == created.json()["id"]
    assert entry["published"] is False


def test_the_token_cannot_publish(client, monkeypatch):
    _with_token(monkeypatch)
    publishing = _draft() | {"published": True}
    response = client.post("/api/v1/admin/news/draft", json=publishing, headers={"X-News-Token": TOKEN})
    assert response.status_code == 422
    assert client.get("/api/v1/public/news").json() == []


def test_the_token_opens_nothing_else(client, monkeypatch):
    _with_token(monkeypatch)
    headers = {"X-News-Token": TOKEN}
    assert client.get("/api/v1/admin/news", headers=headers).status_code in (401, 403)
    assert client.post("/api/v1/admin/news", json=_entry(), headers=headers).status_code in (401, 403)
    assert client.delete("/api/v1/admin/news/anything", headers=headers).status_code in (401, 403)
