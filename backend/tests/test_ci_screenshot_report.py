"""The screenshot run starts by itself after a merge, so a red part has to open its own issue (#797)."""
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
JOBS = yaml.safe_load((REPO / ".github/workflows/update-help-screenshots.yml").read_text(encoding="utf-8"))["jobs"]


def test_every_job_of_the_screenshot_run_is_reported():
    report = JOBS["report"]
    assert report["if"] == "always()" and report["permissions"] == {"issues": "write"}
    assert sorted(report["needs"]) == sorted(set(JOBS) - {"report"}), "a new job would fail silently"


def test_only_failure_opens_and_only_success_closes():
    script = JOBS["report"]["steps"][0]["run"]
    assert 'case "$result" in failure|success) ;; *) continue;; esac' in script
    assert script.index('"$result" = "failure"') < script.index("gh issue create") < script.index("gh issue close")
