#!/usr/bin/env python3
"""Did a change to ci.yml touch what the macOS jobs are made of? Prints `changed=true|false`.

Every filter in ci.yml named `.github/workflows/ci.yml`, so editing any line of the pipeline,
a Gradle step or a Vercel deploy, started both iOS jobs: about an hour each on a macOS runner,
for a change that cannot affect them. What can: the two jobs themselves (`ios`, `ios-hornets`)
and the top of the file (triggers, concurrency, env, permissions). Those are compared with the
same text at the base commit; the rest of the file is not.

Anything that cannot be established (a base commit that cannot be fetched, a job that is not
found) prints `changed=true`: running too much is recoverable, a Mac job that was skipped by
mistake is a green check about untested code.

Usage: ci_mac_section_changed.py <base commit>
"""
import pathlib
import re
import subprocess
import sys

CI = pathlib.Path(".github/workflows/ci.yml")
MAC_JOBS = ("ios-tests", "ios", "ios-hornets")


def top(text: str) -> str:
    """Everything before `jobs:`: triggers, concurrency, env."""
    head, found, _ = text.partition("\njobs:\n")
    if not found:
        raise ValueError("no `jobs:` line")
    return head


def block(text: str, job: str) -> str:
    """The lines of one job, from `  job:` to the next job at the same indent."""
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l == f"  {job}:"), None)
    if start is None:
        raise ValueError(f"no job `{job}`")
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if re.match(r"  [A-Za-z0-9_-]+:\s*$", lines[i]):
            end = i
            break
    return "\n".join(lines[start:end])


def parts(text: str) -> list[str]:
    return [top(text), *(block(text, job) for job in MAC_JOBS)]


def changed(old: str, new: str) -> bool:
    try:
        return parts(old) != parts(new)
    except ValueError:
        return True


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if not base or set(base) == {"0"}:
            raise ValueError("no base commit")
        subprocess.run(["git", "fetch", "--depth=1", "origin", base], check=True, capture_output=True, timeout=120)
        shown = subprocess.run(["git", "show", f"{base}:{CI.as_posix()}"], check=True, capture_output=True, timeout=60)
        old = shown.stdout.decode("utf-8")  # never the console's code page: the file has em dashes
        result = changed(old.replace("\r\n", "\n"), CI.read_text(encoding="utf-8").replace("\r\n", "\n"))
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        print(f"::warning::could not compare ci.yml with its base, so the Mac jobs run: {error}", file=sys.stderr)
        result = True
    print(f"changed={'true' if result else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
