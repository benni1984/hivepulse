"""scripts/news_draft.py: the part that decides what is sent."""
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "news_draft.py"
spec = importlib.util.spec_from_file_location("news_draft", SCRIPT)
news_draft = importlib.util.module_from_spec(spec)
spec.loader.exec_module(news_draft)

LOCALES = ("en", "de", "fr", "es", "pl")


def _write(tmp_path, **changes):
    entry = {"date": "2026-12-13", "tag": "feature",
             "text": {loc: {"title": "t", "body": "b"} for loc in LOCALES}}
    entry.update(changes)
    path = tmp_path / "entry.json"
    path.write_text(json.dumps(entry), encoding="utf-8")
    return str(path)


def test_the_request_goes_to_the_draft_endpoint_with_the_token_in_a_header(tmp_path):
    request = news_draft.build_request(_write(tmp_path), "https://x.example/api/v1/", "s3cret")
    assert request.full_url == "https://x.example/api/v1/admin/news/draft"
    assert request.get_header("X-news-token") == "s3cret"
    assert "s3cret" not in request.full_url


def test_an_entry_that_mentions_published_is_not_sent(tmp_path):
    with pytest.raises(SystemExit):
        news_draft.build_request(_write(tmp_path, published=True), "https://x.example/api/v1", "t")


def test_an_entry_with_a_language_missing_is_not_sent(tmp_path):
    text = {loc: {"title": "t", "body": "b"} for loc in LOCALES if loc != "pl"}
    with pytest.raises(SystemExit) as raised:
        news_draft.build_request(_write(tmp_path, text=text), "https://x.example/api/v1", "t")
    assert "pl" in str(raised.value)
