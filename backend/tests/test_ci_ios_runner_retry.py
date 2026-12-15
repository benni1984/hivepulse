"""The retry that answers GitHub's stranded macOS jobs (#603).

Eight times across a hundred CI runs an iOS job was reported `cancelled` after about fifteen
minutes with **no recorded steps** and an **empty `runner_name`** -- it never got a machine. In
run 48332873157 one of the two iOS jobs got a runner and the other did not, in the same run, so
nothing in `ci.yml` explains it; GitHub's hosted macOS pool does. Re-running the job by hand has
unstuck it every time, which is what `ios-runner-retry.yml` now does by itself.

These tests guard the two properties that make it safe rather than convenient:

* it re-runs **only** a job that never started, so a red iOS suite stays red;
* it gives up after one retry, so a stranded second attempt cannot loop.

Both are invisible in a green pipeline and expensive to get wrong -- a retry that swallowed a
real failure would hand back exactly the false "done" this project keeps paying for.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/ios-runner-retry.yml"


@pytest.fixture(scope="module")
def workflow() -> dict:
    assert WORKFLOW.exists(), "the retry workflow is gone; #603 strands iOS jobs again"
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def body() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _triggers(workflow: dict) -> dict:
    # YAML 1.1 reads a bare `on` as the boolean True.
    return workflow.get("on", workflow.get(True))


def test_it_runs_after_ci_and_only_when_ci_did_not_pass(workflow):
    triggers = _triggers(workflow)
    assert "workflow_run" in triggers, "nothing would start it"
    assert triggers["workflow_run"]["workflows"] == ["CI", "Hornet Tracker iOS Store Screenshots"]
    assert "completed" in triggers["workflow_run"]["types"]

    guard = workflow["jobs"]["retry"]["if"]
    assert "conclusion != 'success'" in guard.replace('"', "'"), (
        "a green run has nothing stranded in it; checking every run costs a job each time")


def test_a_job_that_actually_ran_is_never_re_run(body):
    """The property this whole file exists for.

    Run 46994530588 was `cancelled` *with* 16 steps after 28 minutes -- a job that ran into a
    limit and has something to say. Filtering on `cancelled` alone would start it again and
    quietly hide it. All three marks of a job that never began must be demanded together.
    """
    assert '.conclusion == "cancelled"' in body
    assert ".steps | length == 0" in body, "a job with steps ran; it is not stranded"
    assert '(.runner_name // "") == ""' in body, "a job with a runner name got a machine"


def test_it_gives_up_after_one_retry(body):
    """Without this the workflow restarts its own failure for as long as the pool is empty."""
    assert 'if [ "$ATTEMPT" != "1" ]' in body
    assert "github.event.workflow_run.run_attempt" in body


def test_it_may_restart_jobs_and_nothing_more(workflow):
    """`actions: write` is what re-running needs. A workflow that can also write contents or
    publish packages is a wider key than this job has any use for."""
    assert workflow["permissions"] == {"actions": "write"}


def test_it_says_in_the_log_why_a_job_came_back(body):
    """A job that silently restarts itself is a pipeline nobody can read. The warning names the
    cause and the issue, so a second look starts from the right place."""
    assert "::warning::" in body
    assert "#603" in body
