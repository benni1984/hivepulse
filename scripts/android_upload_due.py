#!/usr/bin/env python3
"""Has the Android app changed since the last upload to the closed test? (#772)

android-release.yml marks every upload to `alpha` with a tag `play-alpha-<version code>`. This
prints `due=true|false` and `version=<from the release notes>` for android-nightly.yml.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

PREFIX = "play-alpha-"
NOTES = "distribution/whatsnew/whatsnew-en-US"
#: What ends up in the bundle. Tests and docs do not.
SHIPPED = [
    "android/app/src/main", "android/app/build.gradle.kts", "android/app/proguard-rules.pro",
    "android/hornetkit/src/main", "android/hornetkit/build.gradle.kts",
    "android/build.gradle.kts", "android/settings.gradle.kts", "android/gradle.properties",
    "android/gradle",
]


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout


def last_upload(root):
    codes = [int(tag[len(PREFIX):]) for tag in git(root, "tag", "-l", PREFIX + "*").split()
             if tag[len(PREFIX):].isdigit()]
    return f"{PREFIX}{max(codes)}" if codes else None


def due(root):
    tag = last_upload(root)
    return tag is None or bool(git(root, "diff", "--name-only", tag, "HEAD", "--", *SHIPPED).strip())


def version(root):
    head = (Path(root) / NOTES).read_text(encoding="utf-8-sig").splitlines()[0].strip()
    match = re.fullmatch(r"HivePulse (\d+\.\d+\.\d+)", head)
    if not match:
        raise SystemExit(f"{NOTES} starts with '{head}', not 'HivePulse <version>'")
    return match.group(1)


def main():
    root = Path(__file__).resolve().parent.parent
    lines = f"due={'true' if due(root) else 'false'}\nversion={version(root)}\n"
    print(f"last upload: {last_upload(root) or 'none'}\n{lines}", end="")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(lines)
    return 0


if __name__ == "__main__":
    sys.exit(main())
