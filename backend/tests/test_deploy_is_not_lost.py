"""A deploy may only be left to a newer run if that run is going to deploy (#622).

The deploy jobs step aside when main has moved while they waited, so that an older commit never
overwrites a newer one. But the newer run only deploys if its commit changed something the site
serves. A docs-only commit therefore took the deploy over and did nothing with it: neither run
deployed, and both were green.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "newer_run_will_deploy.py"
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"


def _module():
    spec = importlib.util.spec_from_file_location("newer_run_will_deploy", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _will_deploy(*changed: str) -> bool:
    module = _module()
    patterns = module.deployable_patterns(WORKFLOW.read_text(encoding="utf-8"))
    return module.touches_deployable(list(changed), patterns)


def test_a_docs_only_commit_does_not_take_the_deploy_over():
    """The case that happened: #618 landed while #616 was deploying."""
    assert not _will_deploy("docs/subscription-setup.md")


def test_neither_do_app_or_pipeline_changes():
    assert not _will_deploy("android/app/build.gradle.kts", "ios/project.yml", ".github/workflows/ci.yml")


def test_a_change_to_the_site_or_the_api_does():
    assert _will_deploy("docs/features.md", "backend/app/routers/news.py")
    assert _will_deploy("lib/news.ts")
    assert _will_deploy("vercel.json")


def test_the_list_is_read_from_the_workflow_not_copied():
    patterns = _module().deployable_patterns(WORKFLOW.read_text(encoding="utf-8"))
    assert {"app/**", "backend/**", "package.json"} <= set(patterns)
    assert ".github/workflows/ci.yml" not in patterns


def test_both_deploy_jobs_ask_before_stepping_aside():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert workflow.count('newer=$(python3 scripts/newer_run_will_deploy.py "$GITHUB_SHA" "$tip")') == 2
    assert workflow.count('if [ "$newer" = "yes" ]; then') == 2
