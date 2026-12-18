"""The hook that looks at GitHub before a merge or a Mac-runner start."""
import io
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import merge_lane_hook as hook  # noqa: E402


def github(active=(), gate="success", files=()):
    def read(*args):
        if args[:2] == ("run", "list") and "--status" in args:
            return list(active) if args[3] == "in_progress" else []
        if args[:2] == ("run", "list"):
            return [{"databaseId": 1}]
        if args[:2] == ("run", "view"):
            return {"jobs": [{"name": n, "conclusion": gate} for n in hook.GATE_JOBS]}
        return {"files": [{"path": p} for p in files]}

    return read


def run(name, branch="main", number=7):
    return {"workflowName": name, "headBranch": branch, "databaseId": number}


def test_a_quiet_lane_says_nothing():
    assert hook.reasons("gh pr merge 5 --squash", github()) == []


@pytest.mark.parametrize("name", sorted(hook.MAC_WORKFLOWS))
def test_a_mac_workflow_in_the_way_is_named(name):
    assert name in hook.reasons("gh pr merge 5", github([run(name)]))[0]


def test_the_previous_main_run_has_to_have_passed_backend_and_web():
    assert "Backend (pytest)" in hook.reasons("gh pr merge 5", github(gate=""))[0]


def test_a_workflow_change_waits_for_the_running_ci():
    read = github([run("CI", "feat/x")], files=[".github/workflows/ci.yml"])
    assert any("#5" in r for r in hook.reasons("cd x && gh pr merge 5 --squash", read))
    assert hook.reasons("gh pr merge 5", github([run("CI", "feat/x")], files=["a.py"])) == []


def test_starting_and_restarting():
    busy = github([run("TestFlight")])
    assert hook.reasons("gh workflow run testflight.yml", busy)
    assert hook.reasons('gh workflow run "iOS Store Screenshots"', busy)
    assert hook.reasons("gh run rerun 9 --failed", busy)
    assert hook.reasons("gh workflow run seed-staging.yml", busy) == []


def test_other_commands_never_reach_github():
    def never(*args):
        raise AssertionError("asked GitHub")

    assert hook.reasons("gh pr view 5 && git push", never) == []


def _main(monkeypatch, capsys, command, read):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"tool_input": {"command": command}})))
    monkeypatch.setattr(hook, "reasons", lambda c: read(c))
    assert hook.main() == 0
    return capsys.readouterr().out


def test_it_only_ever_asks(monkeypatch, capsys):
    out = _main(monkeypatch, capsys, "gh pr merge 5", lambda c: ["something"])
    assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "ask"
    assert _main(monkeypatch, capsys, "gh pr merge 5", lambda c: []) == ""


def test_an_unreadable_github_asks_for_a_merge_and_stays_out_of_the_rest(monkeypatch, capsys):
    def broken(command):
        raise OSError("no gh")

    assert "could not be read" in _main(monkeypatch, capsys, "gh pr merge 5", broken)
    assert _main(monkeypatch, capsys, "ls", broken) == ""


def test_the_workflow_names_are_the_real_ones():
    for name, file in hook.MAC_WORKFLOWS.items():
        text = (ROOT / ".github/workflows" / file).read_text(encoding="utf-8")
        assert re.search(rf"(?m)^name: {re.escape(name)}\s*$", text), file


def test_the_settings_run_the_hook_and_a_missing_script_blocks_nothing():
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    entry = settings["hooks"]["PreToolUse"][0]
    assert entry["matcher"] == "Bash|PowerShell"
    command = entry["hooks"][0]["command"]
    # python exits 2 for a missing file, and exit code 2 blocks the tool call.
    assert "merge_lane_hook.py" in command and '[ -f "$f" ] || exit 0' in command
