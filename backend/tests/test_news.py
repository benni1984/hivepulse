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
