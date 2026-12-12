"""A newer push to a pull request cancels the CI run of the previous push -- and nothing else.

Before this, `ci.yml` had no workflow-level concurrency at all. Every push to a pull request
started the whole pipeline and the earlier run kept going, on the macOS runner that makes iOS
about 45 minutes and the most expensive job here. On 2026-12-12 three or four iOS runs were
side by side, most of them reporting on code that had already been replaced.

Cancelling is easy to get wrong in the direction that matters. A group shared by pushes to
`main` would either cancel a deploy half way (`cancel-in-progress`) or silently drop a pending
run (a shared group keeps only one pending), and both are invisible until a release is
missing. So these tests hold what is safe, not that the YAML merely contains `concurrency`:

* only a `pull_request` run may be cancelled, never a push to main or a manual dispatch;
* two pull requests never share a group, one pull request's pushes always do;
* the iOS retry leaves a superseded run alone, because from the outside a cancelled job that
  never got a runner looks exactly like the GitHub failure #603 answers.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / ".github/workflows/ci.yml"
RETRY = ROOT / ".github/workflows/ios-runner-retry.yml"


@pytest.fixture(scope="module")
def ci() -> dict:
    return yaml.safe_load(CI.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def retry_body() -> str:
    return RETRY.read_text(encoding="utf-8")


def test_the_pipeline_has_a_workflow_level_group(ci):
    group = ci.get("concurrency")
    assert group, (
        "ci.yml has no concurrency again: every push to a pull request leaves the run of the "
        "previous push going, iOS included")
    assert "group" in group and "cancel-in-progress" in group


def test_only_a_pull_request_run_can_be_cancelled(ci):
    cancel = str(ci["concurrency"]["cancel-in-progress"])
    assert cancel != "True", (
        "an unconditional cancel-in-progress would stop a deploy of main half way")
    assert "github.event_name == 'pull_request'" in cancel, (
        "cancel-in-progress is no longer tied to pull requests; a push to main or a manual "
        "run could be cancelled")


def test_a_push_to_main_never_shares_a_group(ci):
    group = ci["concurrency"]["group"]
    # Not a branch or a ref: two pushes to main in a row would then share a group, and a
    # shared group keeps only one *pending* run, so the middle one would vanish without being
    # cancelled or failed.
    assert "github.run_id" in group, "non-PR runs must each have a group of their own"
    assert "github.ref" not in group and "head_ref" not in group


def test_a_pull_request_groups_by_its_number(ci):
    group = ci["concurrency"]["group"]
    assert "github.event.pull_request.number" in group, (
        "pushes to one pull request must share a group, or nothing is ever superseded")


def test_the_deploy_groups_are_untouched(ci):
    # Different mechanism, already correct: deployments queue and are never cancelled.
    for job, name in (("deploy-staging", "deploy-staging"), ("deploy-production", "deploy-production")):
        c = ci["jobs"][job]["concurrency"]
        assert c["group"] == name
        assert c["cancel-in-progress"] is False


def test_the_retry_leaves_a_superseded_run_alone(retry_body):
    assert 'if [ "$EVENT" = "pull_request" ]' in retry_body
    assert "git/ref/heads/$BRANCH" in retry_body, "it no longer looks up where the branch is now"
    assert '"$current" != "$HEAD_SHA"' in retry_body
    assert "superseded" in retry_body


def test_the_superseded_check_comes_before_any_job_is_restarted(retry_body):
    guard = retry_body.index('"$current" != "$HEAD_SHA"')
    rerun = retry_body.index("/rerun")
    assert guard < rerun, "a superseded run would be restarted before the check can stop it"


def test_the_retry_still_demands_all_three_marks(retry_body):
    # The older guarantee, repeated here because this change edits the same step.
    assert '.conclusion == "cancelled"' in retry_body
    assert ".steps | length == 0" in retry_body
    assert '(.runner_name // "") == ""' in retry_body
