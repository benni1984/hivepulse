"""The entries in docs/news-drafts/ are filed after the merge, so they are checked before it."""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import news_draft  # noqa: E402

TAGS = {"feature", "fix", "design", "release", "privacy"}
FOLDER = ROOT / "docs" / "news-drafts"


def test_every_entry_would_be_accepted():
    for path in sorted(FOLDER.glob("*.json")):
        # Refuses `published` and a missing language.
        news_draft.build_request(str(path), "https://example.test", "x")
        entry = json.loads(path.read_text(encoding="utf-8"))
        assert set(entry) <= {"date", "tag", "text"}, path.name
        date.fromisoformat(entry["date"])
        assert entry["tag"] in TAGS, path.name
        for locale in news_draft.LOCALES:
            text = entry["text"][locale]
            assert 0 < len(text["title"].strip()) <= 200, (path.name, locale)
            assert 0 < len(text["body"].strip()) <= 20000, (path.name, locale)


def test_the_workflow_files_added_entries_only_and_cannot_publish():
    workflow = (ROOT / ".github/workflows/news-draft.yml").read_text(encoding="utf-8")
    assert "--diff-filter=A" in workflow
    assert "scripts/news_draft.py" in workflow
    assert "pull_request" not in workflow


def test_claude_md_says_how_a_draft_travels():
    rules = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "docs/news-drafts/<date>-<change>.json" in rules
