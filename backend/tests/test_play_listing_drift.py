"""The weekly comparison of the Play listing with docs/store-listing.md."""
import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[2]

spec = importlib.util.spec_from_file_location("check_play_listing", ROOT / "scripts/check_play_listing.py")
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

WANTED = {"de-DE": {"title": "T", "short_description": "S", "full_description": "a\nb"}}


def _live(**changed):
    entry = {"language": "de-DE", "title": "T", "shortDescription": "S", "fullDescription": "a \r\nb\n"}
    return {"de-DE": {**entry, **changed}}


def test_line_ends_and_trailing_blanks_are_not_a_difference():
    assert script.differences(WANTED, _live()) == []


def test_a_changed_text_and_a_missing_language_are():
    assert script.differences(WANTED, _live(shortDescription="other")) == ["de-DE: short_description"]
    assert script.differences(WANTED, {}) == ["de-DE: not in Play at all"]


def test_the_edit_is_discarded_and_never_committed_even_when_reading_fails():
    service = MagicMock()
    edits = service.edits.return_value
    edits.insert.return_value.execute.return_value = {"id": "1"}
    edits.listings.return_value.list.return_value.execute.side_effect = RuntimeError("no")
    try:
        script.live_listings(service)
    except RuntimeError:
        pass
    edits.delete.assert_called_once_with(packageName="com.hivepulse.app", editId="1")
    edits.commit.assert_not_called()


def test_not_knowing_is_neither_same_nor_different(monkeypatch):
    monkeypatch.setenv("PLAY_SERVICE_ACCOUNT_JSON", "")
    assert script.main() == 2


def test_the_workflow_keeps_the_three_answers_apart():
    workflow = (ROOT / ".github/workflows/play-listing-drift.yml").read_text(encoding="utf-8")
    assert '*) exit "$code" ;;' in workflow
    assert "group: play-metadata" in workflow
