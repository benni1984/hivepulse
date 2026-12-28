"""The gate every pull request waits on installs what the lock file pins (#518).

`ci.yml::web` ran `rm -f package-lock.json && npm install`, so each run re-resolved every semver
range and nobody pinned the tree it tested. The deletion was kept for one reason: the lock file is
written on Windows and was believed to lack the Linux binaries `npm run build` needs, sharp's
above all. It carries them now, so the job installs from the lock file like the E2E gate does (#513).
"""
import json
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]


def _install_steps(job: str) -> list[str]:
    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"][job]["steps"]
    return [
        str(step.get("run", "")).strip()
        for step in steps
        if step.get("name") == "Install dependencies"
    ]


def test_the_web_job_installs_from_the_lock_file():
    installs = _install_steps("web")

    assert installs, "the web job has no 'Install dependencies' step any more -- was it renamed?"
    assert installs == ["npm ci"], installs


@pytest.mark.parametrize("job", ["deploy-staging", "deploy-production"])
def test_the_deploy_jobs_install_from_the_lock_file(job):
    """What is deployed is built from the same tree the web job tested."""
    installs = _install_steps(job)

    assert installs == ["npm ci"], installs


def test_the_lock_file_carries_what_a_linux_build_needs():
    """`npm ci` on the Linux runner only works if these are in the lock, with a source and a hash.

    sharp was thought to be the only one missing when the deletion was written, and the first `npm ci`
    run showed @swc/core's linux variant was missing too; if a regenerated lock loses it
    again, this fails here and not on the first pull request after the merge.
    """
    packages = json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))["packages"]

    for name in (
        "node_modules/@img/sharp-linux-x64",
        "node_modules/@img/sharp-libvips-linux-x64",
        "node_modules/@next/swc-linux-x64-gnu",
        "node_modules/@rollup/rollup-linux-x64-gnu",
        # next-intl loads @swc/core to compile next.config.ts, so `next build` dies without it:
        # "Failed to load native binding" on the first run of this job with `npm ci` (#696).
        "node_modules/@swc/core-linux-x64-gnu",
    ):
        entry = packages.get(name)
        assert entry, f"{name} is missing from package-lock.json; `npm ci` would fail on Linux"
        assert entry.get("resolved") and entry.get("integrity"), name
