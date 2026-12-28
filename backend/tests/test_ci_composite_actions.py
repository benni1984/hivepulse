"""Shared setup steps live in `.github/actions/<name>/action.yml`; these guards say what that must never cost (#786).

Stage 4 of the CI plan moves steps that are written out again in every workflow into composite
actions. Three things go wrong if nobody watches that move, and each is a green check about code
that was not tested:

1. A step moved into an action disappears from the text the 40-odd workflow tests search. The
   pinning rule and the secrets rule therefore have to read the actions as well.
2. `ci.yml` skips a step when its path filter did not match and reports success. A step that
   calls an action is skipped when only the action changed, unless the filter names the action
   (the #459 hole). Naming `.github/actions/**` everywhere would start both macOS jobs for a
   Gradle edit, so the rule is exact: the filter of the step lists the action it calls.
3. A `uses: ./.github/actions/x` that points at nothing fails only when that step runs, which
   for a path-gated job can be weeks later.

Today there is no action yet. The helpers are checked against made-up workflows below, so the
guards are known to fail when they should and not only to pass on an empty folder.
"""
import re
from pathlib import Path

import yaml

from tests.test_ci_path_filters import covers, filters

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO / ".github" / "workflows"
ACTIONS = REPO / ".github" / "actions"

LOCAL = "./.github/actions/"
OWN_OWNERS = ("actions/", "github/", "./")
GATE = re.compile(r"needs\.changes\.outputs\.(\w+)\s*==\s*'true'")


def action_files() -> list[Path]:
    return sorted(ACTIONS.glob("*/action.yml")) if ACTIONS.is_dir() else []


def local_uses(spec: dict) -> list[tuple[str, str, str]]:
    """(job, action name, `if:` of the step) for every step that calls a local action."""
    found = []
    for job_name, job in (spec.get("jobs") or {}).items():
        for step in job.get("steps") or []:
            uses = str(step.get("uses", ""))
            if uses.startswith(LOCAL):
                found.append((job_name, uses[len(LOCAL):].split("/")[0], str(step.get("if", ""))))
    return found


def unfiltered_calls(spec: dict, available: dict[str, list[str]]) -> list[str]:
    """Steps gated on a path filter whose list does not name the action they call."""
    problems = []
    for job, action, condition in local_uses(spec):
        for gate in GATE.findall(condition):
            patterns = available.get(gate, [])
            path = f".github/actions/{action}/action.yml"
            if not covers(patterns, path):
                problems.append(f"{job}: step uses {action} but filter `{gate}` does not list {path}")
    return problems


def unpinned(texts: dict[str, str]) -> list[str]:
    out = []
    for name, text in texts.items():
        for used in re.findall(r"^\s*(?:- )?uses:\s*(\S+)", text, re.M):
            if used.startswith(OWN_OWNERS):
                continue
            if not re.fullmatch(r"[^@]+@[0-9a-f]{40}", used):
                out.append(f"{name}: {used}")
    return out


def missing_actions(texts: dict[str, str], present: set[str]) -> list[str]:
    out = []
    for name, text in texts.items():
        for used in re.findall(r"^\s*(?:- )?uses:\s*(\S+)", text, re.M):
            if used.startswith(LOCAL) and used[len(LOCAL):].split("/")[0] not in present:
                out.append(f"{name}: {used}")
    return out


def action_problems(name: str, spec: dict, text: str) -> list[str]:
    out = []
    if (spec.get("runs") or {}).get("using") != "composite":
        out.append(f"{name}: not a composite action")
    if not spec.get("description"):
        out.append(f"{name}: no description")
    for step in (spec.get("runs") or {}).get("steps") or []:
        if "run" in step and "shell" not in step:
            out.append(f"{name}: a `run` step without `shell`, which composite actions require")
    # A composite action cannot read `secrets`; a value written like that would be empty.
    if re.search(r"\$\{\{\s*secrets\.", text):
        out.append(f"{name}: reads `secrets.` directly; pass it in as an input")
    return out


#: Workflows whose push trigger uploads a build to testers. A change to a shared action must not
#: ship a build by itself; the action is proven by the CI jobs that call it.
UPLOADS_ON_PUSH = {"testflight.yml"}


def unlisted_in_triggers(spec: dict, name: str) -> list[str]:
    """Events with a `paths:` filter, in a workflow that calls local actions, that omit the action.

    A pull request that changes only the action would otherwise not start the workflow that
    uses it, and the change would meet its first run after the merge.
    """
    # PyYAML reads the key `on` as the boolean True.
    triggers = spec.get("on", spec.get(True)) or {}
    if not isinstance(triggers, dict):
        return []
    out = []
    if name in UPLOADS_ON_PUSH:
        return out
    used = {action for _, action, _ in local_uses(spec)}
    for event, config in triggers.items():
        paths = (config or {}).get("paths") if isinstance(config, dict) else None
        if not paths:
            continue
        for action in sorted(used):
            if not covers(paths, f".github/actions/{action}/action.yml"):
                out.append(f"{name}: `{event}` has a paths filter that does not list the action {action}")
    return out


def all_texts() -> dict[str, str]:
    texts = {w.name: w.read_text(encoding="utf-8") for w in sorted(WORKFLOWS.glob("*.yml"))}
    texts.update({f"actions/{a.parent.name}": a.read_text(encoding="utf-8") for a in action_files()})
    return texts


# --- what the repository does today -------------------------------------------------------

def test_third_party_steps_in_actions_are_pinned_to_a_commit():
    assert unpinned(all_texts()) == []


def test_every_local_action_a_workflow_calls_exists():
    present = {a.parent.name for a in action_files()}
    assert missing_actions(all_texts(), present) == []


def test_every_action_is_composite_documented_and_without_secrets():
    problems = []
    for path in action_files():
        text = path.read_text(encoding="utf-8")
        problems += action_problems(path.parent.name, yaml.safe_load(text), text)
    assert problems == []


def test_a_step_that_calls_an_action_is_gated_by_a_filter_that_names_it():
    spec = yaml.safe_load((WORKFLOWS / "ci.yml").read_text(encoding="utf-8"))
    assert unfiltered_calls(spec, filters()) == []


def test_a_workflow_with_a_paths_trigger_lists_the_actions_it_calls():
    problems = []
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        problems += unlisted_in_triggers(yaml.safe_load(workflow.read_text(encoding="utf-8")), workflow.name)
    assert problems == []


def test_the_java_and_gradle_pair_is_written_once_outside_ci_yml():
    """setup-java next to setup-gradle is the action `setup-android-build`; a copy drifts from it."""
    copies = []
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        if workflow.name == "ci.yml":
            continue  # its jobs gate each step and cache differently; stage 4.1 leaves it as it is
        if "actions/setup-java" in workflow.read_text(encoding="utf-8"):
            copies.append(workflow.name)
    assert copies == []


def test_kvm_and_the_screenshot_emulator_are_written_once_outside_ci_yml():
    """`enable-kvm`, `android-system-image` and `run-android-emulator` are the one copy of these steps.

    ci.yml keeps its own: its UI tests run on API 30 and each step is gated by a path filter.
    android-release-smoke keeps its own emulator settings (API 34, default size) but not its KVM step.
    """
    copies = []
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        if workflow.name == "ci.yml":
            continue
        text = workflow.read_text(encoding="utf-8")
        if "kvm4all" in text:
            copies.append(f"{workflow.name}: KVM rule")
        if "system-images;android-34" in text:
            copies.append(f"{workflow.name}: system image download")
        if "cores: 4" in text:
            copies.append(f"{workflow.name}: emulator sized for the screenshots")
    assert copies == []


# --- the guards themselves: each one is seen to fail ---------------------------------------

def test_an_unpinned_step_inside_an_action_is_found():
    assert unpinned({"actions/x": "    - uses: acme/setup@v3\n"}) == ["actions/x: acme/setup@v3"]
    assert unpinned({"actions/x": f"    - uses: acme/setup@{'a' * 40}\n"}) == []


def test_a_call_to_an_action_that_does_not_exist_is_found():
    text = {"ci.yml": "      - uses: ./.github/actions/setup-java\n"}
    assert missing_actions(text, set()) == ["ci.yml: ./.github/actions/setup-java"]
    assert missing_actions(text, {"setup-java"}) == []


def test_an_action_that_is_not_composite_or_reads_secrets_is_found():
    spec = {"runs": {"using": "node20"}}
    assert "x: not a composite action" in action_problems("x", spec, "")
    spec = {"description": "d", "runs": {"using": "composite", "steps": [{"run": "echo hi"}]}}
    assert any("without `shell`" in p for p in action_problems("x", spec, ""))
    assert any("secrets." in p for p in action_problems("x", spec, "token: ${{ secrets.TOKEN }}"))
    ok = {"description": "d", "runs": {"using": "composite", "steps": [{"run": "echo hi", "shell": "bash"}]}}
    assert action_problems("x", ok, "") == []


def test_a_filter_that_does_not_name_the_action_it_gates_is_found():
    spec = {"jobs": {"android-unit": {"steps": [
        {"if": "needs.changes.outputs.android == 'true'", "uses": "./.github/actions/setup-java"},
    ]}}}
    assert unfiltered_calls(spec, {"android": ["android/**", ".github/workflows/ci.yml"]}) == [
        "android-unit: step uses setup-java but filter `android` does not list "
        ".github/actions/setup-java/action.yml"
    ]
    assert unfiltered_calls(spec, {"android": [".github/actions/setup-java/**"]}) == []


def test_a_step_without_a_path_gate_needs_no_filter():
    spec = {"jobs": {"backend": {"steps": [{"uses": "./.github/actions/setup-python"}]}}}
    assert unfiltered_calls(spec, {}) == []


def test_a_paths_trigger_that_leaves_out_the_action_is_found():
    spec = {
        "on": {"pull_request": {"paths": ["android/**"]}},
        "jobs": {"smoke": {"steps": [{"uses": "./.github/actions/setup-android-build"}]}},
    }
    assert unlisted_in_triggers(spec, "smoke.yml") == [
        "smoke.yml: `pull_request` has a paths filter that does not list the action setup-android-build"
    ]
    spec["on"]["pull_request"]["paths"].append(".github/actions/setup-android-build/**")
    assert unlisted_in_triggers(spec, "smoke.yml") == []
    assert unlisted_in_triggers({"on": {"workflow_dispatch": None}, "jobs": spec["jobs"]}, "x.yml") == []
