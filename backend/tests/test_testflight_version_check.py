"""The version is checked on Linux before the macOS job archives, signs and uploads.

App Store Connect refuses a build whose version is not higher than the newest approved one, and
used to say so only after the whole Mac job. What matters here: it fails only when it is sure.
"""
import importlib.util
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_testflight_version", ROOT / "scripts/check_testflight_version.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def v(version, state):
    return {"attributes": {"versionString": version, "appStoreState": state}}


def test_a_version_equal_to_an_approved_one_is_refused():
    allowed, line = check.verdict("1.1.1", [v("1.1.1", "READY_FOR_SALE")])
    assert not allowed and "1.1.1" in line and "Info.plist" in line


def test_a_version_below_an_approved_one_is_refused():
    assert not check.verdict("1.0.9", [v("1.1.0", "READY_FOR_SALE")])[0]


def test_a_higher_version_is_allowed():
    assert check.verdict("1.1.2", [v("1.1.1", "READY_FOR_SALE")])[0]


def test_versions_compare_as_numbers_not_as_text():
    assert check.verdict("1.10.0", [v("1.9.0", "READY_FOR_SALE")])[0]
    assert not check.verdict("1.9.0", [v("1.10.0", "READY_FOR_SALE")])[0]


def test_a_version_that_is_still_being_prepared_does_not_close_the_train():
    """The version being worked on is not approved: uploading builds for it is the normal case."""
    assert check.verdict("1.1.2", [v("1.1.2", "PREPARE_FOR_SUBMISSION"), v("1.1.1", "READY_FOR_SALE")])[0]
    assert check.verdict("1.1.2", [v("1.1.2", "WAITING_FOR_REVIEW")])[0]


def test_no_approved_version_at_all_is_allowed():
    assert check.verdict("1.0.0", [])[0]


def test_the_plist_version_is_read_from_the_real_file():
    assert check.version_key(check.plist_version()) >= (1, 0, 0)


def test_anything_it_cannot_establish_passes_with_a_warning(monkeypatch, capsys):
    monkeypatch.setenv("ASC_KEY_ID", "k")
    monkeypatch.setenv("ASC_ISSUER_ID", "i")
    monkeypatch.setenv("ASC_KEY_P8", "p")

    def broken(*args, **kwargs):
        raise OSError("api unreachable")

    monkeypatch.setattr(check, "appstore_versions", broken)
    monkeypatch.setattr(check, "token", lambda *a: "t")
    assert check.main() == 0
    assert "::warning" in capsys.readouterr().out


def test_a_sure_refusal_fails_the_job(monkeypatch, capsys):
    for name in ("ASC_KEY_ID", "ASC_ISSUER_ID", "ASC_KEY_P8"):
        monkeypatch.setenv(name, "x")
    monkeypatch.setattr(check, "token", lambda *a: "t")
    monkeypatch.setattr(check, "plist_version", lambda: "1.1.1")
    monkeypatch.setattr(check, "appstore_versions", lambda bearer, bundle: [v("1.1.1", "READY_FOR_SALE")])
    assert check.main() == 1
    assert "::error" in capsys.readouterr().out


def test_the_mac_job_waits_for_the_check():
    wf = yaml.safe_load((ROOT / ".github/workflows/testflight.yml").read_text(encoding="utf-8"))
    assert wf["jobs"]["version"]["runs-on"] == "ubuntu-latest", "the point is to not spend a Mac on it"
    assert "version" in wf["jobs"]["upload"]["needs"]
    body = (ROOT / ".github/workflows/testflight.yml").read_text(encoding="utf-8")
    assert "scripts/check_testflight_version.py" in body


def test_the_check_reads_the_same_secrets_the_upload_uses():
    body = (ROOT / ".github/workflows/testflight.yml").read_text(encoding="utf-8")
    for secret in ("APP_STORE_CONNECT_KEY_ID", "APP_STORE_CONNECT_ISSUER_ID", "APP_STORE_CONNECT_API_KEY_P8"):
        assert body.count(f"secrets.{secret}") >= 2, f"{secret} is not read by both jobs"
