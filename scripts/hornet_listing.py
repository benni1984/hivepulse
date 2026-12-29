"""docs/store-listing-hornets.md, read for the two metadata builders (#786, stage 5).

That document has one `##` section per field instead of HivePulse's tables, with a fenced block per
language. Support, website and privacy addresses are the same as HivePulse's and are read from there.
"""
from __future__ import annotations

import re
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
LISTING = DOCS / "store-listing-hornets.md"

PLAY = {"title": "Title (both stores)", "short_description": "Play: short description",
        "full_description": "Full description (both stores)"}
APP_STORE = {"name": "Title (both stores)", "subtitle": "App Store: subtitle",
             "description": "Full description (both stores)", "keywords": "App Store: keywords",
             "promotional_text": "App Store: promotional text"}
RELEASE_NOTES = {"release_notes": "What's New"}


def fields(text: str, titles: dict[str, str]) -> dict[str, dict[str, str]]:
    """{field: {language: text}}; a section that is missing comes out empty and is reported."""
    result = {}
    for name, title in titles.items():
        section = re.search(rf"^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        body = section.group(1) if section else ""
        result[name] = {code: value.strip() for code, value
                        in re.findall(r"\*\*(en|de|fr|es|pl)\*\*\n```\n(.*?)\n```", body, re.S)}
    return result
