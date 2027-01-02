"""Nightly backup of the production database (#889).

Run by .github/workflows/backup-database.yml: dump, restore into a throwaway Postgres to prove
the dump is usable, encrypt for the owner's age key, store in a private Blob store in Frankfurt,
delete what is older than the retention. The repository is public, so this prints neither
connection strings nor row counts, and no dump ever becomes an artifact.

Restoring is described in docs/database-backup.md.
"""
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

PG_BIN = os.environ.get("PG_BIN", "/usr/lib/postgresql/18/bin")
PREFIX = "db/"
KEEP_DAYS = 30
# Even when the job failed for a long time, the last good ones stay.
KEEP_AT_LEAST = 7
SETTINGS = ("BACKUP_DATABASE_URL", "BACKUP_BLOB_TOKEN", "BACKUP_AGE_RECIPIENT")


class BackupError(RuntimeError):
    pass


def check_settings(env) -> None:
    missing = [name for name in SETTINGS if not env.get(name)]
    if missing:
        raise BackupError(f"not set up, missing: {', '.join(missing)}")
    if not env["BACKUP_AGE_RECIPIENT"].startswith("age1"):
        # A private key here would mean it left the owner's computer.
        raise BackupError("BACKUP_AGE_RECIPIENT must be the public age key (age1...)")


def dump_url(url: str) -> str:
    """Neon's direct endpoint: pg_dump must not go through the pooler."""
    url = url.replace("postgresql+psycopg2://", "postgresql://", 1)
    parts = urlsplit(url)
    credentials, at, location = parts.netloc.rpartition("@")
    first, dot, rest = location.partition(".")
    return urlunsplit(parts._replace(netloc=credentials + at + first.removesuffix("-pooler") + dot + rest))


def expired(blobs: list, now: datetime) -> list:
    """The URLs of the backups to delete."""
    newest_first = sorted(blobs, key=lambda b: b["uploadedAt"], reverse=True)
    limit = now - timedelta(days=KEEP_DAYS)
    return [b["url"] for b in newest_first[KEEP_AT_LEAST:]
            if datetime.fromisoformat(b["uploadedAt"].replace("Z", "+00:00")) < limit]


def run(step: str, args: list) -> str:
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        # The first line only: the lines after it can quote the row that failed.
        raise BackupError(f"{step} failed: {result.stderr.strip().splitlines()[:1]}")
    return result.stdout.strip()


def store(*args: str) -> str:
    return run(f"blob {args[0]}", ["node", os.environ["BLOB_SCRIPT"], *args])


def verify(dump: Path, check_url: str) -> None:
    run("restore", [f"{PG_BIN}/pg_restore", "--exit-on-error", "--no-owner", "--no-privileges",
                    "-d", check_url, str(dump)])
    answer = run("restore check", [
        f"{PG_BIN}/psql", check_url, "-X", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-c",
        "SELECT EXISTS (SELECT 1 FROM alembic_version) AND EXISTS (SELECT 1 FROM users)"])
    if answer != "t":
        raise BackupError("the restored database is empty")


def main() -> None:
    check_settings(os.environ)
    source = dump_url(os.environ["BACKUP_DATABASE_URL"])
    for value in (source, urlsplit(source).hostname, urlsplit(source).password):
        if value:
            print(f"::add-mask::{value}", flush=True)
    now = datetime.now(timezone.utc)
    with tempfile.TemporaryDirectory() as directory:
        dump = Path(directory) / f"hivepulse-{now:%Y-%m-%dT%H%MZ}.dump"
        run("dump", [f"{PG_BIN}/pg_dump", source, "--format=custom", "--no-owner", "--no-privileges",
                     "--file", str(dump)])
        verify(dump, os.environ["CHECK_DATABASE_URL"])
        print("The dump restores into an empty database.")
        encrypted = dump.with_name(dump.name + ".age")
        run("encrypt", ["age", "-r", os.environ["BACKUP_AGE_RECIPIENT"].strip(), "-o", str(encrypted), str(dump)])
        store("put", str(encrypted), PREFIX + encrypted.name)
        print(f"Stored {PREFIX}{encrypted.name}")
    old = expired(json.loads(store("list", PREFIX)), now)
    if old:
        store("del", *old)
    print(f"Deleted {len(old)} backup(s) older than {KEEP_DAYS} days.")


if __name__ == "__main__":
    try:
        main()
    except BackupError as error:
        print(f"::error::{error}")
        sys.exit(1)
