#!/usr/bin/env python3
"""Is the version in Info.plist still allowed to be uploaded to TestFlight?

App Store Connect refuses a build whose version is not higher than the newest version Apple has
already approved ("the train is closed"). The refusal came back after the whole macOS job had
signed and archived, and five TestFlight runs in one week ended that way. This asks first, on a
Linux runner, and says in one line what to bump.

It fails only when it is sure: the plist version is not higher than a version of the app that
is already out. Anything it cannot establish (no secrets, the API unreachable, an answer in a
shape it does not know) is a warning and a pass, because a check that blocks an upload by
mistake is worse than the failure it was written to catch.

Needs ASC_KEY_ID, ASC_ISSUER_ID and ASC_KEY_P8 (the App Store Connect API key the upload already
uses) and PyJWT with cryptography. The Apple side of the rule is read from Apple's documentation
and the failed runs, and has not been seen against the live API yet.
"""
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLIST = ROOT / "ios/HivePulse/Resources/Info.plist"
API = "https://api.appstoreconnect.apple.com"

# A version in one of these states has been approved at least once, so Apple will not take a
# build with the same or a lower number into TestFlight any more.
CLOSED_STATES = {
    "READY_FOR_SALE",
    "REPLACED_WITH_NEW_VERSION",
    "REMOVED_FROM_SALE",
    "DEVELOPER_REMOVED_FROM_SALE",
    "PENDING_APPLE_RELEASE",
    "PENDING_DEVELOPER_RELEASE",
}


def version_key(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.strip().split("."))


def plist_version(plist: pathlib.Path = PLIST) -> str:
    found = re.search(r"<key>CFBundleShortVersionString</key>\s*<string>([0-9.]+)</string>", plist.read_text("utf-8"))
    if not found:
        raise ValueError("no CFBundleShortVersionString in " + str(plist))
    return found.group(1)


def newest_closed(versions: list[dict]) -> str | None:
    """`versions` are the `appStoreVersions` of the API: {"attributes": {"versionString", "appStoreState"}}."""
    closed = [
        v["attributes"]["versionString"]
        for v in versions
        if v.get("attributes", {}).get("appStoreState") in CLOSED_STATES
    ]
    return max(closed, key=version_key) if closed else None


def verdict(ours: str, versions: list[dict]) -> tuple[bool, str]:
    """(allowed, one line saying why)."""
    closed = newest_closed(versions)
    if closed is None:
        return True, f"{ours}: no approved version of the app yet, so the train is open."
    if version_key(ours) > version_key(closed):
        return True, f"{ours} is higher than {closed}, the newest approved version."
    return False, (
        f"Info.plist says {ours}, but {closed} is already approved: App Store Connect will refuse the "
        f"upload because that train is closed. Raise CFBundleShortVersionString above {closed} "
        f"in ios/HivePulse/Resources/Info.plist (and the release notes that test_release_notes_match_version reads)."
    )


def token(key_id: str, issuer: str, p8: str) -> str:
    import jwt  # PyJWT; imported here so the rule above can be tested without it

    now = int(time.time())
    claims = {"iss": issuer, "iat": now, "exp": now + 600, "aud": "appstoreconnect-v1"}
    return jwt.encode(claims, p8, algorithm="ES256", headers={"kid": key_id, "typ": "JWT"})


def get(path: str, bearer: str, **query) -> dict:
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {bearer}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def appstore_versions(bearer: str, bundle_id: str) -> list[dict]:
    apps = get("/v1/apps", bearer, **{"filter[bundleId]": bundle_id})["data"]
    if len(apps) != 1:
        raise ValueError(f"expected one app for {bundle_id}, App Store Connect listed {len(apps)}")
    return get(f"/v1/apps/{apps[0]['id']}/appStoreVersions", bearer, **{"filter[platform]": "IOS", "limit": "200"})["data"]


def main() -> int:
    bundle_id = sys.argv[1] if len(sys.argv) > 1 else "com.hivepulse.app"
    try:
        ours = plist_version()
        key_id, issuer, p8 = (os.environ[n] for n in ("ASC_KEY_ID", "ASC_ISSUER_ID", "ASC_KEY_P8"))
        versions = appstore_versions(token(key_id, issuer, p8), bundle_id)
        allowed, line = verdict(ours, versions)
    except Exception as error:  # noqa: BLE001 - unknown means pass, see the docstring
        print(f"::warning title=TestFlight version not checked::{type(error).__name__}: {error}")
        return 0
    if allowed:
        print(line)
        return 0
    print(f"::error title=TestFlight would refuse this version::{line}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
