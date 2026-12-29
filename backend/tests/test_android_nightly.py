"""The closed test gets a build by itself, and only when the app changed (#772)."""
import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

spec = importlib.util.spec_from_file_location("android_upload_due", ROOT / "scripts/android_upload_due.py")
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


def test_due_only_when_something_that_ships_changed(tmp_path):
    _git(tmp_path, "init", "-q")
    _commit(tmp_path, "android/app/src/main/A.kt", "1")
    assert script.due(tmp_path)

    _git(tmp_path, "tag", "play-alpha-9")
    _commit(tmp_path, "android/app/src/test/ATest.kt", "1")
    _commit(tmp_path, "docs/x.md", "1")
    assert not script.due(tmp_path)

    _commit(tmp_path, "android/hornetkit/src/main/H.kt", "1")
    assert script.due(tmp_path)

    # Compared with the highest code, as a number: 10 is after 9.
    _git(tmp_path, "tag", "play-alpha-10")
    assert script.last_upload(tmp_path) == "play-alpha-10"
    assert not script.due(tmp_path)


def test_the_version_is_the_one_the_release_notes_name():
    assert script.version(ROOT).count(".") == 2


def test_the_workflows_fit_together():
    nightly = (ROOT / ".github/workflows/android-nightly.yml").read_text(encoding="utf-8")
    release = (ROOT / ".github/workflows/android-release.yml").read_text(encoding="utf-8")
    publish = (ROOT / ".github/actions/publish-to-play/action.yml").read_text(encoding="utf-8")
    assert "-f track=alpha -f status=completed" in nightly
    assert "actions: write" in nightly and "fetch-depth: 0" in nightly
    assert publish.index("name: Upload to Play") < publish.index('git push origin "$MARKER-$CODE"')
    assert "alpha-marker: play-alpha\n" in release
    assert "failure() && github.actor == 'github-actions[bot]'" in release
    # Started, never called: the run number of the release is the version code.
    assert "uses: ./.github/workflows/android-release.yml" not in nightly
