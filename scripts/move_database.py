"""Move the production database to Frankfurt, or rehearse the move (#849).

Run by .github/workflows/move-database.yml. The connection strings come from repository secrets
and the Vercel API. The repository is public, so this prints neither them nor row counts.

probe: copy the live database to the target, compare, and try the read-only switch on the target.
       Production is only read.
move:  freeze the live database, copy, compare, point Vercel at the target, deploy, check.
       Any failure after the freeze puts the old state back.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit, urlunsplit

PRODUCTION = "https://hivepulse.multihead.de"
TARGET_REGION = ".eu-central-1.aws.neon.tech"
PG_BIN = os.environ.get("PG_BIN", "/usr/lib/postgresql/17/bin")


class MoveError(RuntimeError):
    pass


# -- connection strings -------------------------------------------------------------------

def host(url: str) -> str:
    return urlsplit(url).hostname or ""


def _with_host(url: str, new_host: str) -> str:
    parts = urlsplit(url)
    credentials, _, location = parts.netloc.rpartition("@")
    port = f":{parts.port}" if parts.port else ""
    return urlunsplit(parts._replace(netloc=f"{credentials}@{new_host}{port}"))


def direct(url: str) -> str:
    """Neon's direct endpoint: pg_dump and ALTER DATABASE must not go through the pooler."""
    first, dot, rest = host(url).partition(".")
    return _with_host(url, first.removesuffix("-pooler") + dot + rest)


def pooled(url: str) -> str:
    """What the application connects with."""
    first, dot, rest = host(direct(url)).partition(".")
    return _with_host(url, first + "-pooler" + dot + rest)


def check_urls(source: str, target: str, live: str) -> None:
    """The target is emptied before the copy, so a mistake here would destroy data."""
    for name, url in (("source", source), ("target", target), ("live", live)):
        if not url.startswith(("postgres://", "postgresql://", "postgresql+psycopg2://")) or not host(url):
            raise MoveError(f"the {name} connection string is not a Postgres URL")
    if not host(target).endswith(TARGET_REGION):
        raise MoveError("the target is not in Frankfurt")
    if host(source).endswith(TARGET_REGION):
        raise MoveError("the source is already in Frankfurt")
    if host(direct(live)) == host(direct(target)):
        raise MoveError("production already uses the target: emptying it would destroy live data")
    if host(direct(live)) != host(direct(source)):
        raise MoveError("the source secret is not the database production uses")


def libpq(url: str) -> str:
    return url.replace("postgresql+psycopg2://", "postgresql://", 1)


def mask(*urls: str) -> None:
    for url in urls:
        parts = urlsplit(url)
        for value in (url, libpq(url), parts.hostname, parts.password, host(direct(url)), host(pooled(url))):
            if value:
                print(f"::add-mask::{value}", flush=True)


# -- Postgres ------------------------------------------------------------------------------

def psql(url: str, *commands: str) -> str:
    args = [f"{PG_BIN}/psql", libpq(url), "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1"]
    for command in commands:
        args += ["-c", command]
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise MoveError(f"psql failed: {result.stderr.strip()[:500]}")
    return result.stdout.strip()


def copy(source: str, target: str) -> None:
    psql(target, "DROP SCHEMA IF EXISTS public CASCADE", "CREATE SCHEMA public")
    dump = subprocess.Popen(
        [f"{PG_BIN}/pg_dump", libpq(source), "--no-owner", "--no-privileges"], stdout=subprocess.PIPE
    )
    # Straight from one database into the other: no dump file exists that could leak.
    load = subprocess.run(
        [f"{PG_BIN}/psql", libpq(target), "-X", "-q", "-v", "ON_ERROR_STOP=1", "--single-transaction"],
        stdin=dump.stdout, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
    )
    dump.stdout.close()
    if dump.wait() or load.returncode:
        # The first line only: the lines after it can quote the row that failed.
        first = load.stderr.strip().splitlines()[:1]
        raise MoveError(f"copy failed: {first}")


def fingerprint(url: str) -> dict:
    """Every table's content and every sequence's position, as comparable strings."""
    names = psql(url, "SELECT format('%I', tablename) FROM pg_tables WHERE schemaname='public' ORDER BY 1")
    result = {}
    for table in names.splitlines():
        result[table] = psql(
            url,
            f"SELECT count(*) || ':' || md5(coalesce(string_agg(t::text, '|' ORDER BY t::text), '')) "
            f"FROM public.{table} t",
        )
    result["(sequences)"] = psql(
        url, "SELECT coalesce(string_agg(sequencename || '=' || coalesce(last_value, 0), ',' "
             "ORDER BY sequencename), '') FROM pg_sequences WHERE schemaname='public'")
    return result


def differences(a: dict, b: dict) -> list:
    return sorted(name for name in a.keys() | b.keys() if a.get(name) != b.get(name))


def set_read_only(url: str, on: bool) -> None:
    database = psql(url, "SELECT format('%I', current_database())")
    psql(
        url,
        # Once the database is read-only this session is too, and could not switch it back.
        "SET default_transaction_read_only = off",
        f"ALTER DATABASE {database} SET default_transaction_read_only = {'on' if on else 'off'}",
        # Open sessions keep the old setting until they are gone.
        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = current_database() "
        "AND usename = current_user AND pid <> pg_backend_pid()",
    )


def writes_are_refused(url: str) -> bool:
    try:
        psql(url, "UPDATE alembic_version SET version_num = version_num")
    except MoveError as error:
        if "read-only" in str(error):
            return True
        raise
    return False


# -- Vercel --------------------------------------------------------------------------------

def vercel_api(method: str, path: str, body: dict | None = None, team: bool = True) -> dict:
    # A team- or project-scoped token needs no teamId; Vercel infers it from the token.
    query = f"teamId={os.environ['VERCEL_ORG_ID']}&decrypt=true" if team else "decrypt=true"
    request = urllib.request.Request(
        f"https://api.vercel.com{path}?{query}",
        method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {os.environ['VERCEL_TOKEN']}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 403 and team:
            return vercel_api(method, path, body, team=False)
        # Vercel's error code names the reason; the body of an error carries no values.
        try:
            detail = json.load(error)["error"]
            reason = f"{detail['code']}: {detail.get('message', '')} (invalidToken={detail.get('invalidToken', False)})"
        except (ValueError, KeyError, TypeError):
            reason = "unknown"
        raise MoveError(f"Vercel refused {method} {path.split('/')[1]}: {error.code} {reason}") from None


def live_variable() -> tuple:
    """(id, value) of the production DATABASE_URL."""
    project = os.environ["VERCEL_PROJECT_ID"]
    envs = vercel_api("GET", f"/v10/projects/{project}/env")["envs"]
    matches = [e for e in envs if e["key"] == "DATABASE_URL" and "production" in e["target"]]
    if len(matches) != 1:
        raise MoveError(f"expected one production DATABASE_URL, found {len(matches)}")
    value = vercel_api("GET", f"/v1/projects/{project}/env/{matches[0]['id']}").get("value", "")
    if "://" not in value:
        raise MoveError("DATABASE_URL cannot be read back, so it could not be restored")
    return matches[0]["id"], value


def set_variable(env_id: str, value: str) -> None:
    vercel_api("PATCH", f"/v9/projects/{os.environ['VERCEL_PROJECT_ID']}/env/{env_id}", {"value": value})


def deploy(build: str) -> None:
    shutil.rmtree(".vercel/output", ignore_errors=True)
    shutil.copytree(build, ".vercel/output", symlinks=True)
    if subprocess.run(["vercel", "deploy", "--prebuilt", "--prod"]).returncode:
        raise MoveError("vercel deploy failed")


def request(path: str, body: dict | None = None) -> tuple:
    call = urllib.request.Request(
        PRODUCTION + path, data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(call, timeout=30) as response:
            return response.status, response.headers.get("x-vercel-id", "")
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("x-vercel-id", "")


def check_production(attempts: int = 12) -> None:
    for _ in range(attempts):
        status, served_by = request("/api/v1/public/stats")
        login = None
        if status == 200 and "::fra1::" in served_by:
            # A login for nobody still writes the rate-limit row: 401 proves the database takes writes.
            # Asked only now: the login is rate limited.
            login, _ = request("/api/v1/auth/login",
                               {"email": "move-check@example.com", "password": "not-a-password"})
            if login == 401:
                return
        time.sleep(5)
    raise MoveError(f"production check failed: stats {status}, served by {served_by!r}, login {login}")


# -- the two runs ---------------------------------------------------------------------------

def probe(source: str, target: str) -> None:
    started = time.monotonic()
    copy(source, target)
    copied = time.monotonic()
    changed = differences(fingerprint(source), fingerprint(target))
    compared = time.monotonic()
    print(f"copy took {copied - started:.0f} s, comparison {compared - copied:.0f} s")
    if changed:
        # Production keeps running during a rehearsal, so a table may have moved on.
        print(f"::warning::differences in: {', '.join(changed)}")
    else:
        print("every table and sequence matches")
    set_read_only(target, True)
    try:
        if not writes_are_refused(target):
            raise MoveError("the read-only switch does not stop writes")
    finally:
        set_read_only(target, False)
    if writes_are_refused(target):
        raise MoveError("the read-only switch cannot be taken back")
    print("read-only on and off again works")


def move(source: str, target: str, env_id: str, original: str, new_build: str, old_build: str) -> None:
    switched = deployed = False
    started = time.monotonic()
    try:
        set_read_only(source, True)
        if not writes_are_refused(source):
            raise MoveError("the old database still takes writes")
        copy(source, target)
        changed = differences(fingerprint(source), fingerprint(target))
        if changed:
            raise MoveError(f"the copy differs in: {', '.join(changed)}")
        switched = True
        set_variable(env_id, pooled(target))
        deployed = True
        deploy(new_build)
        check_production()
    except BaseException:
        print("::error::the move failed, putting the old state back", flush=True)
        if deployed:
            # If either step fails, production may still write to the target: the old database
            # stays read-only, so that nothing is written to both.
            set_variable(env_id, original)
            deploy(old_build)
        set_read_only(source, False)
        if switched and not deployed:
            # Nothing was deployed, so the old database is in use and is unfrozen first: Vercel
            # may refuse this write for the same reason it refused the one before.
            set_variable(env_id, original)
        print("the old state is back")
        raise
    print(f"moved. Writes were unavailable for {time.monotonic() - started:.0f} s.")
    print("The old database stays read-only until it is deleted.")


def main() -> None:
    source, target = direct(os.environ["SOURCE_URL"]), direct(os.environ["TARGET_URL"])
    mask(source, target)
    env_id, live = live_variable()
    mask(live)
    check_urls(source, target, live)
    mode = os.environ["MODE"]
    if mode == "probe":
        probe(source, target)
    elif mode == "move":
        if os.environ.get("CONFIRM") != "MOVE":
            raise MoveError("type MOVE into the confirm field to move production")
        move(source, target, env_id, live, os.environ["NEW_BUILD"], os.environ["OLD_BUILD"])
    else:
        raise MoveError(f"unknown mode {mode!r}")


if __name__ == "__main__":
    try:
        main()
    except MoveError as error:
        sys.exit(f"::error::{error}")
