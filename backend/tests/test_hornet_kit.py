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
