"""Ids made by the app, edits on an outdated copy, and the snapshot the apps keep a copy of (#867)."""
import uuid

import pytest

from app.models import User
from tests.conftest import TestingSession, make_supporter

API = "/api/v1"


def _id() -> str:
    return str(uuid.uuid4())


def _login(client, email: str) -> dict:
    client.post(f"{API}/auth/register", json={
        "email": email, "password": "password123", "name": email.split("@")[0], "locale": "en"})
    token = client.post(f"{API}/auth/login", json={
        "email": email, "password": "password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def owner(client):
    headers = _login(client, "owner@example.com")
    make_supporter("owner@example.com")
    return headers


@pytest.fixture
def other(client):
    return _login(client, "other@example.com")


def _post(client, who, path, body, expect=201):
    resp = client.post(f"{API}{path}", json=body, headers=who)
    assert resp.status_code == expect, resp.text
    return resp.json()


def _apiary(client, who, **extra):
    return _post(client, who, "/apiaries", {"name": "Meadow", **extra})


def _hive(client, who, apiary_id, **extra):
    return _post(client, who, f"/apiaries/{apiary_id}/hives", {"name": "One", **extra})


def _inspection(client, who, hive_id, **extra):
    return _post(client, who, f"/hives/{hive_id}/inspections", {"date": "2026-05-01", **extra})


def _treatment(client, who, **target):
    return _post(client, who, "/treatments", {"product": "Oxalic", "due_on": "2026-12-01", **target})


def _field(client, who, path="/field-definitions", **extra):
    return _post(client, who, path, {"target": "inspection", "name": "Note", "type": "text", **extra})


def _share(client, owner, guest, email, **target):
    share = _post(client, owner, "/shares", {"email": email, **target})
    assert client.post(f"{API}/shares/{share['id']}/accept", headers=guest).status_code == 204
    return share


def _snapshot(client, who, **params):
    resp = client.get(f"{API}/sync/snapshot", headers=who, params=params)
    assert resp.status_code == 200, resp.text
    return resp.json()


# -- client ids -----------------------------------------------------------------------------


def test_a_repeated_create_returns_the_stored_object(client, owner):
    ids = {name: _id() for name in ("apiary", "hive", "inspection", "treatment", "field")}
    calls = [
        ("/apiaries", {"id": ids["apiary"], "name": "Meadow"}),
        (f"/apiaries/{ids['apiary']}/hives", {"id": ids["hive"], "name": "One"}),
        (f"/hives/{ids['hive']}/inspections", {"id": ids["inspection"], "date": "2026-05-01"}),
        ("/treatments", {"id": ids["treatment"], "hive_id": ids["hive"], "product": "Oxalic",
                         "due_on": "2026-12-01"}),
        (f"/apiaries/{ids['apiary']}/field-definitions",
         {"id": ids["field"], "target": "hive", "name": "Frame", "type": "text"}),
    ]
    for path, body in calls:
        first = _post(client, owner, path, body)
        second = _post(client, owner, path, body, expect=200)
        assert (first["id"], second["id"]) == (body["id"], body["id"]), path

    snapshot = _snapshot(client, owner)
    for part in ("apiaries", "hives", "inspections", "treatments", "field_definitions"):
        assert len(snapshot[part]) == 1, part


def test_somebody_elses_id_is_refused_without_showing_the_object(client, owner, other):
    apiary = _apiary(client, owner, id=_id(), address="Secret lane 1")
    resp = client.post(f"{API}/apiaries", json={"id": apiary["id"], "name": "Mine"}, headers=other)

    assert resp.status_code == 409
    assert resp.json()["detail"]["code"] == "ID_ALREADY_USED"
    assert "Secret" not in resp.text


def test_an_id_under_another_parent_is_refused(client, owner):
    first, second = _apiary(client, owner), _apiary(client, owner)
    hive = _hive(client, owner, first["id"], id=_id())
    resp = client.post(f"{API}/apiaries/{second['id']}/hives",
                       json={"id": hive["id"], "name": "One"}, headers=owner)
    assert resp.status_code == 409


def test_a_repeat_of_the_last_free_hive_is_not_refused(client, other):
    apiary = _apiary(client, other)
    for _ in range(9):
        _hive(client, other, apiary["id"])
    last = _hive(client, other, apiary["id"], id=_id())

    _post(client, other, f"/apiaries/{apiary['id']}/hives", {"id": last["id"], "name": "One"}, expect=200)


def test_attaching_a_sticker_can_be_repeated(client, owner):
    apiary = _apiary(client, owner)
    token = _post(client, owner, "/qr-batches", {"count": 1})["tokens"][0]["token"]
    body = {"id": _id(), "qr_token": token, "apiary_id": apiary["id"], "name": "Sticker"}

    _post(client, owner, "/hives/initialize", body)
    again = _post(client, owner, "/hives/initialize", body, expect=200)

    assert again["qr_token"] == token


def test_a_repeated_move_does_not_move_or_create_twice(client, owner):
    apiary = _apiary(client, owner)
    hive = _hive(client, owner, apiary["id"])
    body = {"id": _id(), "hive_ids": [hive["id"]], "new_apiary": {"id": _id(), "name": "Forest"}}

    first = _post(client, owner, "/hives/move", body)
    second = _post(client, owner, "/hives/move", body, expect=200)

    assert second["apiary"]["id"] == first["apiary"]["id"] == body["new_apiary"]["id"]
    assert [m["id"] for m in second["moves"]] == [m["id"] for m in first["moves"]]
    assert len(_snapshot(client, owner)["apiaries"]) == 2


# -- versions -------------------------------------------------------------------------------


def _editable(client, owner):
    """One of each object that can be edited: (path, object, field, first value, second value)."""
    apiary = _apiary(client, owner)
    hive = _hive(client, owner, apiary["id"])
    return [
        (f"/apiaries/{apiary['id']}", apiary, "name", "A", "B"),
        (f"/hives/{hive['id']}", hive, "name", "A", "B"),
        ("/inspections/{id}", _inspection(client, owner, hive["id"]), "notes", "A", "B"),
        ("/treatments/{id}", _treatment(client, owner, hive_id=hive["id"]), "note", "A", "B"),
        ("/field-definitions/{id}", _field(client, owner), "name", "A", "B"),
    ]


def test_every_edit_raises_the_version_and_an_outdated_one_is_refused(client, owner):
    for path, obj, field, mine, theirs in _editable(client, owner):
        url = API + path.format(id=obj["id"])
        # A new apiary may already have been written twice; what counts is that it goes up.
        start = obj["version"]

        saved = client.put(url, json={field: theirs, "base_version": start}, headers=owner)
        assert saved.status_code == 200, (path, saved.text)
        assert saved.json()["version"] == start + 1, path

        refused = client.put(url, json={field: mine, "base_version": start}, headers=owner)
        assert refused.status_code == 409, (path, refused.text)
        detail = refused.json()["detail"]
        assert detail["code"] == "VERSION_CONFLICT", path
        assert detail["current"][field] == theirs, path
        assert detail["current"]["version"] == start + 1, path


def test_a_resend_of_a_stored_edit_is_no_conflict(client, owner):
    for path, obj, field, value, _ in _editable(client, owner):
        url = API + path.format(id=obj["id"])
        body = {field: value, "base_version": obj["version"]}
        first = client.put(url, json=body, headers=owner)
        second = client.put(url, json=body, headers=owner)

        assert second.status_code == 200, (path, second.text)
        assert second.json()["version"] == first.json()["version"], path


def test_an_edit_without_base_version_works_as_before(client, owner):
    for path, obj, field, value, later in _editable(client, owner):
        url = API + path.format(id=obj["id"])
        client.put(url, json={field: value}, headers=owner)
        resp = client.put(url, json={field: later}, headers=owner)
        assert resp.status_code == 200 and resp.json()[field] == later, path


def test_an_inspection_does_not_change_the_version_of_its_hive(client, owner):
    hive = _hive(client, owner, _apiary(client, owner)["id"])
    _inspection(client, owner, hive["id"])
    assert client.get(f"{API}/hives/{hive['id']}", headers=owner).json()["version"] == 1


def test_marking_a_done_treatment_done_again_changes_nothing(client, owner):
    apiary = _apiary(client, owner)
    _hive(client, owner, apiary["id"])
    treatment = _treatment(client, owner, apiary_id=apiary["id"])
    url = f"{API}/treatments/{treatment['id']}/done"
    first = client.post(url, json={"done_on": "2026-05-01"}, headers=owner).json()
    _hive(client, owner, apiary["id"])

    again = client.post(url, json={"done_on": "2026-05-01"}, headers=owner).json()

    assert again["hive_count_treated"] == first["hive_count_treated"] == 1
    assert again["version"] == first["version"]


# -- snapshot -------------------------------------------------------------------------------


def _fill(client, owner):
    apiary = _apiary(client, owner)
    hives = [_hive(client, owner, apiary["id"]) for _ in range(3)]
    for hive in hives:
        _inspection(client, owner, hive["id"])
        _inspection(client, owner, hive["id"])
    _treatment(client, owner, apiary_id=apiary["id"])
    _field(client, owner)
    _post(client, owner, "/hives/move",
          {"hive_ids": [hives[2]["id"]], "new_apiary": {"name": "Forest"}})
    _post(client, owner, "/qr-batches", {"count": 2})
    return apiary, hives


PARTS = ("apiaries", "hives", "inspections", "treatments", "field_definitions", "moves", "qr_tokens")


def test_the_snapshot_holds_everything_once_whatever_the_page_size(client, owner):
    _fill(client, owner)
    whole = _snapshot(client, owner)
    assert whole["next_cursor"] is None
    assert [len(whole[p]) for p in PARTS] == [2, 3, 6, 1, 1, 1, 2]

    for limit in (1, 2, 3, 7):
        collected = {p: [] for p in PARTS}
        params = {"limit": limit}
        for _ in range(40):
            page = _snapshot(client, owner, **params)
            assert sum(len(page[p]) for p in PARTS) <= limit
            for p in PARTS:
                collected[p] += page[p]
            if not page["next_cursor"]:
                break
            params["cursor"] = page["next_cursor"]
        assert collected == {p: whole[p] for p in PARTS}, limit


def test_the_snapshot_shows_a_stranger_nothing(client, owner, other):
    _fill(client, owner)
    snapshot = _snapshot(client, other)
    assert all(snapshot[p] == [] for p in PARTS)


def test_a_single_shared_hive_brings_only_what_belongs_to_it(client, owner, other):
    apiary, hives = _fill(client, owner)
    share = _share(client, owner, other, "other@example.com", hive_id=hives[0]["id"])

    snapshot = _snapshot(client, other)

    assert [h["id"] for h in snapshot["hives"]] == [hives[0]["id"]]
    assert [a["access"] for a in snapshot["apiaries"]] == ["partial"]
    assert len(snapshot["inspections"]) == 2
    # The plan for the whole stand, the owner's personal fields and stickers stay the owner's.
    assert snapshot["treatments"] == snapshot["field_definitions"] == snapshot["qr_tokens"] == []

    assert client.delete(f"{API}/shares/{share['id']}", headers=owner).status_code == 204
    assert all(_snapshot(client, other)[p] == [] for p in PARTS)


def test_a_cursor_the_server_did_not_make_is_refused(client, owner):
    for cursor in ("nonsense", "bm9wZTox"):
        resp = client.get(f"{API}/sync/snapshot", headers=owner, params={"cursor": cursor})
        assert resp.status_code == 422, cursor
        assert resp.json()["detail"]["code"] == "INVALID_CURSOR"


def test_the_snapshot_needs_a_sign_in(client):
    assert client.get(f"{API}/sync/snapshot").status_code in (401, 403)
