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
    assert triggers["workflow_run"]["workflows"] == [
        "CI", "Hornet Tracker iOS Store Screenshots", "Update help page screenshots",
        "iOS Store Screenshots", "TestFlight", "Hornet Tracker TestFlight", "Release"]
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


def test_it_gives_up_after_a_few_retries(body):
    """Without this the workflow restarts its own failure for as long as the pool is empty."""
    assert 'if [ "$ATTEMPT" -gt "$MAX_RETRIES" ]' in body
    assert "github.event.workflow_run.run_attempt" in body
    assert 'MAX_RETRIES: 3' in body, "a stranded run is retried three times, then left to a person"


def test_a_later_retry_waits_before_asking_the_same_pool_again(body):
    """Asking for a machine again in the same minute meets the same empty pool."""
    assert 'RETRY_PAUSE_SECONDS: 600' in body
    assert 'if [ "$ATTEMPT" -gt 1 ]' in body
    assert body.index('sleep "$RETRY_PAUSE_SECONDS"') < body.index("superseded, not stranded"), (
        "the replaced-run checks must come after the pause, or a run replaced while waiting is retried")
    assert body.index('sleep "$RETRY_PAUSE_SECONDS"') < body.index("rerun-failed-jobs")


def test_the_watched_workflows_are_the_names_that_exist():
    watched = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8")).get("on", {}) or yaml.safe_load(
        WORKFLOW.read_text(encoding="utf-8")).get(True)
    names = {yaml.safe_load(f.read_text(encoding="utf-8"))["name"] for f in (ROOT / ".github/workflows").glob("*.yml")}
    for name in watched["workflow_run"]["workflows"]:
        assert name in names, f"{name!r} is watched but no workflow is called that"


def test_a_replaced_testflight_upload_is_not_retried(body):
    """An older upload retried behind a newer one is waste, whatever started it."""
    assert 'WORKFLOW_NAME" != "CI"' in body
    assert '[ "$EVENT" = "push" ]' in body


def test_it_may_restart_jobs_and_nothing_more(workflow):
    """`actions: write` is what re-running needs. A workflow that can also write contents or
    publish packages is a wider key than this job has any use for."""
    assert workflow["permissions"] == {"actions": "write"}


def test_it_says_in_the_log_why_a_job_came_back(body):
    """A job that silently restarts itself is a pipeline nobody can read. The warning names the
    cause and the issue, so a second look starts from the right place."""
    assert "::warning::" in body
    assert "#603" in body


def test_the_help_screenshot_run_is_watched_by_its_name():
    """`workflow_run` finds a workflow by its `name:`. Run 49577214308 lost six of its ten iOS legs
    to the macOS pool, and nothing started them again because only CI was listed."""
    name = yaml.safe_load(
        (ROOT / ".github/workflows/update-help-screenshots.yml").read_text(encoding="utf-8"))["name"]
    assert name in _triggers(yaml.safe_load(WORKFLOW.read_text(encoding="utf-8")))["workflow_run"]["workflows"]


def test_a_screenshot_run_that_a_newer_one_replaced_is_not_retried(body):
    """That workflow's concurrency group cancels the older run on purpose; it carries the same
    three marks as a stranded one. Only the newest run of the workflow may be started again."""
    assert "WORKFLOW_ID: ${{ github.event.workflow_run.workflow_id }}" in body
    assert "actions/workflows/$WORKFLOW_ID/runs?event=$EVENT&per_page=1" in body, (
        "a run of another kind, like the web-only run after a merge, does not replace a hand-started one")
    assert '[ "$newest" != "$RUN_ID" ]' in body


def test_the_ten_ios_screenshot_legs_do_not_all_ask_for_a_mac_at_once():
    """Run 49577214308 asked for ten machines and six legs never got one."""
    wf = yaml.safe_load((ROOT / ".github/workflows/ios-store-screenshots.yml").read_text(encoding="utf-8"))
    assert wf["jobs"]["capture"]["strategy"]["max-parallel"] <= 3


def test_several_stranded_jobs_in_one_run_all_come_back(body):
    """Run 49612666582: three iOS legs were stranded, only iPad es was restarted.

    GitHub answers a second single-job re-run of a run that is already running again with
    HTTP 403 "already running", and `set -e` ended the loop there, so iPhone es and iPhone fr
    never came back. When every job that is not green is a stranded one, the whole set has to
    go through the one call that takes them together.
    """
    assert "/rerun-failed-jobs" in body, "one POST per job fails with 403 after the first"


def test_a_real_failure_is_not_started_again_with_the_stranded_ones(body):
    """`rerun-failed-jobs` restarts every failed job, a genuine red one included.

    That would photograph a failure again and hide it, which is the one thing this workflow
    must not do, so the all-at-once call is only for runs where nothing but stranded jobs is
    not green; otherwise one stranded job goes through the single-job endpoint.
    """
    assert 'select(.conclusion != "success" and .conclusion != "skipped" and .name != "iOS build & test")' in body
    assert 'if [ "$not_green" -eq "$stranded_count" ]' in body
    assert "/jobs/$first/rerun" in body


def test_a_refused_second_rerun_cannot_end_the_loop_early(body):
    """No `while ... gh api -X POST .../jobs/$job_id/rerun` loop: that is the 403 trap."""
    assert "/jobs/$job_id/rerun" not in body
