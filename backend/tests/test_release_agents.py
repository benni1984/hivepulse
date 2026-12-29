"""The agents run with the release only, and can do less than the job around them (#786, stage 6)."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
RELEASE = yaml.safe_load((WORKFLOWS / "release.yml").read_text(encoding="utf-8"))
AGENTS = ("texts", "analysis", "review")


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


def test_both_agents_are_confined_to_the_checkout_and_to_named_tools():
    for job in AGENTS:
        run = _agent_step(job)["run"]
        assert "--restricted --strict-mcp-config" in run, job
        tools = run.split('--tools "', 1)[1].split('"')[0].split(",")
        assert "Bash" not in tools and "WebFetch" not in tools, job
        allowed = run.split('--allowedTools "', 1)[1].split('"')[0].split(",")
        assert "Edit" not in allowed and "Write" not in allowed, f"{job}: writing is allowed by path only"
        assert 'grep -' in run and '"$CLAUDE_CODE_OAUTH_TOKEN"' in run, job


def test_the_writing_agent_shares_no_runner_with_another_secret():
    text = yaml.safe_dump(RELEASE["jobs"]["texts"])
    assert "SCREENSHOT_PAT" not in text and "create-pull-request" not in text


def test_the_texts_are_drafted_in_the_rehearsal_and_only_texts_leave_the_run():
    assert RELEASE["jobs"]["texts"]["if"] == "inputs.dry_run || inputs.new_version != ''"
    assert RELEASE["jobs"]["texts-pr"]["needs"] == "texts"
    paths = next(s for s in _steps("texts") if "upload-artifact" in s.get("uses", ""))["with"]["path"]

    assert sorted(paths.split()) == ["distribution/whatsnew/*", "docs/news-drafts/*.json",
                                     "docs/store-listing.md", "lib/releaseNotes.ts"]


def test_preparing_a_version_takes_no_pictures_and_sends_nothing():
    assert RELEASE["jobs"]["pictures"]["if"] == "inputs.new_version == ''"
    for job in ("app-store", "play", "review"):
        assert "pictures" in str(RELEASE["jobs"][job]["needs"]), job
    for job in ("check", "texts", "texts-pr"):
        run = next(s for s in _steps(job) if "raise_version.py" in s.get("run", ""))
        assert run["env"] == {"NEW_VERSION": "${{ inputs.new_version }}"}, job
        assert "inputs." not in run["run"], f"{job}: the typed text must not reach the shell as code"


def test_the_pictures_are_looked_at_read_only():
    assert '--allowedTools "Read,Grep,Glob"' in _agent_step("review")["run"]
    assert RELEASE["jobs"]["review"]["if"] == "inputs.dry_run"


def test_the_analysis_reads_only_and_runs_after_a_failure():
    job = RELEASE["jobs"]["analysis"]

    assert job["if"] == "failure()"
    assert set(job["needs"]) == set(RELEASE["jobs"]) - {"analysis"}
    assert '--allowedTools "Read,Grep,Glob"' in _agent_step("analysis")["run"]
    assert 'grep -qF "$CLAUDE_CODE_OAUTH_TOKEN"' in _agent_step("analysis")["run"]


def test_the_prompts_the_workflow_names_exist():
    for job, name in zip(AGENTS, ("release-texts.md", "failure-analysis.md", "picture-review.md")):
        assert f".github/agents/{name}" in _agent_step(job)["run"]
        assert (ROOT / ".github/agents" / name).is_file()


def test_no_github_credential_is_left_for_an_agent_to_read():
    for job in AGENTS:
        checkout = next(s for s in _steps(job) if s.get("uses", "").startswith("actions/checkout"))
        assert checkout["with"]["persist-credentials"] is False, job


def test_a_failing_agent_says_why_in_the_log():
    for job, target in zip(AGENTS, ("answer.txt", "report.md", "review.md")):
        assert f"{{ cat .agent/{target}; exit 1; }}" in _agent_step(job)["run"], job
