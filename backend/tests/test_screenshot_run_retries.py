"""Screenshot run 49833064436 failed on its surroundings twice: a broken emulator image
download, and an iPhone test runner that never started. Both are tried again now."""
import pathlib

import pytest

WORKFLOWS = pathlib.Path(__file__).resolve().parents[2] / ".github" / "workflows"
ACTIONS = WORKFLOWS.parent / "actions"


def read(name):
    return (WORKFLOWS / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["android-store-screenshots.yml", "update-help-screenshots.yml"])
def test_the_system_image_is_fetched_with_retries_before_the_emulator_starts(name):
    text = read(name)
    step = text.index("uses: ./.github/actions/android-system-image")
    assert step < text.index("uses: ./.github/actions/run-android-emulator")
    image = (ACTIONS / "android-system-image" / "action.yml").read_text(encoding="utf-8")
    assert "for attempt in 1 2 3" in image
    assert "system-images;android-34;google_apis;x86_64" in image
    emulator = (ACTIONS / "run-android-emulator" / "action.yml").read_text(encoding="utf-8")
    assert "api-level: 34" in emulator and "target: google_apis" in emulator


def test_the_iphone_capture_is_tried_again_only_when_the_runner_never_started():
    assert "uses: ./.github/actions/capture-store-screenshots" in read("ios-store-screenshots.yml")
    text = (ACTIONS / "capture-store-screenshots" / "action.yml").read_text(encoding="utf-8")
    assert 'grep -q "failed to initialize for UI testing"' in text
    assert 'return "${PIPESTATUS[0]}"' in text
    assert 'exit "$status"' in text
