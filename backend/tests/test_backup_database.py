"""The nightly database backup (#889): it refuses a half set-up, proves the dump restores before
storing it, stores only the encrypted file and never deletes the last good ones."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("backup_database", ROOT / "scripts/backup_database.py")
backup = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(backup)

WORKFLOW = (ROOT / ".github/workflows/backup-database.yml").read_text(encoding="utf-8")
NOW = datetime(2027, 3, 1, tzinfo=timezone.utc)
SETTINGS = {"BACKUP_DATABASE_URL": "postgresql://u:p@ep-x-pooler.eu-central-1.aws.neon.tech/db",
            "BACKUP_BLOB_TOKEN": "t", "BACKUP_AGE_RECIPIENT": "age1abc"}


def blob(days_old):
    return {"url": str(days_old), "uploadedAt": (NOW - timedelta(days=days_old)).isoformat().replace("+00:00", "Z")}


def test_a_missing_setting_is_an_error_not_a_green_run():
    with pytest.raises(backup.BackupError, match="BACKUP_BLOB_TOKEN"):
        backup.check_settings({**SETTINGS, "BACKUP_BLOB_TOKEN": ""})


def test_a_private_key_is_refused():
    with pytest.raises(backup.BackupError, match="public"):
        backup.check_settings({**SETTINGS, "BACKUP_AGE_RECIPIENT": "AGE-SECRET-KEY-1XYZ"})


def test_the_dump_does_not_go_through_the_pooler():
    assert "@ep-x.eu-central-1" in backup.dump_url(SETTINGS["BACKUP_DATABASE_URL"])


def test_old_backups_go_after_thirty_days():
    assert backup.expired([blob(n) for n in range(0, 40)], NOW) == [str(n) for n in range(31, 40)]


def test_the_newest_seven_stay_however_old_they_are():
    assert backup.expired([blob(n) for n in range(100, 109)], NOW) == ["107", "108"]


def _fake(monkeypatch, fail=None):
    calls, stored = [], []

    def run(step, args):
        calls.append(step)
        if step == fail:
            raise backup.BackupError(step)
        if step == "blob put":
            stored.append(args[-1])
        return {"restore check": "t", "blob list": json.dumps([])}.get(step, "")

    monkeypatch.setattr(backup, "run", run)
    for name, value in {**SETTINGS, "CHECK_DATABASE_URL": "postgresql://local", "BLOB_SCRIPT": "x.mjs"}.items():
        monkeypatch.setenv(name, value)
    return calls, stored


def test_only_the_encrypted_file_is_stored_and_only_after_it_restored(monkeypatch):
    calls, stored = _fake(monkeypatch)

    backup.main()

    assert calls == ["dump", "restore", "restore check", "encrypt", "blob put", "blob list"]
    assert stored[0].startswith("db/") and stored[0].endswith(".dump.age")


@pytest.mark.parametrize("step", ["dump", "restore", "restore check", "encrypt"])
def test_nothing_is_stored_or_deleted_when_a_step_fails(monkeypatch, step):
    calls, _ = _fake(monkeypatch, fail=step)

    with pytest.raises(backup.BackupError):
        backup.main()

    assert calls[-1] == step


def test_age_is_a_checked_release_new_enough_for_a_post_quantum_key():
    assert "age-v1.4.0-linux-amd64.tar.gz" in WORKFLOW and "sha256sum --check" in WORKFLOW
    # Production runs Postgres 18; pg_dump refuses a server newer than itself. Client,
    # throwaway server and the script's default path have to name the same version.
    script = (ROOT / "scripts" / "backup_database.py").read_text(encoding="utf-8")
    assert "apt-get install -y postgresql-client-18\n" in WORKFLOW
    assert "image: postgres:18\n" in WORKFLOW
    assert "/usr/lib/postgresql/18/bin" in script


def test_the_workflow_keeps_the_dump_out_of_the_public_repository():
    assert "upload-artifact" not in WORKFLOW
    assert "access: 'private'" in (ROOT / "scripts/blob_store.mjs").read_text(encoding="utf-8")
