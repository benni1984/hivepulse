"""The iOS tests run on three runners (#797). What that must never cost: a test no part runs, or a
green "iOS build & test" over a part that was not."""
import importlib.util
import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
JOBS = yaml.safe_load((REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8"))["jobs"]
PARTS = {p["part"]: p["tests"].split() for p in JOBS["ios-tests"]["strategy"]["matrix"]["include"]}

spec = importlib.util.spec_from_file_location("gate", REPO / "scripts/check_commit_green.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def named(part: str, flag: str) -> set[str]:
    return {a.split("/", 1)[1] for a in PARTS[part] if a.startswith(f"-{flag}:")}


def test_the_second_iphone_part_is_exactly_what_the_first_does_not_run():
    first = named("iPhone 1", "only-testing")
    second = named("iPhone 2", "skip-testing")
    assert first and second == first | {"HivePulseUITests/ScreenshotUITests".split("/")[1]}
    assert len(PARTS["iPhone 1"]) == len(first) and len(PARTS["iPhone 2"]) == len(second), "no other flag"


def test_every_class_named_exists():
    sources = "".join(f.read_text(encoding="utf-8") for f in (REPO / "ios/HivePulseUITests").glob("*.swift"))
    for name in named("iPhone 1", "only-testing"):
        assert re.search(rf"class {name}\b", sources), f"{name} is gone: its tests moved to iPhone 2 unnoticed"


def test_the_summary_runs_always_and_demands_success():
    summary = JOBS["ios"]
    assert summary["name"] == "iOS build & test" and summary["if"] == "always()"
    assert "ios-tests" in summary["needs"]
    check = summary["steps"][-1]
    assert check["env"]["RESULT"] == "${{ needs.ios-tests.result }}" and "if" not in check
    assert '[ "$RESULT" = "success" ]' in check["run"]


def test_the_screenshot_tests_run_when_they_change_and_in_the_full_runs():
    """Pictures only, so not in every pull request (#797) -- but never dropped altogether."""
    workflow = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "- 'ios/HivePulseUITests/ScreenshotUITests.swift'" in workflow
    # `MANUAL` (dispatch and the weekly schedule) sets every name in this loop to true.
    assert re.search(r"for name in [^;]*\bios_pictures\b", workflow)
    step = next(s for s in JOBS["ios-tests"]["steps"] if s.get("name") == "Test")
    assert "needs.changes.outputs.ios_pictures == 'true'" in step["env"]["PICTURES"]
    assert '-only-testing:HivePulseUITests/ScreenshotUITests"' in step["run"]
    including = [p["part"] for p in JOBS["ios-tests"]["strategy"]["matrix"]["include"] if p.get("pictures")]
    assert including == ["iPhone 1"]


def states(*parts):
    jobs = [{"name": "iOS build & test", "status": "completed", "conclusion": "failure"}]
    jobs += [{"name": f"iOS tests ({i})", "status": "completed", "conclusion": c} for i, c in enumerate(parts)]

    def get(path):
        if "/workflows/" in path:
            return {"workflow_runs": [{"id": 1, "created_at": "1", "status": "completed"}]}
        return {"jobs": jobs}

    return gate.job_states("o/r", "abc", ["iOS build & test"], get)["iOS build & test"]


def test_the_upload_gate_waits_for_a_stranded_part_and_refuses_a_red_one():
    assert states("success", "cancelled", "success") == "cancelled"
    assert states("success", "failure", "cancelled") == "failed"
    assert states("success", "success", "success") == "failed"
