#!/usr/bin/env python3
"""Claude Code PreToolUse hook: look at the merge lane before a merge or a Mac-runner start.

CLAUDE.md, "Merging to main and the Mac runners": GitHub is the lock. This reads it when a
command is about to run `gh pr merge`, `gh workflow run` or `gh run rerun`, and if something
there speaks against it, the person is asked. It only ever says "ask" or nothing: it never
allows a command the permission settings would not, and never decides for the user.
It does not replace the merge-gate agent; it catches the merge made without asking it.
A freeze is not visible on GitHub and is not checked here.
"""
import json
import re
import subprocess
import sys

MAC_WORKFLOWS = {
    "Update help page screenshots": "update-help-screenshots.yml",
    "iOS Store Screenshots": "ios-store-screenshots.yml",
    "Hornet Tracker iOS Store Screenshots": "hornets-ios-store-screenshots.yml",
    "TestFlight": "testflight.yml",
    "Hornet Tracker TestFlight": "hornets-testflight.yml",
    "Generate Xcode project": "generate-xcodeproj.yml",
    "Release": "release.yml",
}
# Jobs of the previous main run the next merge waits for.
GATE_JOBS = ("Backend (pytest)", "Web build & test")

MERGE = re.compile(r"\bgh\s+pr\s+merge\b(?P<rest>[^;&|\n]*)")
RERUN = re.compile(r"\bgh\s+run\s+rerun\b")
START = re.compile(r"\bgh\s+workflow\s+run\s+(\"[^\"]+\"|'[^']+'|\S+)")


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, check=True, timeout=20).stdout
    return json.loads(out.decode("utf-8"))


def active_runs(read):
    runs = []
    for status in ("in_progress", "queued"):
        runs += read("run", "list", "--status", status, "--limit", "50",
                     "--json", "workflowName,headBranch,databaseId")
    return runs


def mac_reasons(runs):
    return [f"{r['workflowName']} is running or queued (run {r['databaseId']})"
            for r in runs if r["workflowName"] in MAC_WORKFLOWS]


def merge_reasons(rest, read):
    runs = active_runs(read)
    found = mac_reasons(runs)
    last = read("run", "list", "--workflow", "CI", "--branch", "main", "--limit", "1",
                "--json", "databaseId")
    if last:
        run = last[0]["databaseId"]
        jobs = {j["name"]: j["conclusion"]
                for j in read("run", "view", str(run), "--json", "jobs")["jobs"]}
        waiting = [n for n in GATE_JOBS if jobs.get(n) != "success"]
        if waiting:
            found.append(f"main run {run}: {', '.join(waiting)} has not passed")
    number = re.search(r"(?:^|\s|/pull/)(\d+)\b", rest)
    if number and any(r["workflowName"] == "CI" for r in runs):
        files = read("pr", "view", number.group(1), "--json", "files")["files"]
        if any(f["path"].startswith(".github/workflows/") for f in files):
            found.append(f"#{number.group(1)} changes a workflow while a CI run is going")
    return found


def is_mac_or_ci(argument):
    name = argument.strip("\"'")
    return name in (set(MAC_WORKFLOWS) | set(MAC_WORKFLOWS.values()) | {"CI", "ci.yml"})


def reasons(command, read=gh):
    """Why a person should look first; empty when the command is none of ours or nothing is in the way."""
    merge, start = MERGE.search(command), START.search(command)
    if merge:
        return merge_reasons(merge.group("rest"), read)
    if RERUN.search(command) or (start and is_mac_or_ci(start.group(1))):
        runs = active_runs(read)
        return mac_reasons(runs) + [
            f"CI on main is running or queued (run {r['databaseId']})"
            for r in runs if r["workflowName"] == "CI" and r["headBranch"] == "main"]
    return []


def answer(found):
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": "Merge lane: " + "; ".join(found) + ".",
    }}


def main() -> int:
    command = ""
    try:
        command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
        found = reasons(command)
    except Exception as error:  # a hook that crashes would be silent, which reads as "clear"
        if not re.search(r"\bgh\s+(pr\s+merge|run\s+rerun|workflow\s+run)\b", command):
            return 0
        found = [f"GitHub could not be read ({type(error).__name__}), check the runs yourself"]
    if found:
        print(json.dumps(answer(found)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
