#!/usr/bin/env python3
"""Will the run for a newer commit deploy, so that this one may step aside? Prints yes or no.

A deploy job that finds main has moved must not overwrite what is newer. It may only leave the
deploy to the newer run if that run is going to deploy: a run whose commits touch nothing in the
`deployable` filter skips its deploy jobs, and until #622 that meant nobody deployed at all.

Usage: newer_run_will_deploy.py <this run's sha> <tip of main>
"""
import re
import subprocess
import sys
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"


def deployable_patterns(workflow: str) -> list[str]:
    """The `deployable` list of the paths filter, read from the workflow so there is only one."""
    lines = workflow.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "deployable:" and line.startswith(" " * 12))
    patterns = []
    for line in lines[start + 1:]:
        entry = re.match(r"\s+- '([^']+)'\s*$", line)
        if entry:
            patterns.append(entry.group(1))
        elif not line.strip().startswith("#"):
            break
    if not patterns:
        raise ValueError("the deployable filter is empty or no longer where it was")
    return patterns


def touches_deployable(changed: list[str], patterns: list[str]) -> bool:
    """The filter only uses two shapes: `directory/**` and a file's exact path."""
    return any(
        path.startswith(pattern[:-2]) if pattern.endswith("/**") else path == pattern
        for path in changed
        for pattern in patterns
    )


def main(this_sha: str, tip: str) -> None:
    changed = subprocess.run(
        ["git", "diff", "--name-only", this_sha, tip], capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    patterns = deployable_patterns(WORKFLOW.read_text(encoding="utf-8"))
    print("yes" if touches_deployable(changed, patterns) else "no")


if __name__ == "__main__":
    main(*sys.argv[1:3])
