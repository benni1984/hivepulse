"""Take over what the open screenshot pull request has already retaken.

The "Update help page screenshots" workflow starts after every green CI on main. As long as its pull
request was not merged, main still looked stale, so the same pictures were taken again after every
merge. This puts the pictures and manifest entries of that branch into the working tree first: the
freshness check then only names what changed since, and the new pull request still holds both.

Only what the branch changed is taken, and only where main did not change it in the meantime, so a
picture or an entry that moved on main is never put back.

    python scripts/carry_open_screenshot_pr.py origin/chore/auto-screenshots
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PICTURES = "public/docs/screenshots"
MANIFEST = "docs/screenshot-manifest.json"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout


def _exists(repo: Path, ref: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
                          capture_output=True).returncode == 0


def _changed(repo: Path, old: str, new: str) -> set[str]:
    return set(_git(repo, "diff", "--name-only", "--no-renames", old, new, "--", PICTURES).split("\n")) - {""}


def carry(repo: Path, ref: str) -> None:
    if not _exists(repo, ref):
        print(f"no {ref}: nothing is waiting")
        return
    base = _git(repo, "merge-base", "HEAD", ref).strip()

    for name in sorted(_changed(repo, base, ref) - _changed(repo, base, "HEAD")):
        if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{ref}:{name}"],
                          capture_output=True).returncode == 0:
            _git(repo, "checkout", ref, "--", name)
        else:
            (repo / name).unlink(missing_ok=True)
        print(f"carried {name}")

    def manifest(at: str) -> dict:
        return json.loads(_git(repo, "show", f"{at}:{MANIFEST}"))

    before, waiting, current = manifest(base), manifest(ref), manifest("HEAD")
    for platform, entry in waiting.items():
        if entry != before.get(platform) and current.get(platform) == before.get(platform):
            current[platform] = entry
            print(f"carried the manifest entry of {platform}")
    (repo / MANIFEST).write_text(json.dumps(current, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    carry(Path(__file__).resolve().parents[1], sys.argv[1])
