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
    listing = re.search(r"private let pictures = \[(.*?)\]", _text(UI_TEST), re.S)
    assert listing, "the picture list of the UI test is gone"
    names = re.findall(r'"(0\d-[a-z]+)"', listing.group(1))
    assert names == ["01-info", "02-report", "03-community", "04-traps"]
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


KIT_MAP = ROOT / "ios" / "Packages" / "HornetKit" / "Sources" / "HornetKit" / "Views" / "HornetMapView.swift"
KIT_ENV = ROOT / "ios" / "Packages" / "HornetKit" / "Sources" / "HornetKit" / "HornetKit.swift"


def test_the_community_cards_get_a_picture_and_not_a_spinner():
    """A sighting with no photo URL leaves `AsyncImage` loading for ever, and a spinner in a
    store picture reads as a bug. The mock hands out drawn photos through a registered protocol,
    because `AsyncImage` goes through the shared session and not the injected one."""
    mock = _text(MOCK)
    assert '"photo_url": ""' not in mock
    assert "https://store-mock.invalid/photos/" in mock
    assert 'hasPrefix("/photos/")' in mock
    assert "URLProtocol.registerClass(StoreMockProtocol.self)" in mock


def test_the_drawn_map_is_off_by_default_and_only_the_mock_turns_it_on():
    assert "public static var drawsStaticMap = false" in _text(KIT_ENV)
    assert "HornetEnvironment.drawsStaticMap = true" in _text(MOCK)
    assert "if HornetEnvironment.drawsStaticMap" in _text(KIT_MAP)
    # Nothing but the mock may switch it on.
    for swift in (ROOT / "ios").rglob("*.swift"):
        if swift == MOCK:
            continue
        assert "drawsStaticMap = true" not in swift.read_text(encoding="utf-8"), swift


def test_the_mock_pictures_show_the_apps_own_hornet_and_not_an_ant():
    mock = _text(MOCK)
    assert "HornetIcon.image(" in mock
    assert "ant.fill" not in mock


def test_the_community_reports_are_written_in_all_five_languages():
    """The labels around a report are translated; its text used to be English in every picture."""
    mock = _text(MOCK)
    block = mock[mock.index("static let sightingTexts"):mock.index("static func textLanguage")]
    for lang in ("en", "de", "fr", "es", "pl"):
        match = re.search(rf'"{lang}": \[(.*?)\],\n', block, re.S)
        assert match, lang
        assert len(re.findall(r'"[^"]+"', match.group(1))) == 3, lang
    # Three different sentences per language, not the English ones copied over.
    english = re.search(r'"en": \[(.*?)\],\n', block, re.S).group(1)
    for lang in ("de", "fr", "es", "pl"):
        assert re.search(rf'"{lang}": \[(.*?)\],\n', block, re.S).group(1) != english
    assert "sightingTexts[textLanguage()]" in mock


KIT_COMMUNITY = ROOT / "ios" / "Packages" / "HornetKit" / "Sources" / "HornetKit" / "Views" / "HornetCommunityView.swift"


def test_a_wide_community_photo_cannot_widen_the_card():
    # scaledToFill straight under the frame makes the picture's own width the
    # layout width: a 2.5:1 picture pushed the card off the iPhone's left edge.
    # The picture has to be drawn into a frame that was laid out without it.
    src = _text(KIT_COMMUNITY)
    assert "Color.clear" in src
    assert ".overlay(" in src
    assert "img.resizable()\n                        .scaledToFill()\n                        .frame(maxWidth: .infinity)" not in src


def test_the_map_is_not_one_of_the_store_pictures():
    # No tiles on a CI simulator: the drawn stand-in is not the app in use.
    assert "02-map" not in _text(UI_TEST)
    assert "02-map" not in _text(WORKFLOW)
    assert "-eq 4" in _text(WORKFLOW)


def test_the_traps_picture_shows_a_list_and_not_the_menu():
    mock = _text(ROOT / "ios" / "HornetTracker" / "StoreMockData.swift")
    assert mock.count('"access_code"') >= 3
    assert "HornetEnvironment.fixedLocation" in mock
    kit = _text(ROOT / "ios" / "Packages" / "HornetKit" / "Sources" / "HornetKit" / "Views" / "HornetTrapsView.swift")
    assert "HornetEnvironment.fixedLocation" in kit
    assert "public static var fixedLocation: (latitude: Double, longitude: Double)? = nil" in _text(KIT_ENV)


def test_the_screenshot_legs_do_not_all_ask_for_a_mac_at_once():
    """Run 49556067583 asked for ten macOS machines next to HivePulse's own iOS jobs, and iPhone
    en and es were each terminated twice without ever getting one. A leg waiting in our own
    matrix has asked GitHub for nothing."""
    import yaml
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert wf["jobs"]["capture"]["strategy"]["max-parallel"] <= 3


def test_the_stranded_legs_are_retried_by_name():
    """`workflow_run` matches a workflow by its name, and one without a name by its file path.
    The retry lists this one by name, so it must have exactly that name."""
    import yaml
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    retry = yaml.safe_load(
        (ROOT / ".github/workflows/ios-runner-retry.yml").read_text(encoding="utf-8"))
    triggers = retry.get("on", retry.get(True))
    assert wf["name"] in triggers["workflow_run"]["workflows"]


def test_the_trap_names_are_in_every_picture_language_and_not_one_english_set():
    """A German listing with "Garden wall" next to "Gesamt gefangen" reads as not translated."""
    mock = MOCK.read_text(encoding="utf-8")
    block = re.search(r"static let trapNames: \[String: \[String\]\] = \[(.*?)\n    \]", mock, re.S)
    assert block, "the trap names are not a table per language any more"
    for lang in ("en", "de", "fr", "es", "pl"):
        row = re.search(rf'"{lang}": \[("[^"]+"(?:, "[^"]+"){{2}})\]', block.group(1))
        assert row, f"no three trap names for {lang}"
    assert len(set(re.findall(r'"([^"]+)"', block.group(1))) - {"en", "de", "fr", "es", "pl"}) == 15
    nearby = mock.split("static var nearby: String", 1)[1].split("\n    }\n", 1)[0]
    assert '"name": "Orchard"' not in nearby, "the nearby traps are English again"
    assert "trapNames[textLanguage()]" in nearby


def test_the_report_picture_shows_a_filled_in_form_without_a_keyboard():
    """An empty form with a red "GPS location required" looks like an error in a store picture.
    The mock fills the form through a hook, so nothing has to be typed and no keyboard opens."""
    kit = (ROOT / "ios/Packages/HornetKit/Sources/HornetKit/HornetKit.swift").read_text(encoding="utf-8")
    form = (ROOT / "ios/Packages/HornetKit/Sources/HornetKit/Views/HornetReportView.swift"
            ).read_text(encoding="utf-8")
    mock = MOCK.read_text(encoding="utf-8")
    assert ("public static var formPrefill: (latitude: Double, longitude: Double, notes: String)? = nil"
            in kit), "the hook is gone, or no longer nil by default"
    nest = form.split("private struct NestForm", 1)[1]
    assert "HornetEnvironment.formPrefill?.latitude" in nest
    assert "HornetEnvironment.formPrefill?.notes" in nest
    assert "HornetEnvironment.formPrefill = (" in mock
    for lang in ("en", "de", "fr", "es", "pl"):
        assert re.search(rf'static let nestNotes.*?"{lang}": "[^"]{{10,}}"', mock, re.S), lang
