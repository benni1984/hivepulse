"""The two release workflows of the standalone Hornet Tracker apps.

They are copies of testflight.yml and android-release.yml, and a copy is where the old app's name
survives: a TestFlight upload that signs com.hivepulse.app, or a Play upload to HivePulse's package,
would go to the wrong app, and nothing in the log would say so until the store refused it. Both are
started by hand only; neither may publish on a push, because the apps do not exist in the consoles
until somebody creates them (docs/hornet-apps.md).
"""
import re
from pathlib import Path

import yaml

from tests.actions_expand import expanded

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
IOS = (WORKFLOWS / "hornets-testflight.yml").read_text(encoding="utf-8")
ANDROID = (WORKFLOWS / "android-hornets-release.yml").read_text(encoding="utf-8")
# The same job with the shared actions written out, comments gone.
ANDROID_STEPS = yaml.safe_dump(expanded(yaml.safe_load(ANDROID)["jobs"]["bundle"]["steps"]),
                               width=10_000, allow_unicode=True)
HIVEPULSE_IOS = (WORKFLOWS / "testflight.yml").read_text(encoding="utf-8")
PROJECT = (ROOT / "ios/project.yml").read_text(encoding="utf-8")
LOCALES = ["de-DE", "en-US", "fr-FR", "es-ES", "pl-PL"]


def _triggers(text: str) -> dict:
    parsed = yaml.safe_load(text)
    return parsed.get("on") or parsed.get(True)  # PyYAML reads a bare `on:` as the boolean True


def _code(text: str) -> str:
    """The workflow without its comment lines, so a comment explaining a rule cannot trip it."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


def test_both_workflows_are_valid_yaml_and_started_by_hand_only():
    for text in (IOS, ANDROID):
        triggers = _triggers(text)
        assert set(triggers) == {"workflow_dispatch"}, f"must not run on a push: {set(triggers)}"


def test_the_ios_workflow_builds_and_signs_the_tracker_not_hivepulse():
    code = _code(IOS)
    assert "-scheme HornetTracker" in code
    assert "com.hivepulse.hornets" in code
    assert "com.hivepulse.app" not in code, "the HivePulse bundle id is still in the Hornet Tracker workflow"
    assert "HivePulse.xcarchive" not in code
    assert "SENTRY" not in code and "REVENUECAT" not in code


def test_the_ios_profile_travels_the_same_way_as_in_testflight_yml():
    command = IOS[IOS.index("xcodebuild archive"):IOS.index("MARKETING_VERSION=")]
    assert "PROVISIONING_PROFILE_SPECIFIER" not in command, "a global profile reaches the Swift packages' bundles"
    assert re.search(r'APP_PROFILE_NAME="\$PROFILE_NAME"', command)
    tracker = PROJECT[PROJECT.index("  HornetTracker:"):PROJECT.index("  HornetTrackerUITests:")]
    assert 'PROVISIONING_PROFILE_SPECIFIER: "$(APP_PROFILE_NAME)"' in tracker
    assert "MARKETING_VERSION" in tracker


def test_the_ios_workflow_never_puts_secrets_in_an_if():
    """A `secrets` name in `if:` makes GitHub reject the whole file with no job and no log (#488)."""
    for text in (IOS, ANDROID):
        for line in _code(text).splitlines():
            if line.strip().startswith("if:"):
                assert not re.search(r"(?<!steps\.)\bsecrets\.", line), line


def test_the_android_workflow_builds_the_tracker_module_and_uploads_to_its_package():
    code = ANDROID_STEPS
    assert ":hornets:bundleRelease" in code
    assert "packageName: com.hivepulse.hornets" in code
    assert "whatsNewDirectory: distribution/whatsnew-hornets" in code
    assert "com.hivepulse.app" not in code
    assert "outputs/bundle/release/app-release.aab" not in code, "that is HivePulse's bundle"
    assert ":app:" not in code
    for forbidden in ("SENTRY", "REVENUECAT", "NDK_VERSION"):
        assert forbidden not in code


def test_both_platforms_tag_with_their_own_prefix_so_they_cannot_collide_with_hivepulse():
    assert 'tag="hornets-ios-v$VERSION"' in IOS
    assert "PREFIX: hornets-android-v\n" in ANDROID_STEPS
    assert 'tag="v$VERSION"' not in IOS + ANDROID


def test_the_release_notes_exist_fit_and_name_the_app_and_one_version():
    folder = ROOT / "distribution/whatsnew-hornets"
    heads = set()
    for locale in LOCALES:
        text = (folder / f"whatsnew-{locale}").read_text(encoding="utf-8")
        assert 0 < len(text) <= 500, f"{locale}: {len(text)} characters (Play allows 500)"
        heads.add(text.splitlines()[0])
    assert heads == {"Hornet Tracker 1.0.0"}, heads
    # and the workflow compares against exactly that wording
    step = next(s for s in expanded(yaml.safe_load(ANDROID)["jobs"]["bundle"]["steps"])
                if "release notes exist" in s.get("name", ""))
    assert step["env"]["APP_TITLE"] == "Hornet Tracker"
    assert '"$APP_TITLE $VERSION_NAME"' in step["run"]


def test_the_android_module_signs_with_the_upload_key_only_when_it_is_given():
    gradle = (ROOT / "android/hornets/build.gradle.kts").read_text(encoding="utf-8")
    assert "if (keystoreFile != null)" in gradle
    assert "ANDROID_KEYSTORE_PASSWORD" in gradle and "signingConfig = signingConfigs.findByName" in gradle


def test_hivepulses_own_testflight_runs_when_the_hornet_package_changes():
    """The Hornets tab of HivePulse is made of the package; a change there is a change to the app."""
    due = (ROOT / "scripts/upload_due.py").read_text(encoding="utf-8")
    assert '"ios/Packages"' in due, "the night would not upload a change to the package"


def test_the_tracker_lists_all_four_orientations_or_app_store_connect_refuses_the_upload():
    """The first TestFlight run archived and signed, then Apple rejected the upload: a build for iPad
    (TARGETED_DEVICE_FAMILY is 1,2) must name all four orientations to support iPad multitasking."""
    import plistlib

    plist = plistlib.loads((ROOT / "ios/HornetTracker/Resources/Info.plist").read_bytes())
    assert set(plist["UISupportedInterfaceOrientations"]) == {
        "UIInterfaceOrientationPortrait",
        "UIInterfaceOrientationPortraitUpsideDown",
        "UIInterfaceOrientationLandscapeLeft",
        "UIInterfaceOrientationLandscapeRight",
    }


def test_the_hivepulse_iphone_build_is_tagged_after_the_upload():
    steps = yaml.safe_load(HIVEPULSE_IOS)["jobs"]["upload"]["steps"]
    names = [s.get("name", "") for s in steps]
    tag = names.index("Tag the commit this build was made from")

    assert names.index("Export and upload to App Store Connect") < tag
    assert 'tag="ios-v$VERSION-$BUILD_NUMBER"' in steps[tag]["run"]
    assert yaml.safe_load(HIVEPULSE_IOS)["jobs"]["upload"]["permissions"] == {"contents": "write"}
