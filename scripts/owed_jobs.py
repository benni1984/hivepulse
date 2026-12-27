#!/usr/bin/env python3
"""Which components does main still owe a run? Prints one `name=true` line for each.

The path filters in ci.yml compare a push with the commit before it. A merge whose tests or deploy
went red was therefore forgotten by the next one: nothing ran it again, and nothing deployed it.
So a job stays owed until it has really run and passed. A job that reported success by printing
its skip notice says nothing either way, and neither does one that is still running.

Needs GH_TOKEN, GITHUB_REPOSITORY and GITHUB_RUN_ID. When GitHub cannot be asked, everything is
owed: running too much is recoverable, a green check about untested code is not noticed.
"""
import json
import os
import subprocess
import sys

# job name in ci.yml -> filter output
GATES = {
    "Backend (pytest)": "backend",
    "Android unit tests": "android",
    "Android UI tests (emulator)": "android",
    "iOS build & test": "ios",
    "Android Hornet Tracker unit tests": "android_hornets",
    "iOS Hornet Tracker build & test": "ios_hornets",
    "Web build & test": "web",
}
DEPLOYS = ("Deploy staging to Vercel", "E2E tests against staging", "Deploy production to Vercel")
RED = {"failure", "cancelled", "timed_out"}
# The deploy jobs wait for these two, so a red one means nothing was deployed.
DEPLOY_NEEDS = {"backend", "web"}


def verdict(job: dict) -> str | None:
    """'red', 'passed', or None when the job says nothing."""
    if job.get("status") != "completed":
        return None
    if job.get("conclusion") in RED:
        return "red"
    if job.get("conclusion") != "success":
        return None
    skipped_itself = any(
        step.get("name") == "Skip notice" and step.get("conclusion") == "success"
        for step in job.get("steps", [])
    )
    return None if skipped_itself else "passed"


def owed(runs) -> set[str]:
    """`runs` holds the jobs of each earlier run of main, newest first, and may be lazy."""
    seen: dict[str, str] = {}
    deploy = None
    for jobs in runs:
        for job in jobs:
            result = verdict(job)
            if job.get("name") in GATES and result:
                seen.setdefault(job["name"], result)
        if deploy is None:
            deploys = {j["name"]: verdict(j) for j in jobs if j.get("name") in DEPLOYS}
            if "red" in deploys.values():
                deploy = "red"
            elif deploys.get(DEPLOYS[-1]) == "passed":
                deploy = "passed"
        if deploy and len(seen) == len(GATES):
            break
    names = {GATES[job] for job, result in seen.items() if result == "red"}
    if deploy == "red" or names & DEPLOY_NEEDS:
        names.add("deployable")
    return names


def api(path: str) -> dict:
    done = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True, timeout=60)
    return json.loads(done.stdout)


def earlier_runs(repo: str, this_run: int):
    listed = api(f"repos/{repo}/actions/workflows/ci.yml/runs?branch=main&per_page=50")["workflow_runs"]
    for run in sorted(listed, key=lambda r: r["id"], reverse=True):
        # A fork's branch may be called main too: only this repository's own runs of main.
        if run["id"] < this_run and run["event"] in ("push", "workflow_dispatch", "schedule"):
            yield api(f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=50")["jobs"]


def main() -> None:
    try:
        names = owed(earlier_runs(os.environ["GITHUB_REPOSITORY"], int(os.environ["GITHUB_RUN_ID"])))
    except (subprocess.SubprocessError, OSError, KeyError, ValueError) as error:
        print(f"::warning::could not read earlier runs, so everything runs: {error}", file=sys.stderr)
        names = {*GATES.values(), "deployable"}
    for name in sorted(names):
        print(f"{name}=true")


if __name__ == "__main__":
    main()
