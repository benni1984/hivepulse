"""A merge does not repeat a Mac job its pull request already ran on exactly these files.

The squash commit holds the same iOS files as the head of the pull request whenever nothing else
touched them, and the job took about 45 minutes on a macOS runner. What matters here is when it is
NOT skipped: an unproven, owed or manual run has to go on running, because a skip that is wrong is
a green check about untested code.
"""
import importlib.util
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("proven_in_pr", REPO / "scripts/proven_in_pr.py")
proven_in_pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proven_in_pr)

CI = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def filter_paths(name: str) -> list[str]:
    block = re.search(rf"^            {name}:\n((?:\s+(?:#.*|- '.*')\n)+)", CI, re.M).group(1)
    return [re.sub(r"/\*\*$", "", p) for p in re.findall(r"- '(.*)'", block)]


def test_the_paths_compared_are_the_paths_the_filter_looks_at():
    for name, (job_name, paths) in proven_in_pr.MAC_JOBS.items():
        # ci.yml is no longer in the filters (scripts/ci_mac_section_changed.py decides that), but a
        # proof still compares the whole file: stricter, so never wrong.
        assert sorted(paths) == sorted({*filter_paths(name), ".github/workflows/ci.yml"}), (
            f"{name}: the proof compares other files than the filter")
        assert f"    name: {job_name}\n" in CI


def patch(monkeypatch, *, head="abc", same=True, passed=True, fetched=True):
    monkeypatch.setattr(proven_in_pr, "pull_request_head", lambda repo, sha: head)
    monkeypatch.setattr(proven_in_pr, "same_files", lambda here, there, paths: same)
    monkeypatch.setattr(proven_in_pr, "job_passed", lambda repo, h, job: passed)

    class Done:
        returncode = 0 if fetched else 1

    monkeypatch.setattr(proven_in_pr.subprocess, "run", lambda *a, **k: Done())


def test_the_same_files_and_a_real_pass_are_proof(monkeypatch):
    patch(monkeypatch)
    assert proven_in_pr.proven("o/r", "sha") == ["ios", "ios_hornets"]


def test_other_files_prove_nothing(monkeypatch):
    patch(monkeypatch, same=False)
    assert proven_in_pr.proven("o/r", "sha") == []


def test_a_job_that_did_not_really_pass_proves_nothing(monkeypatch):
    patch(monkeypatch, passed=False)
    assert proven_in_pr.proven("o/r", "sha") == []


def test_a_push_without_exactly_one_pull_request_proves_nothing(monkeypatch):
    patch(monkeypatch, head=None)
    assert proven_in_pr.proven("o/r", "sha") == []


def test_a_head_commit_that_cannot_be_fetched_proves_nothing(monkeypatch):
    patch(monkeypatch, fetched=False)
    assert proven_in_pr.proven("o/r", "sha") == []


def test_a_missing_ref_is_not_the_same_files(monkeypatch):
    monkeypatch.setattr(proven_in_pr, "fingerprint", lambda ref, paths: ["abc"] if ref == "here" else [])
    assert not proven_in_pr.same_files("here", "", ["ios"])
    assert not proven_in_pr.same_files("here", "there", ["ios"])


def test_nothing_on_either_side_is_not_proof(monkeypatch):
    monkeypatch.setattr(proven_in_pr, "fingerprint", lambda ref, paths: ["-", "-"])
    assert not proven_in_pr.same_files("here", "there", ["a", "b"])


def test_a_skip_notice_is_not_a_pass():
    skipped = {"name": "iOS build & test", "status": "completed", "conclusion": "success",
               "steps": [{"name": "Skip notice", "conclusion": "success"}]}
    assert proven_in_pr.owed_jobs.verdict(skipped) is None


def test_ci_resolves_an_owed_or_manual_run_before_a_proof():
    resolve = CI[CI.index("      - name: Resolve what to run"):]
    resolve = resolve[: resolve.index("done")]
    assert resolve.index('"$MANUAL" = "true"') < resolve.index('"${!proven}" = "true"')
    assert "elif" in resolve, "a proof must never override an owed or manual run"


def test_the_proof_only_runs_for_a_push_to_main():
    step = CI[CI.index("      - name: Find what the pull request already proved"):]
    step = step[: step.index("      - name: Resolve what to run")]
    assert "github.event_name == 'push' && github.ref == 'refs/heads/main'" in step
