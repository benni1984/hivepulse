#!/usr/bin/env python3
"""Puts the real Firebase config into the Android app before a release build (#835).

The repository is public and keeps a placeholder in android/app/google-services.json; the real
file is the GitHub secret ANDROID_GOOGLE_SERVICES_JSON. A build with the placeholder works and
looks fine, but no phone ever gets a push token, so a missing or wrong secret stops the release.

Nothing of the file's content is printed.
"""
import json
import os
import sys
from pathlib import Path

VARIABLE = "ANDROID_GOOGLE_SERVICES_JSON"
PACKAGE = "com.hivepulse.app"
TARGET = Path(__file__).resolve().parents[1] / "android" / "app" / "google-services.json"


def problem_with(text: str) -> str | None:
    """Why this is not the config to release with, or None."""
    if not text.strip():
        return f"{VARIABLE} is empty: add the GitHub secret (docs/push-setup.md)."
    if "private_key" in text:
        return f"{VARIABLE} holds a private key: that is the service account file, not google-services.json."
    try:
        config = json.loads(text)
        project = config["project_info"]["project_id"]
        packages = [c["client_info"]["android_client_info"]["package_name"] for c in config["client"]]
    except (ValueError, KeyError, TypeError):
        return f"{VARIABLE} is not a google-services.json."
    if "placeholder" in project:
        return f"{VARIABLE} is the placeholder file."
    if PACKAGE not in packages:
        return f"{VARIABLE} has no app {PACKAGE}."
    return None


def main(target: Path = TARGET) -> int:
    text = os.environ.get(VARIABLE, "")
    problem = problem_with(text)
    if problem:
        print(f"::error::{problem}", file=sys.stderr)
        return 1
    target.write_text(text, encoding="utf-8")
    print("google-services.json written from the secret.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
