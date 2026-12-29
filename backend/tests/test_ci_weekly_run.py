"""Once a month every test job runs, deploys nothing, and says so when one is red (#781)."""
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
TEXT = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
CI = yaml.safe_load(TEXT)
JOBS = CI["jobs"]


def test_ci_runs_every_test_job_once_a_month():
    triggers = CI.get("on") or CI.get(True)  # YAML reads a bare `on:` as True
    cron = triggers["schedule"][0]["cron"].split()

    assert cron[2].isdigit() and cron[3:] == ["*", "*"]


def test_the_weekly_run_takes_every_component():
    resolve = next(s for s in JOBS["changes"]["steps"] if s.get("id") == "resolve")

    assert "github.event_name == 'schedule'" in resolve["env"]["MANUAL"]
    for step in JOBS["changes"]["steps"]:
        if step.get("id") in ("filter", "macci"):
            assert "github.event_name != 'schedule'" in step["if"]


@pytest.mark.parametrize("job", ["deploy-staging", "e2e-staging", "deploy-production"])
def test_the_weekly_run_cannot_deploy(job):
    condition = " ".join(JOBS[job]["if"].split())

    assert "schedule" not in condition
    assert "github.event_name == 'push'" in condition


def test_the_report_waits_for_every_test_job():
    report = JOBS["weekly-report"]
    skipped = {"changes", "screenshots", "deploy-staging", "e2e-staging", "deploy-production",
               "early-screenshots", "weekly-report"}

    assert set(report["needs"]) == set(JOBS) - skipped
    assert report["if"] == "always() && github.event_name == 'schedule'"
    assert report["permissions"] == {"issues": "write"}


def test_a_red_weekly_run_is_owed_by_the_next_merge():
    assert '"schedule"' in (ROOT / "scripts/owed_jobs.py").read_text(encoding="utf-8")
