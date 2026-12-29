"""A merge freeze that lives only in messages is unknown to every session that did not get one."""
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_the_gate_looks_for_the_label_itself():
    gate = (REPO / ".claude/agents/merge-gate.md").read_text(encoding="utf-8")
    assert "gh pr list --label merge-freeze --state all" in gate
    assert "Every pull request with the label `merge-freeze` is one" in gate


def test_the_rule_says_who_sets_it_and_what_it_names():
    rules = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    assert "`merge-freeze` on the protected pull request" in rules and "run id that ends it" in rules
