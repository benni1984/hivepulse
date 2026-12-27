"""The hornet tracker on iPhone is a Swift package shared by HivePulse and the Asian Hornet Tracker.

A package cannot see the app, so a few values exist twice: the two amber tokens and the tour anchor
names. Neither app's tests can compare the copies (a test bundle that imports the package a second
time links it twice), so this reads both files and fails when they drift.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "ios/Packages/HornetKit/Sources/HornetKit"
THEME = ROOT / "ios/HivePulse/Theme/Theme.swift"
TOURS = ROOT / "ios/HivePulse/Services/Tours.swift"


def _hex(source: str, name: str) -> str:
    match = re.search(rf"static let {name}\s*=\s*Color\(hex:\s*0x([0-9A-Fa-f]{{6}})\)", source)
    assert match, f"{name} not found in Theme.swift"
    return match.group(1).upper()


def test_the_amber_tokens_match_the_apps_theme():
    theme = THEME.read_text(encoding="utf-8")
    package = (PACKAGE / "HornetKit.swift").read_text(encoding="utf-8")

    def channels(name: str) -> str:
        pattern = rf"{name}\s*=\s*Color\(red: 0x(\w\w) / 255, green: 0x(\w\w) / 255, blue: 0x(\w\w) / 255\)"
        match = re.search(pattern, package)
        assert match, f"{name} not found in HornetKit.swift"
        return "".join(match.groups()).upper()

    assert channels("amber") == _hex(theme, "hpAmber")
    assert channels("hornetAmberDark") == _hex(theme, "hpAmberDark")


def test_the_tour_anchors_match_the_apps_tours():
    package = (PACKAGE / "HornetKit.swift").read_text(encoding="utf-8")
    tours = TOURS.read_text(encoding="utf-8")
    for name in ("trapNew", "trapName", "trapRegister"):
        inside = re.search(rf'static let {name} = "([^"]+)"', package)
        outside = re.search(rf'static let {name} = "([^"]+)"', tours)
        assert inside and outside, f"{name} missing"
        assert inside.group(1) == outside.group(1), f"{name} drifted between HornetKit and Tours.swift"


def test_the_apps_hornet_files_are_all_in_the_package():
    """Nothing hornet-shaped may be left behind in the app: it would be a second copy."""
    # HornetBridge.swift is the one that belongs to the app: it is what the package asks of it.
    left = [p.name for p in (ROOT / "ios/HivePulse").rglob("Hornet*.swift") if p.name != "HornetBridge.swift"]
    assert left == [], f"hornet code left outside the package: {left}"


def test_the_standalone_app_reads_the_servers_error_shape():
    """The first copy read error.message; the backend sends detail (see APIErrorEnvelope)."""
    client = (PACKAGE / "HornetPublicClient.swift").read_text(encoding="utf-8")
    assert 'case detail' in client and "error.message" not in client.replace("`error.message`", "")


# ── Android: the :hornetkit library, shared by the HivePulse app and the Hornet Tracker app ──

ANDROID = ROOT / "android"
API = "app/src/main/java/com/hivepulse/app/data/api"


def _endpoints(source: str) -> set[tuple[str, str, str]]:
    """(verb, path, function) of every Retrofit call in a source that mentions hornets/."""
    found = set()
    pattern = re.compile(r'@(GET|POST)\("(hornets/[^"]*)"\)\s*suspend fun (\w+)')
    for verb, path, name in pattern.findall(source):
        found.add((verb, path, name))
    return found


def test_the_hornet_api_of_the_library_matches_the_apps_api_service():
    """HivePulse reads the tracker through `ApiService` (its tests mock that), the standalone app
    through `HornetApi`. Two lists of the same thirteen endpoints; a path changed in one and not
    the other would break only one of the apps."""
    library = _endpoints((ANDROID / "hornetkit/src/main/java/com/hivepulse/app/data/api/HornetApi.kt")
                         .read_text(encoding="utf-8"))
    app = _endpoints((ANDROID / API / "ApiService.kt").read_text(encoding="utf-8"))
    assert len(library) == 13, f"HornetApi lost an endpoint: {sorted(library)}"
    assert library == app, f"only in the library: {sorted(library - app)}; only in the app: {sorted(app - library)}"


def test_the_android_colours_match_the_apps_theme():
    theme = (ANDROID / "app/src/main/java/com/hivepulse/app/ui/theme/Color.kt").read_text(encoding="utf-8")
    kit = (ANDROID / "hornetkit/src/main/java/com/hivepulse/hornetkit/HornetKit.kt").read_text(encoding="utf-8")

    def value(source: str, name: str) -> str:
        match = re.search(rf"val {name}\s*=\s*Color\(0x([0-9A-Fa-f]{{8}})\)", source)
        assert match, f"{name} not found"
        return match.group(1).upper()

    assert value(kit, "HornetAmber") == value(theme, "Amber500")
    assert value(kit, "HornetStone200") == value(theme, "Stone200")


def test_no_hornet_screen_is_left_in_the_android_app():
    left = [p.name for p in (ANDROID / "app/src/main/java").rglob("Hornet*.kt")
            if p.name != "HornetModule.kt"]
    assert left == [], f"hornet code left outside the library: {left}"


def test_the_standalone_android_app_has_its_own_id_and_no_account_code():
    gradle = (ANDROID / "hornets/build.gradle.kts").read_text(encoding="utf-8")
    assert 'applicationId = "com.hivepulse.hornets"' in gradle
    # It must stay small and without an account: nothing of the paying/signing-in app may leak in.
    for forbidden in ("revenuecat", "sentry", "credentials", "firebase", "room-runtime", "mlkit"):
        assert forbidden not in gradle.lower(), f"{forbidden} has no place in the Hornet Tracker app"
    manifest = (ANDROID / "hornets/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert "CAMERA" not in manifest and "POST_NOTIFICATIONS" not in manifest


def test_the_standalone_apps_are_named_like_the_tab_in_every_language():
    """The launcher name is the short label (CLAUDE.md, "The hornet tracker's name"): the iPhone
    app's InfoPlist.strings must say the same as the Android app_name and the tab."""
    tabs = {"en": "Hornets", "de": "Hornissen", "fr": "Frelons", "es": "Avispones", "pl": "Szerszenie"}
    for locale, name in tabs.items():
        plist = (ROOT / f"ios/HornetTracker/Resources/{locale}.lproj/InfoPlist.strings").read_text(encoding="utf-8")
        assert f'"CFBundleDisplayName" = "{name}";' in plist, f"{locale}: iPhone display name"
        folder = "values" if locale == "en" else f"values-{locale}"
        android = (ROOT / f"android/hornets/src/main/res/{folder}/strings.xml").read_text(encoding="utf-8")
        assert f'<string name="app_name">{name}</string>' in android, f"{locale}: Android app name"
