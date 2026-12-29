#!/usr/bin/env python3
"""Waits for CI on the commit a store upload is about, and refuses the upload unless it passed.

    python3 scripts/check_commit_green.py "iOS build & test" "Backend (pytest)"

The names are jobs of ci.yml. GH_TOKEN, GITHUB_REPOSITORY and GITHUB_SHA come from the workflow.

Not knowing is a refusal: an upload cannot be taken back. TestFlight starts on the same push as CI,
so the answer is usually "not yet", and this waits. A cancelled job or a missing run gets some
minutes, because ios-runner-retry.yml starts a stranded job again after the run has ended.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

POLL = 60
GRACE = 20 * 60
DEADLINE = 150 * 60
IOS_SUMMARY = "iOS build & test"
IOS_PART = "iOS tests ("


def github_get(path):
    request = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def job_states(repo, sha, names, get):
    """name -> passed, failed, running, cancelled or missing. The newest run with the job decides."""
    runs = get(f"/repos/{repo}/actions/workflows/ci.yml/runs?head_sha={sha}&per_page=50")["workflow_runs"]
    runs = sorted(runs, key=lambda run: run["created_at"], reverse=True)
    states = {}
    for run in runs:
        if len(states) == len(names):
            break
        jobs = get(f"/repos/{repo}/actions/runs/{run['id']}/jobs?filter=latest&per_page=100")["jobs"]
        for job in jobs:
            name = job["name"]
            if name not in names or name in states:
                continue
            if job["status"] != "completed":
                states[name] = "running"
            elif job["conclusion"] == "success":
                states[name] = "passed"
            elif job["conclusion"] == "cancelled":
                states[name] = "cancelled"
            else:
                states[name] = "failed"
        # The iOS summary job fails when one of its parts never got a runner. That is the stranded
        # case ios-runner-retry.yml starts again, so it counts as cancelled, not as a red test.
        ends = [j.get("conclusion") for j in jobs if j["name"].startswith(IOS_PART)]
        if states.get(IOS_SUMMARY) == "failed" and "cancelled" in ends and "failure" not in ends:
            states[IOS_SUMMARY] = "cancelled"
        # A run still going may not list all its jobs yet; an older run must not answer for it.
        if run["status"] != "completed":
            for name in names:
                states.setdefault(name, "running")
    return {name: states.get(name, "missing") for name in names}


def wait(repo, sha, names, get=github_get, clock=time.monotonic, sleep=time.sleep):
    """True when every job passed."""
    start = clock()
    unsettled_since = None
    while True:
        try:
            states = job_states(repo, sha, names, get)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            print(f"GitHub did not answer ({type(error).__name__}), asking again.", flush=True)
            states = None

        now = clock()
        if states is not None:
            print(", ".join(f"{name}: {state}" for name, state in states.items()), flush=True)
            values = set(states.values())
            if values == {"passed"}:
                return True
            if "failed" in values:
                return False
            if values & {"cancelled", "missing"} and "running" not in values:
                unsettled_since = now if unsettled_since is None else unsettled_since
                if now - unsettled_since >= GRACE:
                    return False
            else:
                unsettled_since = None

        if now - start >= DEADLINE:
            return False
        sleep(POLL)


def main(argv):
    names = argv[1:]
    if not names:
        print("usage: check_commit_green.py JOB [JOB ...]", file=sys.stderr)
        return 2
    repo, sha = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_SHA"]
    if wait(repo, sha, names):
        print(f"CI passed on {sha}.")
        return 0
    print(f"::error title=Not uploading::CI has not passed on {sha}. Fix or re-run the CI job, "
          "then start this workflow again.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
