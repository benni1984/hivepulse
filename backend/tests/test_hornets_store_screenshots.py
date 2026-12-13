"""The Hornet Tracker's App Store pictures: a workflow, a UI test and a mock that must agree.

Nothing here runs a simulator. It pins the wiring that a typo would break without a word: the test
class the workflow names exists, the mock is only reached by its launch argument, the picture names
the workflow collects are the ones the test writes, and the artifacts cannot be mistaken for
HivePulse's own.
"""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "hornets-ios-store-screenshots.yml"
UI_TEST = ROOT / "ios" / "HornetTrackerUITests" / "HornetTrackerScreenshotUITests.swift"
MOCK = ROOT / "ios" / "HornetTracker" / "StoreMockData.swift"
APP = ROOT / "ios" / "HornetTracker" / "HornetTrackerApp.swift"


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_it_is_started_by_hand_only():
    on = _workflow().get("on") or _workflow().get(True)
    assert set(on) == {"workflow_dispatch"}


def test_it_runs_the_tracker_scheme_and_its_screenshot_class():
    text = _text(WORKFLOW)
    assert "-scheme HornetTracker" in text
    assert "-only-testing:HornetTrackerUITests/HornetTrackerScreenshotUITests" in text
    assert "final class HornetTrackerScreenshotUITests" in _text(UI_TEST)


def test_all_five_languages_on_both_device_families():
    matrix = _workflow()["jobs"]["capture"]["strategy"]["matrix"]
    assert sorted(matrix["language"]) == ["de", "en", "es", "fr", "pl"]
    assert sorted(matrix["device"]) == ["ipad", "iphone"]


def test_the_pictures_collected_are_the_pictures_the_test_takes():
    names = re.findall(r'"(0\d-[a-z]+)"', _text(UI_TEST))
    assert names == ["01-info", "02-map", "03-report", "04-community", "05-traps"]
    workflow = _text(WORKFLOW)
    for name in names:
        assert name in workflow


def test_the_artifacts_cannot_be_taken_for_hivepulses():
    text = _text(WORKFLOW)
    for key in ("store_artifact", "all_artifact"):
        for value in re.findall(rf"{key}: (\S+)", text):
            assert value.startswith("hornets-"), f"{key}: {value}"


def test_the_mock_is_reached_only_by_its_launch_argument():
    assert 'arguments.contains("-mockStoreData")' in _text(MOCK)
    assert "StoreMock.installIfRequested()" in _text(APP)
    assert '"-mockStoreData"' in _text(UI_TEST)


def test_the_mock_answers_every_read_the_five_screens_make():
    mock = _text(MOCK)
    for path in ("/hornets/stats", "/hornets/nests", "/hornets/sightings", "/hornets/traps/geojson"):
        assert path in mock
