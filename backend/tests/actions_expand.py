"""A job's steps as they run: every local composite action replaced by its own steps.

The release guards ask what a release does and in which order. Since the shared steps moved into
`.github/actions/` (#786), reading the workflow alone would no longer answer that.
"""
import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
LOCAL = "./.github/actions/"


def _fill(value, given: dict):
    if isinstance(value, str):
        return re.sub(r"\$\{\{ inputs\.([\w-]+) \}\}",
                      lambda m: str(given.get(m.group(1), m.group(0))), value)
    if isinstance(value, dict):
        return {k: _fill(v, given) for k, v in value.items()}
    return value


def expanded(steps: list) -> list:
    out = []
    for step in steps:
        uses = str(step.get("uses", ""))
        if not uses.startswith(LOCAL):
            out.append(step)
            continue
        action = yaml.safe_load((REPO / uses[2:] / "action.yml").read_text(encoding="utf-8"))
        given = {name: spec.get("default", "") for name, spec in (action.get("inputs") or {}).items()}
        given.update(step.get("with") or {})
        for inner in action["runs"]["steps"]:
            inner = _fill(inner, given)
            if "if" in step:
                inner = {**inner, "if": step["if"] if "if" not in inner else f"{step['if']} && {inner['if']}"}
            out.append(inner)
    return out
