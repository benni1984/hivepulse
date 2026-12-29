"""docs/ci.md describes the pipeline; a workflow that appears or goes without it makes it wrong."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = (ROOT / "docs/ci.md").read_text(encoding="utf-8")


def test_the_table_lists_exactly_the_workflows_there_are():
    table = DOC.split("## Every workflow", 1)[1].split("\n## ", 1)[0]
    listed = set(re.findall(r"^\| `([\w-]+\.yml)` \|", table, re.M))

    assert listed == {p.name for p in (ROOT / ".github/workflows").glob("*.yml")}


def test_the_table_of_shared_steps_names_every_action():
    table = DOC.split("## Shared steps", 1)[1]

    for action in (ROOT / ".github/actions").iterdir():
        assert f"`{action.name}`" in table, action.name
