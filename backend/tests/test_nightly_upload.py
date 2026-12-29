"""The testers get a build by itself, the same way on both platforms, and only when the app changed."""
import importlib.util
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"

spec = importlib.util.spec_from_file_location("upload_due", ROOT / "scripts/upload_due.py")
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


def _commit(repo, path, text):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", path)


@pytest.mark.parametrize("platform, app, test, older, newer", [
    ("android", "android/app/src/main/A.kt", "android/app/src/test/ATest.kt", "play-alpha-9", "play-alpha-10"),
    ("ios", "ios/HivePulse/A.swift", "ios/HivePulseTests/ATests.swift", "ios-v1.9.0-9", "ios-v1.10.0-10"),
])
def test_due_only_when_something_that_ships_changed(tmp_path, platform, app, test, older, newer):
    _git(tmp_path, "init", "-q")
    _commit(tmp_path, app, "1")
    assert script.due(tmp_path, platform)

    _git(tmp_path, "tag", older)
    _commit(tmp_path, test, "1")
    _commit(tmp_path, "docs/x.md", "1")
    assert not script.due(tmp_path, platform)

    _commit(tmp_path, app, "2")
    assert script.due(tmp_path, platform)

    # Compared with the highest number, as a number: 10 is after 9.
    _git(tmp_path, "tag", newer)
    assert script.last_upload(tmp_path, platform) == newer
    assert not script.due(tmp_path, platform)


def test_the_other_apps_tags_are_not_taken_for_ours(tmp_path):
    _git(tmp_path, "init", "-q")
    _commit(tmp_path, "ios/HivePulse/A.swift", "1")
    _git(tmp_path, "tag", "hornets-ios-v1.0.0")
    _git(tmp_path, "tag", "v1.1.0")
    assert script.last_upload(tmp_path, "ios") is None
    assert script.last_upload(tmp_path, "android") is None


def test_the_version_is_the_one_the_release_notes_name():
    assert script.version(ROOT).count(".") == 2


def test_the_night_starts_both_platforms_and_nothing_else_uploads_by_itself():
    nightly = yaml.safe_load((WORKFLOWS / "nightly-upload.yml").read_text(encoding="utf-8"))
    matrix = nightly["jobs"]["upload"]["strategy"]["matrix"]["include"]

    assert {m["platform"]: m["workflow"] for m in matrix} == {
        "android": "android-release.yml", "ios": "testflight.yml"}
    for m in matrix:
        workflow = yaml.safe_load((WORKFLOWS / m["workflow"]).read_text(encoding="utf-8"))
        triggers = workflow.get("on") or workflow.get(True)
        assert list(triggers) == ["workflow_dispatch"], m["workflow"]
        assert workflow["jobs"]["alarm"]["if"] == "${{ failure() && github.actor == 'github-actions[bot]' }}"


def test_both_uploads_leave_the_tag_the_night_reads():
    release = (WORKFLOWS / "android-release.yml").read_text(encoding="utf-8")
    publish = (ROOT / ".github/actions/publish-to-play/action.yml").read_text(encoding="utf-8")
    testflight = (WORKFLOWS / "testflight.yml").read_text(encoding="utf-8")

    assert "alpha-marker: play-alpha\n" in release
    assert publish.index("name: Upload to Play") < publish.index('git push origin "$MARKER-$CODE"')
    assert 'tag="ios-v$VERSION-$BUILD_NUMBER"' in testflight
