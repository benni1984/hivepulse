#!/usr/bin/env python3
"""Raises the HivePulse version everywhere a release reads it: `raise_version.py 1.2.0` (#832).

The iPhone's Info.plist, the first line of the five Play release notes and the store listing's
"What's New". The texts below those lines are still the old ones; "Release" drafts them.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLIST = "ios/HivePulse/Resources/Info.plist"
LISTING = "docs/store-listing.md"
LOCALES = ("de-DE", "en-US", "es-ES", "fr-FR", "pl-PL")


def replace(path, pattern, new):
    text = path.read_bytes().decode("utf-8")  # bytes: the line endings stay as they are
    changed, count = re.subn(pattern, lambda m: m.group(1) + new + m.group(2), text, count=1)
    if not count:
        raise SystemExit(f"{path.name}: no version found to raise")
    path.write_bytes(changed.encode("utf-8"))


def raise_version(new, root=ROOT):
    if not re.fullmatch(r"\d+\.\d+\.\d+", new):
        raise SystemExit(f"'{new}' is not a version like 1.2.0")
    plist = root / PLIST
    pattern = r"(<key>CFBundleShortVersionString</key>\s*<string>)[0-9.]+(</string>)"
    old = re.search(pattern.replace("[0-9.]+(", "([0-9.]+)("), plist.read_text(encoding="utf-8")).group(2)
    if tuple(map(int, new.split("."))) <= tuple(map(int, old.split("."))):
        raise SystemExit(f"{new} is not higher than {old}")
    replace(plist, pattern, new)
    for locale in LOCALES:
        replace(root / f"distribution/whatsnew/whatsnew-{locale}", r"\A(\ufeff?HivePulse )[0-9.]+()", new)
    replace(root / LISTING, r"(The release this describes is \*\*)[0-9.]+(\*\*)", new)


if __name__ == "__main__":
    raise_version(sys.argv[1])
