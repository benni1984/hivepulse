"""Two pictures of a listing must not be the same picture.

Store run 49743449898 was green while picture 4 was a byte copy of picture 3 in all ten sets:
the iPhone test scrolled only until the eighth brood frame button was on screen, which it was
from the start. Nothing compared the pictures, so nobody was told.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "scripts" / "check_distinct_pictures.py"


def _run(folder):
    return subprocess.run([sys.executable, str(CHECK), str(folder)], capture_output=True, text=True)


def test_two_identical_pictures_fail_and_are_named(tmp_path):
    (tmp_path / "3-form.png").write_bytes(b"same")
    (tmp_path / "4-frames.png").write_bytes(b"same")
    (tmp_path / "5-year.png").write_bytes(b"other")

    result = _run(tmp_path)

    assert result.returncode == 1
    assert "3-form.png = 4-frames.png" in result.stdout
    assert "5-year.png" not in result.stdout


def test_different_pictures_pass(tmp_path):
    (tmp_path / "3-form.png").write_bytes(b"one")
    (tmp_path / "4-frames.png").write_bytes(b"two")

    assert _run(tmp_path).returncode == 0


def test_both_store_captures_run_the_check():
    ios = (ROOT / ".github/workflows/ios-store-screenshots.yml").read_text(encoding="utf-8")
    android = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")

    assert 'check_distinct_pictures.py" "$out"' in ios
    assert "identical_pictures(OUT_DIR)" in android


def test_the_iphone_frames_picture_scrolls_although_the_buttons_are_already_visible():
    swift = (ROOT / "ios/HivePulseUITests/ScreenshotUITests.swift").read_text(encoding="utf-8")
    between = swift.split('snap("18-inspection-form"', 1)[1].split('snap("19-inspection-frames"', 1)[0]

    assert "thenDragTo" in between, "the form has to be moved whatever is already on screen"
    assert "XCTAssertLessThan" in between, "and the test has to notice when it did not move"
