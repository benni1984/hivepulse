"""The database move empties its target and freezes production (#849): the guards and the way back."""
import importlib.util
import io
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("move_database", ROOT / "scripts/move_database.py")
move_database = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(move_database)

US = "postgresql://user:pw@ep-old-1.us-east-1.aws.neon.tech/neondb?sslmode=require"
EU = "postgresql://user:pw@ep-new-2.c-3.eu-central-1.aws.neon.tech/neondb?sslmode=require"


def test_pooled_and_direct_change_only_the_host():
    assert move_database.pooled(EU) == EU.replace("ep-new-2.", "ep-new-2-pooler.")
    assert move_database.direct(move_database.pooled(EU)) == EU
    assert move_database.pooled(move_database.pooled(EU)) == move_database.pooled(EU)


def test_the_normal_case_passes_with_a_pooled_live_url():
    move_database.check_urls(US, EU, move_database.pooled(US))


@pytest.mark.parametrize("source, target, live, reason", [
    (US, EU, move_database.pooled(EU), "destroy live data"),
    (US, US.replace("ep-old-1", "ep-other"), US, "not in Frankfurt"),
    (EU, EU.replace("ep-new-2", "ep-other"), EU, "already in Frankfurt"),
    (US.replace("ep-old-1", "ep-stale"), EU, US, "not the database production uses"),
    ("", EU, US, "not a Postgres URL"),
])
def test_a_dangerous_combination_is_refused(source, target, live, reason):
    with pytest.raises(move_database.MoveError, match=reason):
        move_database.check_urls(source, target, live)


def _fake(monkeypatch, fail_at=None):
    calls = []

    def step(name, result=None):
        def run(*args):
            call = name if name not in ("read_only", "variable", "deploy") else f"{name}:{args[-1]}"
            calls.append(call)
            if call == fail_at:
                raise move_database.MoveError(call)
            return result
        return run

    monkeypatch.setattr(move_database, "set_read_only", step("read_only"))
    monkeypatch.setattr(move_database, "writes_are_refused", step("refused", True))
    monkeypatch.setattr(move_database, "copy", step("copy"))
    monkeypatch.setattr(move_database, "fingerprint", step("fingerprint", {}))
    monkeypatch.setattr(move_database, "set_variable", step("variable"))
    monkeypatch.setattr(move_database, "deploy", step("deploy"))
    monkeypatch.setattr(move_database, "check_production", step("check"))
    return calls


def _run():
    move_database.move(US, EU, "env", "ORIGINAL", "new", "old")


def test_a_good_move_leaves_the_old_database_read_only(monkeypatch):
    calls = _fake(monkeypatch)
    _run()
    assert calls[0] == "read_only:True"
    assert calls.index("copy") < calls.index(f"variable:{move_database.pooled(EU)}") < calls.index("deploy:new")
    assert "read_only:False" not in calls


def test_a_failed_copy_only_unfreezes(monkeypatch):
    calls = _fake(monkeypatch, fail_at="copy")
    with pytest.raises(move_database.MoveError):
        _run()
    assert calls == ["read_only:True", "refused", "copy", "read_only:False"]


def test_a_failed_check_restores_the_variable_and_the_old_build(monkeypatch):
    calls = _fake(monkeypatch, fail_at="check")
    with pytest.raises(move_database.MoveError):
        _run()
    assert calls[-3:] == ["variable:ORIGINAL", "deploy:old", "read_only:False"]


def test_the_old_database_stays_frozen_if_the_old_build_cannot_be_deployed(monkeypatch):
    calls = _fake(monkeypatch, fail_at="deploy:old")
    monkeypatch.setattr(move_database, "check_production",
                        lambda: (_ for _ in ()).throw(move_database.MoveError("check")))
    with pytest.raises(move_database.MoveError):
        _run()
    assert "read_only:False" not in calls


def test_the_old_database_takes_writes_again_if_vercel_refuses_every_write(monkeypatch):
    calls = _fake(monkeypatch)

    def refuse(*args):
        raise move_database.MoveError("403")

    monkeypatch.setattr(move_database, "set_variable", refuse)
    with pytest.raises(move_database.MoveError):
        _run()
    assert calls[-1] == "read_only:False"
    assert not [call for call in calls if call.startswith("deploy")]


def test_the_workflow_is_manual_and_keeps_nothing():
    text = (ROOT / ".github/workflows/move-database.yml").read_text(encoding="utf-8")
    triggers = text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert "workflow_dispatch:" in triggers
    assert not any(t in triggers for t in ("push:", "pull_request:", "schedule:", "workflow_run:"))
    assert "upload-artifact" not in text
    assert "group: deploy-production" in text


def test_a_refusal_by_vercel_names_the_reason_without_a_traceback(monkeypatch):
    def refuse(*args, **kwargs):
        body = io.BytesIO(b'{"error": {"code": "forbidden", "message": "Not authorized", "invalidToken": true}}')
        raise urllib.error.HTTPError("https://api.vercel.com", 403, "Forbidden", {}, body)

    monkeypatch.setenv("VERCEL_ORG_ID", "team")
    monkeypatch.setenv("VERCEL_TOKEN", "token")
    monkeypatch.setattr(move_database.urllib.request, "urlopen", refuse)

    with pytest.raises(move_database.MoveError, match="403 forbidden: Not authorized .invalidToken=True."):
        move_database.vercel_api("GET", "/v9/projects/p/env")


def test_a_refused_call_is_tried_again_without_the_team(monkeypatch):
    asked = []

    def answer(request, timeout):
        asked.append(request.full_url)
        if "teamId" in request.full_url:
            raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, io.BytesIO(b"{}"))
        return io.BytesIO(b'{"envs": []}')

    monkeypatch.setenv("VERCEL_ORG_ID", "team")
    monkeypatch.setenv("VERCEL_TOKEN", "token")
    monkeypatch.setattr(move_database.urllib.request, "urlopen", answer)

    assert move_database.vercel_api("GET", "/v10/projects/p/env") == {"envs": []}
    assert len(asked) == 2 and "teamId" not in asked[1]
