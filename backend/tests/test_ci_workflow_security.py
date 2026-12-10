"""This repository is public, so what may start a privileged workflow is a security boundary (#628).

`workflow_run` runs with this repository's token and secrets, whatever started the run it follows.
Its `branches:` filter compares branch *names* only, and anybody's fork has a `main`.
"""
import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"

OWN_OWNERS = ("actions/", "github/", "./")


def _job(text: str, name: str) -> str:
    match = re.search(rf"^  {name}:\n(.*?)(?=^  [\w-]+:\n|\Z)", text, re.M | re.S)
    assert match, f"no job {name}"
    return match.group(1)


def test_screenshots_never_follow_a_pull_request_or_a_fork():
    text = (WORKFLOWS / "update-help-screenshots.yml").read_text(encoding="utf-8")
    plan = _job(text, "plan")
    condition = plan.split("if:", 1)[1].split("outputs:", 1)[0]

    assert "github.event.workflow_run.event != 'pull_request'" in condition
    assert "github.event.workflow_run.head_repository.full_name == github.repository" in condition


def test_third_party_actions_are_pinned_to_a_commit():
    """A tag can be moved to other code by whoever controls the action; a commit cannot."""
    unpinned = []
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        for action in re.findall(r"^\s*(?:- )?uses:\s*(\S+)", workflow.read_text(encoding="utf-8"), re.M):
            if action.startswith(OWN_OWNERS):
                continue
            if not re.fullmatch(r"[^@]+@[0-9a-f]{40}", action):
                unpinned.append(f"{workflow.name}: {action}")

    assert unpinned == []
