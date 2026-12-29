"""The release notes Play receives have to be the notes for the version being uploaded.

They are two different things, and nothing used to hold them together. `android-release.yml`
hands Play the whole of `distribution/whatsnew/` **from the commit the run checked out**, while
the version is a `workflow_dispatch` input somebody types into a form. On 9 December 2026 a run
started five minutes before the pull request carrying the 1.1.1 notes was merged: the bundle
called itself 1.1.1 and the store got the full 1.1.0 feature text. Every check passed. The five
files existed, each was under Play's 500 characters, the upload succeeded, the tag was written
-- and the only way to notice was to open the listing and read it.

Correcting it cost a version code, because Play refuses an upload whose code it has seen before.

`__tests__/ReleaseNotes.test.ts` already holds the five whatsnew files and the iPhone's
`CFBundleShortVersionString` to one version, so the workflow only has to compare the typed
version against one of them.
"""
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
from tests.actions_expand import expanded

WORKFLOW = ROOT / ".github" / "workflows" / "android-release.yml"


def _notes_step() -> dict:
    job = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["bundle"]
    for step in expanded(job["steps"]):
        if "release notes" in (step.get("name") or "").lower():
            return step
    raise AssertionError("the release workflow no longer checks the release notes at all")


def test_the_upload_refuses_notes_that_describe_another_version():
    step = _notes_step()
    run = step["run"]

    assert "whatsnew-en-US" in run, (
        "the check no longer reads a release-notes file to compare against"
    )
    assert '"$APP_TITLE $VERSION_NAME"' in run and step["env"]["APP_TITLE"] == "HivePulse", (
        "the check no longer compares the release notes against the version being uploaded -- "
        "this is what let 1.1.1 ship with the 1.1.0 notes"
    )
    assert "exit 1" in run, "a mismatch that only prints a warning does not stop an upload"


def test_the_version_reaches_the_check_as_an_environment_variable():
    # `${{ inputs.version_name }}` interpolated straight into the script would break on a
    # version containing a quote, and more to the point the comparison has to see the value
    # the Play upload will use, not a copy that can drift.
    step = _notes_step()

    assert step.get("env", {}).get("VERSION_NAME") == "${{ inputs.version_name }}", (
        "VERSION_NAME is not the workflow's own version input"
    )


def test_the_check_runs_whenever_something_is_uploaded():
    # `track: none` only builds the artifact and sends nothing to Play, so the guard is
    # allowed to be skipped there -- and nowhere else.
    step = _notes_step()

    assert step.get("if") == "inputs.track != 'none'", (
        "the release-notes check no longer runs on exactly the uploads it guards"
    )
