"""A red job on main stays owed until it has really run and passed.

The path filters compare a push with the commit before it, so a merge that failed was forgotten by
the next one: nothing re-tested it, and nothing deployed it.
"""
import importlib.util
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("owed_jobs", REPO / "scripts/owed_jobs.py")
owed_jobs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owed_jobs)


def job(name, conclusion, ran=True):
    skip = {"name": "Skip notice", "conclusion": "skipped" if ran else "success"}
    return {"name": name, "status": "completed", "conclusion": conclusion, "steps": [skip]}


def test_a_failed_job_is_owed():
    assert "ios" in owed_jobs.owed([[job("iOS build & test", "failure")]])


def test_a_stranded_job_without_steps_is_owed():
    stranded = {"name": "iOS build & test", "status": "completed", "conclusion": "cancelled", "steps": []}
    assert "ios" in owed_jobs.owed([[stranded]])


def test_a_skip_notice_does_not_pay_the_debt():
    runs = [[job("Backend (pytest)", "success", ran=False)], [job("Backend (pytest)", "failure")]]
    assert "backend" in owed_jobs.owed(runs)


def test_a_real_pass_pays_the_debt():
    runs = [[job("Backend (pytest)", "success")], [job("Backend (pytest)", "failure")]]
    assert owed_jobs.owed(runs) == set()


def test_a_job_still_running_says_nothing():
    running = {"name": "Web build & test", "status": "in_progress", "conclusion": None, "steps": []}
    assert "web" in owed_jobs.owed([[running], [job("Web build & test", "failure")]])


def test_a_failed_gate_leaves_the_deploy_owed():
    assert "deployable" in owed_jobs.owed([[job("Backend (pytest)", "failure")]])


def test_a_failed_deploy_is_owed_until_production_succeeds():
    failed = [job("E2E tests against staging", "failure"), job("Deploy production to Vercel", "skipped")]
    nothing = [job("Deploy production to Vercel", "skipped")]
    deployed = [job("Deploy production to Vercel", "success")]
    assert "deployable" in owed_jobs.owed([nothing, failed])
    assert "deployable" not in owed_jobs.owed([deployed, failed])


def test_every_job_name_the_script_knows_exists_in_the_workflow():
    workflow = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    for name in [*owed_jobs.GATES, *owed_jobs.DEPLOYS]:
        assert f"    name: {name}\n" in workflow, f"no job is called {name!r} any more"


def test_the_workflow_asks_for_what_is_owed():
    workflow = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "scripts/owed_jobs.py" in workflow
    assert "actions: read" in workflow
    for name in [*owed_jobs.GATES.values(), "deployable"]:
        assert f"steps.owed.outputs.{name}" in workflow, f"{name} is computed and then ignored"
