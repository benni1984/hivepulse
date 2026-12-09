"""A pull request into a collecting branch has to be tested, and must never deploy.

A round of bug fixes is gathered on `bugfixes/<name>` and merged to `main` in one go, because
Vercel's free tier caps deploys at a hundred a day and every merge to main deploys twice. For as
long as `ci.yml` triggered on `pull_request` only for base `main`, a pull request into such a
branch ran **no CI at all** — not red, not green, none. #601 was merged that way, and #602 could
not be reported green because there was nothing to report (#605).

Widening the trigger is only safe because of one property: the three jobs that reach the outside
world — the two Vercel deploys and the E2E run between them — require `workflow_dispatch` or a
push to `main`, so a `pull_request` event cannot reach them whatever its base. That property is
not obvious from reading any single job, it is exactly what an unrelated edit to an `if:` would
quietly remove, and the cost of removing it is a deploy per pull request against a daily cap.

So these tests read the workflow as data: one checks that the collecting branches are covered,
the rest check that covering them cannot cost a deploy.
"""
import pathlib
import re

import pytest
import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
CI = REPO / ".github/workflows/ci.yml"

#: The jobs that change something outside the repository. They must stay unreachable from a
#: pull request.
OUTWARD_JOBS = ["deploy-staging", "e2e-staging", "deploy-production"]


@pytest.fixture(scope="module")
def workflow() -> dict:
    # `on` is YAML 1.1's boolean true, which is why the key is looked up as both.
    loaded = yaml.safe_load(CI.read_text(encoding="utf-8"))
    assert loaded, "ci.yml did not parse"
    return loaded


@pytest.fixture(scope="module")
def triggers(workflow: dict) -> dict:
    on = workflow.get("on", workflow.get(True))
    assert on is not None, "ci.yml has no `on:` block any more"
    return on


def test_a_pull_request_into_the_collecting_branches_runs_ci(triggers: dict):
    bases = triggers["pull_request"]["branches"]
    assert "main" in bases
    assert any(b.startswith("bugfixes/") for b in bases), (
        "a pull request into a collecting branch would run no CI at all, which is how #601 was "
        f"merged without a single check; bases are {bases}"
    )


def test_the_collecting_pattern_matches_the_branch_that_is_actually_used(triggers: dict):
    import fnmatch

    bases = triggers["pull_request"]["branches"]
    # The branch this was written for, and the shape the next round will use.
    for branch in ("bugfixes/sammel", "bugfixes/2027-01"):
        assert any(fnmatch.fnmatch(branch, pattern) for pattern in bases), (
            f"{branch} is not matched by {bases}"
        )


@pytest.mark.parametrize("job", OUTWARD_JOBS)
def test_nothing_that_reaches_the_outside_world_can_run_on_a_pull_request(
    workflow: dict, job: str
):
    condition = workflow["jobs"][job]["if"]
    collapsed = " ".join(condition.split())

    assert "workflow_dispatch" in collapsed, f"{job} no longer names workflow_dispatch"
    assert "refs/heads/main" in collapsed, f"{job} no longer pins the push to main"
    # The push arm has to be tied to main. `github.event_name == 'push'` on its own would
    # fire for a push to any branch the workflow triggers on.
    assert re.search(
        r"github\.event_name\s*==\s*'push'\s*&&\s*github\.ref\s*==\s*'refs/heads/main'",
        collapsed,
    ), (
        f"{job} must require a push to main specifically, or widening the pull_request trigger "
        f"starts costing a deploy per pull request: {collapsed}"
    )
    # And there must be no third way in besides those two.
    assert collapsed.count("github.event_name") == 2, (
        f"{job} has gained another event_name arm; check it cannot be a pull request: "
        f"{collapsed}"
    )


def test_push_is_not_widened(triggers: dict):
    # The collecting branch gets its evidence from the pull requests into it and from the
    # `bugfixes/... -> main` pull request. A push trigger on it would be the one place where a
    # future change to the conditions above could start deploying.
    assert triggers["push"]["branches"] == ["main"], (
        "pushing to a collecting branch must not run ci.yml: that is the event the deploy jobs "
        "do accept, and only the `refs/heads/main` check keeps them off"
    )
