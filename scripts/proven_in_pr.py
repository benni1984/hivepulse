#!/usr/bin/env python3
"""Which Mac jobs did the pull request behind this push already run on exactly these files?

A merge to main repeated the iOS jobs (about 45 minutes on a macOS runner) on files the pull
request had just tested: the squash commit holds the same iOS tree as the head of the pull
request whenever nothing else touched it in between. So for each Mac job, this prints
`<name>=true` when all of these hold, and nothing otherwise:

  * the push is the squash commit of one pull request, and that pull request's CI run on its head
    commit has the job really run and passed (a skip notice or a stranded job proves nothing),
  * every path the job's filter looks at is byte-for-byte the same in the head commit and here.

Anything that cannot be established means "not proven", and the job runs. The caller (ci.yml)
also runs the job when it is owed from an earlier red run on main: a proof does not pay that debt.

Needs GH_TOKEN, GITHUB_REPOSITORY and GITHUB_SHA, and a checkout of this commit.
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("owed_jobs", HERE / "owed_jobs.py")
owed_jobs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(owed_jobs)

# filter output -> (job name in ci.yml, the paths its filter in ci.yml looks at).
# backend/tests/test_ci_proven_in_pr.py keeps these lists equal to the filters, plus ci.yml
# itself, which a proof compares as a whole file (stricter than the filters).
MAC_JOBS = {
    "ios": (
        "iOS build & test",
        [
            "ios/HivePulse",
            "ios/HivePulseTests",
            "ios/HivePulseUITests",
            "ios/HivePulse.xcodeproj",
            "ios/Packages",
            "ios/project.yml",
            ".github/workflows/ci.yml",
            "scripts/check_ios_sdk.sh",
            ".github/actions/setup-xcode-project",
        ],
    ),
    "ios_hornets": (
        "iOS Hornet Tracker build & test",
        [
            "ios/Packages",
            "ios/HornetTracker",
            "ios/HornetTrackerUITests",
            "ios/project.yml",
            "ios/HivePulse/Resources",
            ".github/workflows/ci.yml",
            "scripts/check_ios_sdk.sh",
            ".github/actions/setup-xcode-project",
        ],
    ),
}


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, timeout=120)
    return done.stdout.strip() if done.returncode == 0 else ""


def fingerprint(ref: str, paths: list[str]) -> list[str]:
    """The object id of every path at `ref`; '-' where it does not exist."""
    return [git("rev-parse", "--verify", "-q", f"{ref}:{path}") or "-" for path in paths]


def same_files(here: str, there: str, paths: list[str]) -> bool:
    mine = fingerprint(here, paths)
    # A path that is missing in both is equal, but a ref that could not be read at all is not.
    return bool(there) and mine == fingerprint(there, paths) and any(p != "-" for p in mine)


def api(path: str):
    done = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True, timeout=60)
    return json.loads(done.stdout)


def pull_request_head(repo: str, sha: str) -> str | None:
    """Head commit of the one pull request this commit squashed, or None."""
    pulls = [p for p in api(f"repos/{repo}/commits/{sha}/pulls") if p.get("merged_at")]
    return pulls[0]["head"]["sha"] if len(pulls) == 1 else None


def job_passed(repo: str, head: str, job_name: str) -> bool:
    runs = api(f"repos/{repo}/actions/workflows/ci.yml/runs?head_sha={head}&event=pull_request&per_page=20")
    for run in sorted(runs["workflow_runs"], key=lambda r: r["id"], reverse=True):
        jobs = api(f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=50")["jobs"]
        verdicts = [owed_jobs.verdict(j) for j in jobs if j.get("name") == job_name]
        if verdicts:
            return verdicts[0] == "passed"
    return False


def proven(repo: str, sha: str) -> list[str]:
    head = pull_request_head(repo, sha)
    if not head:
        return []
    # The head commit is still fetchable after a squash merge; a depth of one is enough for trees.
    fetched = subprocess.run(
        ["git", "fetch", "--depth=1", "origin", head], capture_output=True, text=True, timeout=120
    )
    if fetched.returncode != 0:
        return []
    names = []
    for name, (job_name, paths) in MAC_JOBS.items():
        if same_files(sha, "FETCH_HEAD", paths) and job_passed(repo, head, job_name):
            names.append(name)
    return names


def main() -> None:
    try:
        names = proven(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_SHA"])
    except (subprocess.SubprocessError, OSError, KeyError, ValueError) as error:
        print(f"::warning::could not tell what the pull request proved, so the jobs run: {error}", file=sys.stderr)
        names = []
    for name in names:
        print(f"{name}=true")


if __name__ == "__main__":
    main()
