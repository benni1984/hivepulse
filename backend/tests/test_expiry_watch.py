"""The weekly expiry warning: what counts as due, and that nothing unread counts as fine."""
import shutil
import subprocess
import sys
import urllib.error
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_expiry  # noqa: E402

TODAY = date(2026, 12, 18)


def _line(read, env={"T": "x"}):
    return check_expiry.evaluate("Thing", ("T",), read, env, TODAY)


@pytest.mark.parametrize("days, due", [(-1, True), (0, True), (45, True), (46, False), (400, False)])
def test_the_warning_starts_45_days_ahead(days, due):
    assert _line(lambda env: TODAY + timedelta(days=days))[1] is due


def test_a_token_without_an_expiry_date_is_fine():
    assert _line(lambda env: None) == ("- Thing: no expiry date", False)


def test_a_missing_secret_is_reported_not_skipped():
    line, due = _line(lambda env: None, env={})
    assert due and "T is not set" in line


def test_a_dead_token_is_reported():
    def refused(env):
        raise urllib.error.HTTPError("u", 401, "no", {}, None)

    line, due = _line(refused)
    assert due and "401" in line


def test_an_error_never_carries_what_was_read():
    def broken(env):
        raise ValueError("s3cret-value")

    line, due = _line(broken)
    assert due and "s3cret" not in line and "ValueError" in line


@pytest.mark.skipif(not shutil.which("openssl"), reason="needs openssl")
def test_the_date_is_read_from_a_real_certificate(tmp_path):
    key, cert = tmp_path / "k.pem", tmp_path / "c.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "100",
                    "-subj", "/CN=test", "-keyout", str(key), "-out", str(cert)],
                   check=True, capture_output=True, env=_openssl_env())
    left = (check_expiry.pem_end_date(cert.read_bytes()) - date.today()).days
    assert 98 <= left <= 101


def _openssl_env():
    import os

    # Git Bash would turn "/CN=test" into a Windows path.
    return {**os.environ, "MSYS_NO_PATHCONV": "1", "MSYS2_ARG_CONV_EXCL": "*"}


def test_one_due_entry_fails_the_run_and_the_report_is_written(tmp_path):
    report = tmp_path / "r.md"
    checks = [("Fine", ("T",), lambda env: None), ("Due", ("T",), lambda env: TODAY)]
    assert check_expiry.main({"T": "x", "REPORT": str(report)}, TODAY, checks) == 1
    text = report.read_text(encoding="utf-8")
    assert "Fine" in text and "**Due**" in text


def test_the_workflow_hands_over_every_secret_the_script_asks_for():
    workflow = (ROOT / ".github/workflows/expiry-watch.yml").read_text(encoding="utf-8")
    for _, needed, _ in check_expiry.CHECKS:
        for name in needed:
            assert f"{name}: ${{{{ secrets.{name} }}}}" in workflow, name


def test_the_workflow_does_not_run_for_pull_requests():
    workflow = (ROOT / ".github/workflows/expiry-watch.yml").read_text(encoding="utf-8")
    assert "pull_request" not in workflow
