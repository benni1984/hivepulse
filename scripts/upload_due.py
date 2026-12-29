#!/usr/bin/env python3
"""Has an app changed since its last upload to the testers? (#772, #786)

One rule for both stores. Every upload leaves a tag - `play-alpha-<version code>` from
android-release.yml, `ios-v<version>-<build>` from testflight.yml - and the newest one is what the
testers have. Prints `due=true|false` and `version=<from the Play release notes>` for
nightly-upload.yml; the iPhone takes its version from Info.plist and ignores the latter.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

NOTES = "distribution/whatsnew/whatsnew-en-US"

#: tags: what an upload leaves behind, the last number is the one that counts up.
#: shipped: what ends up in the build. Tests and docs do not.
PLATFORMS = {
    "android": {
        "tags": re.compile(r"play-alpha-(\d+)"),
        "shipped": [
            "android/app/src/main", "android/app/build.gradle.kts", "android/app/proguard-rules.pro",
            "android/hornetkit/src/main", "android/hornetkit/build.gradle.kts",
            "android/build.gradle.kts", "android/settings.gradle.kts", "android/gradle.properties",
            "android/gradle",
        ],
    },
    "ios": {
        "tags": re.compile(r"ios-v[\d.]+-(\d+)"),
        "shipped": ["ios/HivePulse", "ios/Packages", "ios/project.yml"],
    },
}


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout


def last_upload(root, platform):
    found = [(int(match.group(1)), tag) for tag in git(root, "tag", "-l").split()
             if (match := PLATFORMS[platform]["tags"].fullmatch(tag))]
    return max(found)[1] if found else None


def due(root, platform):
    tag = last_upload(root, platform)
    shipped = PLATFORMS[platform]["shipped"]
    return tag is None or bool(git(root, "diff", "--name-only", tag, "HEAD", "--", *shipped).strip())


def version(root):
    head = (Path(root) / NOTES).read_text(encoding="utf-8-sig").splitlines()[0].strip()
    match = re.fullmatch(r"HivePulse (\d+\.\d+\.\d+)", head)
    if not match:
        raise SystemExit(f"{NOTES} starts with '{head}', not 'HivePulse <version>'")
    return match.group(1)


def main():
    platform = sys.argv[1]
    root = Path(__file__).resolve().parent.parent
    lines = f"due={'true' if due(root, platform) else 'false'}\nversion={version(root)}\n"
    print(f"last {platform} upload: {last_upload(root, platform) or 'none'}\n{lines}", end="")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(lines)
    return 0


if __name__ == "__main__":
    sys.exit(main())
