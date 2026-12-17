"""The Play screenshot run builds the debug APK once, not once per language (step 2.7)."""
import pathlib

TEXT = (pathlib.Path(__file__).resolve().parents[2] / ".github/workflows/android-store-screenshots.yml").read_text(encoding="utf-8")
APK = "android/app/build/outputs/apk/debug"


def test_one_job_builds_and_the_language_jobs_wait_for_it_and_download_the_file():
    assert TEXT.count("./gradlew :app:assembleDebug") == 1
    build, capture = TEXT.split("\n  capture:\n")
    assert "./gradlew :app:assembleDebug" in build and "upload-artifact" in build
    assert "needs: build" in capture
    assert "actions/download-artifact" in capture and APK in capture
    assert "gradlew" not in capture and "setup-java" not in capture


def test_the_apk_path_matches_what_the_capture_script_installs():
    script = (pathlib.Path(__file__).resolve().parents[2] / "scripts/android-screenshots.py").read_text(encoding="utf-8")
    assert f"{APK}/app-debug.apk" in script
    assert f"path: {APK}/app-debug.apk" in TEXT


def test_the_build_job_fails_the_run_when_no_apk_comes_out():
    assert "if-no-files-found: error" in TEXT.split("\n  capture:\n")[0]
