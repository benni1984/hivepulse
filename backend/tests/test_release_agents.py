"""The two agents run with the release only, and can do less than the job around them (#786, stage 6)."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
RELEASE = yaml.safe_load((WORKFLOWS / "release.yml").read_text(encoding="utf-8"))
AGENTS = ("texts", "analysis")


def _steps(job):
    return RELEASE["jobs"][job]["steps"]


def _agent_step(job):
    return next(s for s in _steps(job) if "claude -p" in s.get("run", ""))


def test_no_other_workflow_runs_an_agent():
    users = [p.name for p in WORKFLOWS.glob("*.yml")
             if "CLAUDE_CODE_OAUTH_TOKEN" in p.read_text(encoding="utf-8")]
    assert users == ["release.yml"]


def test_the_agent_step_gets_the_claude_token_and_no_github_token():
    for job in AGENTS:
        step = _agent_step(job)
        assert list(step["env"]) == ["CLAUDE_CODE_OAUTH_TOKEN"], job
        assert '"Bash,' in step["run"], f"{job}: an agent with a shell could do anything"


def test_the_texts_are_drafted_in_the_rehearsal_and_only_texts_leave_the_run():
    assert RELEASE["jobs"]["texts"]["if"] == "inputs.dry_run"
    paths = next(s for s in _steps("texts") if "create-pull-request" in s.get("uses", ""))["with"]["add-paths"]

    assert sorted(paths.split()) == ["distribution/whatsnew/*", "docs/news-drafts/*.json",
                                     "docs/store-listing.md", "lib/releaseNotes.ts"]


def test_the_analysis_reads_only_and_runs_after_a_failure():
    job = RELEASE["jobs"]["analysis"]

    assert job["if"] == "failure()"
    assert set(job["needs"]) == set(RELEASE["jobs"]) - {"analysis"}
    assert '--allowedTools "Read,Grep,Glob"' in _agent_step("analysis")["run"]
    assert 'grep -qF "$CLAUDE_CODE_OAUTH_TOKEN"' in _agent_step("analysis")["run"]


def test_the_prompts_the_workflow_names_exist():
    for job, name in zip(AGENTS, ("release-texts.md", "failure-analysis.md")):
        assert f".github/agents/{name}" in _agent_step(job)["run"]
        assert (ROOT / ".github/agents" / name).is_file()


def test_no_github_credential_is_left_for_an_agent_to_read():
    for job in AGENTS:
        checkout = next(s for s in _steps(job) if s.get("uses", "").startswith("actions/checkout"))
        assert checkout["with"]["persist-credentials"] is False, job
