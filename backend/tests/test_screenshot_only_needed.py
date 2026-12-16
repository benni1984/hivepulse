"""Pictures are retaken only when they have to be -- and always when they have to be.

A capture costs up to ten Mac jobs. Three things decided that wrongly: the Polish wording and the
test that takes the iPhone pictures were not watched at all, pictures already waiting in the open
pull request were taken again after every merge, and a merge cancelled a capture half way.
"""
import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = yaml.safe_load(
    (ROOT / ".github/workflows/update-help-screenshots.yml").read_text(encoding="utf-8"))
MANIFEST = "docs/screenshot-manifest.json"
PICTURES = "public/docs/screenshots"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("platform, path", [
    ("ios", "ios/HivePulse/Resources/pl.lproj/Localizable.strings"),
    ("ios", "ios/HivePulseUITests/ScreenshotUITests.swift"),
    ("android", "android/app/src/main/res/values-pl/strings.xml"),
])
def test_what_changes_a_picture_is_watched(platform, path):
    watched = _load("check_screenshot_freshness").WATCHED[platform]

    assert (ROOT / path).is_file()
    assert any(path == w or path.startswith(w + "/") for w in watched), path


def test_a_merge_does_not_cancel_a_capture_half_way():
    assert WORKFLOW["concurrency"]["cancel-in-progress"] is False


@pytest.mark.parametrize("job", ["plan", "commit"])
def test_the_open_pull_request_counts(job):
    steps = WORKFLOW["jobs"][job]["steps"]
    runs = [str(s.get("run", "")) for s in steps]
    carry = next(i for i, r in enumerate(runs) if "carry_open_screenshot_pr.py" in r)

    assert steps[0]["with"]["fetch-depth"] == 0, "the merge base needs the history"
    if job == "plan":
        assert carry < next(i for i, r in enumerate(runs) if "--list-stale" in r)
    else:
        # Before the new pictures arrive, or the old ones of the pull request would win.
        downloads = [i for i, s in enumerate(steps) if "download-artifact" in str(s.get("uses", ""))]
        assert carry < min(downloads)


# --------------------------------------------------------------------------
# The carrying itself, on a real little repository
# --------------------------------------------------------------------------

def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t",
                    "-c", "core.autocrlf=false", *args], check=True, capture_output=True)


def _commit(repo, files: dict, manifest: dict, message: str):
    for name, content in files.items():
        path = repo / PICTURES / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    (repo / "docs").mkdir(exist_ok=True)
    (repo / MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", message, "--allow-empty")


def _print(value):
    return {"fingerprint": value}


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-b", "main")
    _commit(tmp_path, {"web.png": b"old", "ios-a.png": b"old", "human.png": b"old"},
            {"web": _print("w1"), "ios": _print("i1")}, "base")
    _git(tmp_path, "checkout", "-b", "pictures")
    _commit(tmp_path, {"web.png": b"retaken", "new.png": b"retaken", "human.png": b"retaken"},
            {"web": _print("w2"), "ios": _print("i1")}, "retaken")
    _git(tmp_path, "checkout", "main")
    _commit(tmp_path, {"human.png": b"by hand", "ios-a.png": b"newer"},
            {"web": _print("w1"), "ios": _print("i2")}, "main moved on")
    return tmp_path


def test_what_the_pull_request_retook_is_carried_and_main_is_not_reverted(repo):
    _load("carry_open_screenshot_pr").carry(repo, "pictures")

    pictures = repo / PICTURES
    assert (pictures / "web.png").read_bytes() == b"retaken"
    assert (pictures / "new.png").read_bytes() == b"retaken"
    assert (pictures / "human.png").read_bytes() == b"by hand"
    assert (pictures / "ios-a.png").read_bytes() == b"newer"
    manifest = json.loads((repo / MANIFEST).read_text(encoding="utf-8"))
    assert manifest == {"web": _print("w2"), "ios": _print("i2")}


def test_without_an_open_pull_request_nothing_happens(repo):
    _load("carry_open_screenshot_pr").carry(repo, "origin/chore/auto-screenshots")

    assert (repo / PICTURES / "web.png").read_bytes() == b"old"


@pytest.mark.parametrize("results, recorded", [
    (("skipped", "failure", "skipped"), None),
    (("success", "failure", "success"), "--update --platform web --platform ios"),
])
def test_only_what_was_retaken_is_recorded(results, recorded):
    """`--update` without a platform records all of them. A run in which nothing succeeded therefore
    marked iPhone and Android as current with not one picture taken (run 49905950931)."""
    step = next(s for s in WORKFLOW["jobs"]["commit"]["steps"]
                if s.get("name") == "Record what the pictures were taken from")
    env = dict(os.environ, **dict(zip(("WEB", "ANDROID", "IOS"), results)))

    # A shell function stands in for python3 and says what it was asked to do.
    done = subprocess.run([shutil.which("bash"), "-e", "-c", 'python3() { echo "CALLED $*"; }\n' + step["run"]],
                          env=env, capture_output=True, text=True, check=True)

    calls = [line for line in done.stdout.splitlines() if line.startswith("CALLED")]
    expected = [f"CALLED scripts/check_screenshot_freshness.py {recorded}"] if recorded else []
    assert calls == expected
