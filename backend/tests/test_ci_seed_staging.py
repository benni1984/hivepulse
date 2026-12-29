"""Changed demo data reaches staging without anybody pressing the button."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = yaml.safe_load((ROOT / ".github/workflows/seed-staging.yml").read_text(encoding="utf-8"))


def test_a_merge_that_changes_the_seed_script_seeds_staging():
    push = WORKFLOW[True]["push"]  # PyYAML reads the key `on` as a boolean
    assert push["branches"] == ["main"], "a branch must not write to staging"
    assert push["paths"] == ["backend/scripts/seed_staging.py"]
    assert (ROOT / push["paths"][0]).is_file()
    assert "workflow_dispatch" in WORKFLOW[True]
