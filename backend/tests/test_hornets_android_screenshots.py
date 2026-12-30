"""The Play pictures of the Hornet Tracker (#831): the script, its made-up server, and the way up."""
import importlib.util
import re
import sys
from pathlib import Path

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import upload_play_metadata  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "hornets_shots", ROOT / "scripts/android-hornets-store-screenshots.py")
shots = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shots)

LANGUAGES = ["de", "en", "es", "fr", "pl"]
SWIFT = (ROOT / "ios/HornetTracker/StoreMockData.swift").read_text(encoding="utf-8")


def _workflow(name):
    return yaml.safe_load((ROOT / ".github/workflows" / name).read_text(encoding="utf-8"))


def test_the_server_answers_everything_the_app_reads():
    api = (ROOT / "android/hornetkit/src/main/java/com/hivepulse/app/data/api/HornetApi.kt").read_text(encoding="utf-8")
    lists = [path for path in re.findall(r'@GET\("([^"]+)"\)', api) if "{" not in path]
    assert lists, "no paths found in HornetApi.kt"
    for path in lists:
        assert shots.answer(f"/api/v1/{path}?page=1", "en") is not None, path


def test_both_apps_show_the_same_made_up_texts():
    for language in LANGUAGES:
        for text in shots.SIGHTING_TEXTS[language] + shots.TRAP_NAMES[language]:
            assert f'"{text}"' in SWIFT, f"{language}: {text}"


def test_the_same_four_pictures_as_on_the_iphone():
    swift = (ROOT / "ios/HornetTrackerUITests/HornetTrackerScreenshotUITests.swift").read_text(encoding="utf-8")
    assert re.findall(r'"(0\d-[a-z]+)"', swift)[:4] == shots.PICTURES


def test_every_word_the_script_taps_exists_in_every_language():
    script = Path(shots.__file__).read_text(encoding="utf-8")
    keys = set(re.findall(r'words\["([a-z_]+)"\]', script)) | set(shots.TABS)
    for language in LANGUAGES:
        words = shots.strings(language)
        assert not keys - set(words), f"{language}: {keys - set(words)}"


def test_the_community_photos_are_drawn():
    assert shots.illustration("/photos/s1.png").startswith(b"\x89PNG")


def test_play_metadata_picks_up_what_the_workflow_uploads():
    workflow = _workflow("hornets-android-store-screenshots.yml")
    capture = workflow["jobs"]["capture"]
    assert sorted(capture["strategy"]["matrix"]["language"]) == LANGUAGES
    names = [step["with"]["name"] for step in capture["steps"]
             if step.get("uses", "").startswith("actions/upload-artifact")]
    assert "hornets-play-screenshots-${{ matrix.language }}" in names

    metadata = (ROOT / ".github/workflows/play-metadata.yml").read_text(encoding="utf-8")
    assert "PREFIX=hornets-play-screenshots" in metadata
    assert "SHOTS=keep" not in metadata, "the hornet pictures would be left out again"


def test_the_hornet_listing_gets_its_own_feature_graphic():
    graphics = upload_play_metadata.APPS["hornets"][1]
    with Image.open(graphics["featureGraphic"]) as image:
        assert image.size == (1024, 500) and image.mode == "RGB"
    assert graphics["featureGraphic"] != upload_play_metadata.APPS["hivepulse"][1]["featureGraphic"]
