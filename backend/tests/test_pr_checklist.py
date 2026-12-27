"""The pull request checklist says what a change is missing, and a described exception silences it."""
import importlib.util
import pathlib
import re

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_pr_checklist", REPO / "scripts/check_pr_checklist.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

EN = "messages/en.json"
ANDROID = "android/app/src/main/java/app/hivepulse/Screen.kt"
IOS = "ios/HivePulse/Views/Screen.swift"
DRAFT = "docs/news-drafts/2026-12-18-x.json"


def run(files, body="Fixes #1", title="Something", author="benni1984", labels=()):
    return check.problems(title, body, author, set(labels), files)


def test_a_complete_change_is_quiet():
    assert run([EN, "lib/releaseNotes.ts", DRAFT, ANDROID, IOS]) == []


def test_no_issue_is_reported_and_an_exception_with_a_reason_answers_it():
    assert any("No issue" in p for p in run(["README.md"], body=""))
    assert run(["README.md"], body="Issue: none - the screenshot bot") == []
    assert any("No issue" in p for p in run(["README.md"], body="Issue: none"))  # a bare "none" is no reason


@pytest.mark.parametrize("ref", ["Fixes #12", "closes #12", "Refs #12", "Resolved #12"])
def test_the_usual_ways_of_naming_an_issue(ref):
    assert run(["README.md"], body=f"Text\n\n{ref}") == []


def test_the_screenshot_bot_needs_no_issue():
    assert run(["public/docs/screenshots/a.png"], body="", title="chore(screenshots): auto-update help page screenshots") == []
    assert run(["x"], body="", author="github-actions[bot]") == []


def test_changed_user_text_needs_release_notes_or_a_reason():
    assert any("release-notes" in p for p in run([EN]))
    assert run([EN], body="Fixes #1\nRelease notes: skip - a typo in a label") == []
    assert run([EN, "lib/releaseNotes.ts", DRAFT]) == []


def test_a_release_note_needs_a_news_draft_or_a_reason():
    assert any("news entry" in p for p in run(["lib/releaseNotes.ts"]))
    assert any("news entry" in p for p in run(["lib/releaseNotes.ts", "docs/news-drafts/README.md"]))
    assert run(["lib/releaseNotes.ts", DRAFT]) == []
    assert run(["lib/releaseNotes.ts"], body="Fixes #1\nNews: skip - nothing to tell") == []


def test_other_languages_alone_do_not_ask_for_release_notes():
    assert run(["messages/de.json"]) == []


def test_a_feature_needs_a_docs_row_or_help_page_or_a_reason():
    assert any("features.md" in p for p in run(["x"], labels=["feature"]))
    assert run(["x", "docs/features.md"], labels=["feature"]) == []
    assert run(["x", "app/[locale]/help/[slug]/content/a.tsx"], labels=["feature"]) == []
    assert run(["x"], body="Fixes #1\nDocs: skip - no new feature", labels=["feature"]) == []
    assert run(["x"]) == []  # not labelled as a feature


def test_one_app_without_the_other_is_reported_in_both_directions():
    assert any("Android changed" in p for p in run([ANDROID]))
    assert any("iPhone app changed" in p for p in run([IOS]))
    assert run([ANDROID], body="Fixes #1\nOther platform: skip - the iPhone has no such screen") == []


def test_tests_and_ios_resources_are_not_a_change_of_the_app():
    assert run(["android/app/src/test/java/a/Test.kt"]) == []
    assert run(["ios/HivePulse/Resources/de.lproj/Localizable.strings"]) == []


def test_the_paths_the_rules_name_exist():
    for path in (*check.USER_TEXT, check.RELEASE_NOTES, check.DOCS[0]):
        assert (REPO / path).exists(), path
    assert (REPO / check.DOCS[1]).is_dir()
    assert (REPO / check.ANDROID).is_dir() and (REPO / check.IOS).is_dir()


WORKFLOW = (REPO / ".github/workflows/pr-checklist.yml").read_text(encoding="utf-8")


def test_the_workflow_never_puts_the_free_text_into_a_shell_line():
    for step in re.findall(r"run: \|\n((?:          .*\n)+)", WORKFLOW):
        assert "github.event.pull_request.title" not in step and "github.event.pull_request.body" not in step
    assert "PR_BODY: ${{ github.event.pull_request.body }}" in WORKFLOW


def test_the_rule_comes_from_the_base_branch_and_reruns_when_the_description_is_edited():
    assert "ref: ${{ github.event.pull_request.base.sha }}" in WORKFLOW
    assert "edited" in WORKFLOW and "labeled" in WORKFLOW
    assert "scripts/check_pr_checklist.py ]" in WORKFLOW, "the first pull request has no script on its base"


def test_the_template_names_every_line_the_script_accepts():
    template = (REPO / ".github/pull_request_template.md").read_text(encoding="utf-8")
    for key in ("Release notes: skip", "Docs: skip", "Other platform: skip", "Fixes #"):
        assert key in template, key


def test_the_issue_forms_parse_and_a_bug_names_its_platform():
    yaml = pytest.importorskip("yaml")
    for form in (REPO / ".github/ISSUE_TEMPLATE").glob("*.yml"):
        assert yaml.safe_load(form.read_text(encoding="utf-8")) is not None, form
    bug = yaml.safe_load((REPO / ".github/ISSUE_TEMPLATE/bug.yml").read_text(encoding="utf-8"))
    platform = next(b for b in bug["body"] if b.get("id") == "platform")
    assert platform["validations"]["required"] is True
    assert {"Web", "Android", "iPhone"} <= set(platform["attributes"]["options"])
