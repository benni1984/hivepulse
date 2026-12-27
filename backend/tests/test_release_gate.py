"""No store upload of a commit CI has not passed (#766)."""
import sys
import urllib.error
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_commit_green as gate  # noqa: E402

IOS = "iOS build & test"
BACKEND = "Backend (pytest)"


def github(*runs):
    """runs: (id, run status, created_at, {job name: (status, conclusion)}), as the API shows them."""
    def get(path):
        if "/workflows/ci.yml/runs" in path:
            assert "head_sha=abc" in path
            return {"workflow_runs": [{"id": i, "status": s, "created_at": c} for i, s, c, _ in runs]}
        run_id = int(path.split("/runs/")[1].split("/")[0])
        jobs = next(j for i, _, _, j in runs if i == run_id)
        return {"jobs": [{"name": n, "status": s, "conclusion": c} for n, (s, c) in jobs.items()]}
    return get


GREEN = ("completed", "success")
RED = ("completed", "failure")
CANCELLED = ("completed", "cancelled")
BUSY = ("in_progress", None)


def states(*runs):
    return gate.job_states("o/r", "abc", [IOS, BACKEND], github(*runs))


def test_both_jobs_green():
    assert states((1, "completed", "1", {IOS: GREEN, BACKEND: GREEN})) == {IOS: "passed", BACKEND: "passed"}


@pytest.mark.parametrize("job,state", [(RED, "failed"), (CANCELLED, "cancelled"), (BUSY, "running"),
                                       (("completed", "skipped"), "failed")])
def test_anything_else_is_not_passed(job, state):
    assert states((1, "completed", "1", {IOS: job, BACKEND: GREEN}))[IOS] == state


def test_the_newest_run_with_the_job_decides():
    old = (1, "completed", "1", {IOS: GREEN, BACKEND: GREEN})
    new = (2, "completed", "2", {IOS: RED, BACKEND: GREEN})
    assert states(old, new)[IOS] == "failed"


def test_an_older_green_run_does_not_answer_for_a_run_still_going():
    old = (1, "completed", "1", {IOS: GREEN, BACKEND: GREEN})
    new = (2, "in_progress", "2", {})
    assert states(old, new) == {IOS: "running", BACKEND: "running"}


def test_no_run_at_all():
    assert states() == {IOS: "missing", BACKEND: "missing"}


class Clock:
    def __init__(self):
        self.now = 0

    def sleep(self, seconds):
        self.now += seconds


def waited(answers):
    """Runs wait() against one fake GitHub per poll; the last one stays."""
    clock, polls = Clock(), iter(answers)
    current = [next(polls)]

    def sleep(seconds):
        clock.sleep(seconds)
        current[0] = next(polls, current[0])

    result = gate.wait("o/r", "abc", [IOS], get=lambda path: current[0](path),
                       clock=lambda: clock.now, sleep=sleep)
    return result, clock.now


def ios(job, status="completed"):
    return github((1, status, "1", {IOS: job}))


def test_waits_for_a_running_job():
    assert waited([ios(BUSY, "in_progress"), ios(BUSY, "in_progress"), ios(GREEN)]) == (True, 2 * gate.POLL)


def test_a_red_job_refuses_at_once():
    assert waited([ios(RED)]) == (False, 0)


def test_a_stranded_job_that_is_started_again_may_still_pass():
    assert waited([ios(CANCELLED), ios(BUSY, "in_progress"), ios(GREEN)])[0]


@pytest.mark.parametrize("answer", [ios(CANCELLED), github()])
def test_cancelled_or_missing_refuses_after_the_grace_time(answer):
    assert waited([answer]) == (False, gate.GRACE)


def test_an_unreachable_github_is_a_refusal():
    def down(path):
        raise urllib.error.URLError("down")

    assert waited([down]) == (False, gate.DEADLINE)


def workflow(name):
    return yaml.safe_load((ROOT / ".github/workflows" / name).read_text(encoding="utf-8"))


UPLOADS = {
    "testflight.yml": ("upload", [IOS]),
    "hornets-testflight.yml": ("upload", ["iOS Hornet Tracker build & test"]),
    "android-release.yml": ("bundle", ["Android unit tests", "Android UI tests (emulator)"]),
    "android-hornets-release.yml": ("bundle", ["Android Hornet Tracker unit tests"]),
}


@pytest.mark.parametrize("file", UPLOADS)
def test_every_upload_waits_for_the_jobs_of_its_platform(file):
    job, names = UPLOADS[file]
    jobs = workflow(file)["jobs"]
    assert "gate" in jobs[job]["needs"]
    command = jobs["gate"]["steps"][-1]["run"]
    for name in names + [BACKEND]:
        assert f'"{name}"' in command, (file, name)
    assert jobs["gate"]["permissions"]["actions"] == "read"


def test_the_jobs_the_gates_name_exist_in_ci():
    existing = {job.get("name") for job in workflow("ci.yml")["jobs"].values()}
    for _, names in UPLOADS.values():
        assert set(names + [BACKEND]) <= existing


def test_an_android_upload_walks_the_release_build_first():
    jobs = workflow("android-release.yml")["jobs"]
    assert jobs["smoke"]["uses"] == "./.github/workflows/android-release-smoke.yml"
    assert jobs["smoke"]["if"] == "inputs.track != 'none'"
    assert "smoke" in jobs["bundle"]["needs"]
    # "on" is the YAML 1.1 boolean.
    assert "workflow_call" in workflow("android-release-smoke.yml")[True]


@pytest.mark.parametrize("file", ["android-release.yml", "android-hornets-release.yml"])
def test_a_red_gate_stops_the_bundle_and_a_skipped_one_does_not(file):
    assert workflow(file)["jobs"]["bundle"]["if"] == "${{ !cancelled() && !failure() }}"
