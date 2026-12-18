"""CLAUDE.md said "merge once green (no confirmation needed)" in one section and "the user's word is
needed for every merge" in another, and sessions followed whichever they read first."""
import pathlib

TEXT = (pathlib.Path(__file__).resolve().parents[2] / "CLAUDE.md").read_text(encoding="utf-8")


def test_no_section_says_a_merge_needs_no_confirmation():
    assert "no confirmation needed" not in TEXT


def test_the_workflow_line_and_the_merge_section_say_the_same():
    assert "the user has said so" in TEXT
    assert "The user's word is still needed for every merge" in TEXT
