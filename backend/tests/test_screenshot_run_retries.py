"""Screenshot run 49833064436 failed on its surroundings twice: a broken emulator image
download, and an iPhone test runner that never started. Both are tried again now."""
import pathlib

import pytest

WORKFLOWS = pathlib.Path(__file__).resolve().parents[2] / ".github" / "workflows"


def read(name):
    return (WORKFLOWS / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["android-store-screenshots.yml", "update-help-screenshots.yml"])
def test_the_system_image_is_fetched_with_retries_before_the_emulator_starts(name):
    text = read(name)
    step = text.index("name: Download the emulator system image")
    assert step < text.index("uses: reactivecircus/android-emulator-runner")
    assert "for attempt in 1 2 3" in text[step:]
    assert "system-images;android-34;google_apis;x86_64" in text[step:]
    assert "api-level: 34" in text and "target: google_apis" in text


def test_the_iphone_capture_is_tried_again_only_when_the_runner_never_started():
    text = read("ios-store-screenshots.yml")
    assert 'grep -q "failed to initialize for UI testing"' in text
    assert 'return "${PIPESTATUS[0]}"' in text
    assert 'exit "$status"' in text
