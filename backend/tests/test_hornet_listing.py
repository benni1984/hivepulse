"""The Asian Hornet Tracker's store texts stay inside both stores' limits and in all five languages."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LISTING = (ROOT / "docs/store-listing-hornets.md").read_text(encoding="utf-8")
LOCALES = ["en", "de", "fr", "es", "pl"]
LIMITS = {
    "Title (both stores)": 30,
    "Play: short description": 80,
    "App Store: subtitle": 30,
    "App Store: keywords, comma separated, no spaces after commas": 100,
    "App Store: promotional text": 170,
    "Full description (both stores)": 4000,
    "What's New, version 1.0.0": 500,
}


def _section(title: str) -> str:
    match = re.search(rf"^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", LISTING, re.S | re.M)
    assert match, f"section {title!r} missing"
    return match.group(1)


def _texts(section: str) -> dict[str, str]:
    return {m[0]: m[1].strip("\n") for m in re.findall(r"\*\*(\w\w)\*\*\n```\n(.*?)\n```", section, re.S)}


def test_every_text_exists_in_every_language_and_fits():
    for title, limit in LIMITS.items():
        texts = _texts(_section(title))
        assert sorted(texts) == sorted(LOCALES), f"{title}: languages {sorted(texts)}"
        for locale, text in texts.items():
            assert 0 < len(text) <= limit, f"{title} / {locale}: {len(text)} > {limit}"


def test_keywords_have_no_spaces_after_commas():
    for locale, text in _texts(_section("App Store: keywords, comma separated, no spaces after commas")).items():
        assert ", " not in text, f"{locale}: Apple counts the space"


def test_the_store_titles_are_the_full_names_of_the_feature():
    expected = {"en": "Asian Hornet Tracker", "de": "Hornissen-Tracker", "fr": "Suivi du frelon asiatique",
                "es": "Rastreador de avispa asiática"}
    titles = _texts(_section("Title (both stores)"))
    for locale, name in expected.items():
        assert titles[locale] == name


def test_the_copy_does_not_promise_photo_upload_the_phone_apps_cannot_do():
    description = _section("Full description (both stores)").lower()
    for forbidden in ("upload a photo", "foto hochladen", "télécharger une photo", "subir una foto", "prześlij zdjęcie"):
        assert forbidden not in description
