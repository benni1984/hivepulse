"""Both apps run the same cases against their sync (#882). The file exists once per app, so that
a change to it starts that app's CI job; this holds the two alike and true to the contract."""
import json
from pathlib import Path

from app.schemas import SyncSnapshot

ROOT = Path(__file__).resolve().parents[2]
ANDROID = ROOT / "android/app/src/test/resources/sync/cases.json"
IOS = ROOT / "ios/HivePulseTests/Fixtures/sync_cases.json"


def test_both_apps_run_the_same_sync_cases():
    assert ANDROID.read_text(encoding="utf-8") == IOS.read_text(encoding="utf-8")


def test_the_pages_are_what_the_server_sends():
    for case in json.loads(ANDROID.read_text(encoding="utf-8"))["cases"]:
        for page in case["pages"]:
            SyncSnapshot.model_validate(page)


def test_both_apps_run_the_same_merge_cases():
    """The rules for two edits of one inspection (#898), likewise one file per app."""
    android = ANDROID.with_name("merge_cases.json")
    ios = IOS.with_name("merge_cases.json")
    assert android.read_text(encoding="utf-8") == ios.read_text(encoding="utf-8")
