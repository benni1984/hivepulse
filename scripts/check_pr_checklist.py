#!/usr/bin/env python3
"""The pull request checklist: what a change needs besides the code, checked where it is made.

CLAUDE.md lists what every user-visible change ships with (release notes, a help page, a row in
features.md, both apps together, an issue). Nobody remembers all of it on the fifth pull request
of the day, so this says what is missing while the pull request is open. A rule that does not
fit a change is answered with one line in the description, with a reason:

    Release notes: skip - a typo in a label
    Docs: skip - no new feature
    News: skip - nothing a beekeeper would notice
    Other platform: skip - the iPhone has no such screen
    Issue: none - the screenshot bot

It prints what is missing as GitHub annotations and exits 1; with nothing missing it exits 0.
The inputs come from environment variables (the title and body are free text and are never put
into a shell command line): PR_TITLE, PR_BODY, PR_AUTHOR, PR_LABELS (comma separated) and
PR_FILES (one path per line).
"""
import os
import re
import sys

ISSUE = re.compile(r"\b(fix(es|ed)?|close[sd]?|resolve[sd]?|refs?|see)\s+#\d+", re.I)

# What a beekeeper reads: the English strings of all three clients.
USER_TEXT = (
    "messages/en.json",
    "android/app/src/main/res/values/strings.xml",
    "ios/HivePulse/Resources/en.lproj/Localizable.strings",
)
RELEASE_NOTES = "lib/releaseNotes.ts"
NEWS_DRAFTS = "docs/news-drafts/"
DOCS = ("docs/features.md", "app/[locale]/help/")
ANDROID = "android/app/src/main/"
IOS = "ios/HivePulse/"
IOS_NOT_CODE = ("ios/HivePulse/Resources/",)


def skipped(body: str, key: str) -> bool:
    """`Key: skip - reason`: the word, then something that is a reason and not a bare dash."""
    return bool(re.search(rf"(?im)^\s*{re.escape(key)}:\s*(skip|none|not needed)\W+\w.{{3,}}", body))


def problems(title: str, body: str, author: str, labels: set[str], files: list[str]) -> list[str]:
    found: list[str] = []
    bot = author.endswith("[bot]") or title.startswith("chore(screenshots)")

    if not bot and not ISSUE.search(body) and not skipped(body, "Issue"):
        found.append(
            "No issue is linked. Every change has one: write `Fixes #n` (or `Refs #n`) in the "
            "description, or `Issue: none - <reason>`."
        )

    changed_text = [f for f in files if f in USER_TEXT]
    if changed_text and RELEASE_NOTES not in files and not skipped(body, "Release notes"):
        found.append(
            f"User-visible text changed ({changed_text[0]}) but {RELEASE_NOTES} did not. Add the "
            "release-notes entry, or write `Release notes: skip - <reason>`."
        )

    if "feature" in labels and not any(f == DOCS[0] or f.startswith(DOCS[1]) for f in files) and not skipped(body, "Docs"):
        found.append(
            "A feature needs a row in docs/features.md or a help page. Add it, or write "
            "`Docs: skip - <reason>`."
        )

    drafted = any(f.startswith(NEWS_DRAFTS) and f.endswith(".json") for f in files)
    if RELEASE_NOTES in files and not drafted and not skipped(body, "News"):
        found.append(
            f"A release note without a news entry. Add a file to {NEWS_DRAFTS} (see its README), "
            "or write `News: skip - <reason>`."
        )

    android = [f for f in files if f.startswith(ANDROID) and "/test/" not in f]
    ios = [f for f in files if f.startswith(IOS) and not f.startswith(IOS_NOT_CODE)]
    if bool(android) != bool(ios) and not skipped(body, "Other platform"):
        side, other = ("Android", "the iPhone app") if android else ("The iPhone app", "Android")
        found.append(
            f"{side} changed and {other} did not. The two apps change together: do the other one, "
            "or write `Other platform: skip - <reason>`."
        )
    return found


def main() -> int:
    env = os.environ.get
    labels = {l.strip() for l in env("PR_LABELS", "").split(",") if l.strip()}
    files = [f for f in env("PR_FILES", "").splitlines() if f.strip()]
    missing = problems(env("PR_TITLE", ""), env("PR_BODY", "") or "", env("PR_AUTHOR", ""), labels, files)
    for line in missing:
        print(f"::error title=Pull request checklist::{line}")
    if not missing:
        print("The checklist is complete.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
