"""The Hornet Tracker's store texts go up the same way HivePulse's do (#786, stage 5)."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_play_texts_are_the_hornet_trackers():
    build = _script("build_play_metadata")
    listing = build.read_listing((ROOT / "docs/store-listing-hornets.md").read_text(encoding="utf-8"), "hornets")

    assert sorted(listing) == ["de-DE", "en-US", "es-ES", "fr-FR", "pl-PL"]
    assert listing["en-US"]["title"] == "Asian Hornet Tracker"
    assert listing["de-DE"]["short_description"].startswith("Asiatische Hornisse")


@pytest.mark.parametrize("notes", [False, True])
def test_the_app_store_texts_are_the_hornet_trackers_with_the_shared_addresses(notes):
    build = _script("build_appstore_metadata")
    listing = build.read_listing((ROOT / "docs/store-listing.md").read_text(encoding="utf-8"), notes, "hornets")

    assert listing["de-DE"]["name"] == "Hornissen-Tracker"
    assert listing["en-US"]["privacy_url"].startswith("https://")
    assert ("release_notes" in listing["pl"]) is notes


def test_the_upload_goes_to_the_hornet_package():
    upload = _script("upload_play_metadata")
    package, graphics = upload.APPS["hornets"]

    assert package == "com.hivepulse.hornets"
    assert all(path.exists() for path in graphics.values())
    assert upload.APPS["hivepulse"][0] == "com.hivepulse.app"


@pytest.mark.parametrize("name", ["play-metadata", "app-store-metadata"])
def test_the_workflow_hands_the_app_to_the_scripts(name):
    text = (ROOT / f".github/workflows/{name}.yml").read_text(encoding="utf-8")

    assert "options: [hivepulse, hornets]" in text
    assert '--app "$APP" --' in text
