"""The Android release gets its Firebase config from a secret (#835).

The repository holds a placeholder, which builds without complaint and never receives a push. So
the release must write the real file before it builds, and must stop when it cannot.
"""
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from tests.actions_expand import expanded

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("write_google_services", REPO / "scripts" / "write_google_services.py")
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)


def config(project="hivepulse-1234", package="com.hivepulse.app") -> str:
    return json.dumps({
        "project_info": {"project_id": project},
        "client": [{"client_info": {"android_client_info": {"package_name": package}}}],
    })


def test_a_real_config_is_written(tmp_path, monkeypatch):
    monkeypatch.setenv(script.VARIABLE, config())
    target = tmp_path / "google-services.json"
    assert script.main(target) == 0
    assert json.loads(target.read_text(encoding="utf-8"))["project_info"]["project_id"] == "hivepulse-1234"


@pytest.mark.parametrize("value", [
    "",
    "not json",
    "[]",
    config(project="hivepulse-placeholder"),
    config(package="com.example.other"),
    json.dumps({"type": "service_account", "private_key": "x"}),
])
def test_anything_else_stops_the_release_and_writes_nothing(value, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(script.VARIABLE, value)
    target = tmp_path / "google-services.json"
    assert script.main(target) == 1
    assert not target.exists()
    assert "::error::" in capsys.readouterr().err


def test_the_repository_keeps_the_placeholder():
    text = (REPO / "android" / "app" / "google-services.json").read_text(encoding="utf-8")
    assert script.problem_with(text) == f"{script.VARIABLE} is the placeholder file."


def test_the_release_writes_the_config_before_it_builds():
    workflow = yaml.safe_load((REPO / ".github" / "workflows" / "android-release.yml").read_text(encoding="utf-8"))
    steps = expanded(workflow["jobs"]["bundle"]["steps"])
    writes = [i for i, s in enumerate(steps) if "scripts/write_google_services.py" in str(s.get("run", ""))]
    builds = [i for i, s in enumerate(steps) if ":app:bundleRelease" in str(s.get("run", ""))]
    assert len(writes) == 1 and builds and writes[0] < builds[0]
    assert steps[writes[0]]["env"][script.VARIABLE] == "${{ secrets.ANDROID_GOOGLE_SERVICES_JSON }}"
    assert "if" not in steps[writes[0]]
