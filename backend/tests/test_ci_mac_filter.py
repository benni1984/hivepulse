"""The macOS jobs run for what they are made of, and for no other part of ci.yml (steps 2.2, 2.3).

Two things started them for nothing: every edit of ci.yml (all filters named it), and every
change to the Hornet Tracker's own folders (the HivePulse filter was `ios/**`). What matters is
the other direction: a change that can affect them must still run them.
"""
import importlib.util
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ci_mac_section_changed", REPO / "scripts/ci_mac_section_changed.py")
mac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mac)

from tests.test_ci_path_filters import covers, filters  # noqa: E402

# The folders of ios/ that the HivePulse job does not build or test.
HORNET_ONLY = {"HornetTracker", "HornetTrackerUITests"}
NOT_CODE = {"CLAUDE.md"}

SAMPLE = """name: CI
on:
  push:
env:
  A: 1

jobs:

  backend:
    name: Backend
    steps:
      - run: pytest

  ios-tests:
    name: iOS tests
    steps:
      - run: xcodebuild test-without-building

  ios:
    name: iOS build & test
    steps:
      - run: xcodebuild test

  # ── Hornets
  ios-hornets:
    name: iOS Hornet
    steps:
      - run: xcodebuild test -scheme HornetTracker

  web:
    name: Web
    steps:
      - run: npm test
"""


def test_an_edit_to_another_job_does_not_run_the_mac_jobs():
    assert not mac.changed(SAMPLE, SAMPLE.replace("pytest", "pytest -x").replace("npm test", "npm ci"))


@pytest.mark.parametrize("old,new", [
    ("xcodebuild test\n", "xcodebuild test -quiet\n"),
    ("-scheme HornetTracker", "-scheme Hornets"),
    ("  A: 1", "  A: 2"),
    ("on:\n  push:", "on:\n  push:\n  pull_request:"),
])
def test_an_edit_to_a_mac_job_or_the_top_of_the_file_runs_them(old, new):
    assert mac.changed(SAMPLE, SAMPLE.replace(old, new))


def test_a_job_that_cannot_be_found_means_run():
    assert mac.changed(SAMPLE, SAMPLE.replace("  ios:\n", "  ios_renamed:\n"))
    assert mac.changed(SAMPLE, "no jobs here")


def test_the_real_ci_yml_has_the_jobs_the_script_compares():
    text = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    parts = mac.parts(text)
    assert "xcodebuild" in parts[1] and "iOS build & test" in parts[2] and "xcodebuild" in parts[3]
    assert "jobs:" not in parts[0]


def test_nothing_is_decided_without_a_base_commit(capsys, monkeypatch):
    monkeypatch.setattr(mac.sys, "argv", ["x", "0000000000000000000000000000000000000000"])
    assert mac.main() == 0
    assert capsys.readouterr().out.strip() == "changed=true"


def test_ci_yml_is_not_in_the_mac_filters_but_the_script_is_wired_in():
    ci = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    found = filters()
    assert not covers(found["ios"], ".github/workflows/ci.yml")
    assert not covers(found["ios_hornets"], ".github/workflows/ci.yml")
    assert "scripts/ci_mac_section_changed.py" in ci
    resolve = ci[ci.index("      - name: Resolve what to run"):]
    assert 'ios|ios_hornets) if [ "$MAC_CI_CHANGED" != "false" ]' in resolve, "an unknown answer must run the jobs"


def test_every_folder_of_ios_is_named_by_a_filter_or_known_to_be_hornet_only():
    """A new folder under ios/ would otherwise be built by nobody."""
    ios = filters()["ios"]
    for entry in sorted((REPO / "ios").iterdir()):
        probe = f"ios/{entry.name}/any" if entry.is_dir() else f"ios/{entry.name}"
        assert covers(ios, probe) or entry.name in HORNET_ONLY | NOT_CODE, (
            f"ios/{entry.name} is neither in the `ios` filter nor listed as Hornet-only: nothing would run for it")


def test_a_hornet_only_change_does_not_run_the_hivepulse_job_but_still_runs_the_hornet_job():
    found = filters()
    for folder in HORNET_ONLY:
        assert not covers(found["ios"], f"ios/{folder}/Some.swift")
    assert covers(found["ios_hornets"], "ios/HornetTracker/Some.swift")
    assert covers(found["ios_hornets"], "ios/HornetTrackerUITests/Some.swift")


def test_what_both_apps_share_still_runs_the_hivepulse_job():
    found = filters()
    for path in ("ios/Packages/HornetKit/Sources/X.swift", "ios/project.yml", "ios/HivePulse/Views/A.swift",
                 "ios/HivePulseTests/T.swift", "ios/HivePulseUITests/U.swift"):
        assert covers(found["ios"], path), path
