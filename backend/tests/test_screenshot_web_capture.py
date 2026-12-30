"""The web help pictures must not show a loading spinner (two of #697 did)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "scripts" / "web-screenshot-capture.mjs"
SCRIPT = ROOT / "scripts" / "web-screenshots.mjs"

# A page whose spinner either goes away when waited for, or never does.
HARNESS = """
const { capture } = await import(process.argv[1]);
const loads = process.argv[2] !== 'stuck';
const calls = [];
const node = (who) => ({
  locator: () => ({ first: () => ({ waitFor: async () => {
    calls.push(who + ':wait-for-spinner');
    if (!loads) throw new Error('timeout');
  } }) }),
  screenshot: async () => calls.push(who + ':screenshot'),
});
const page = { ...node('page'), waitForTimeout: async (ms) => calls.push('pause:' + ms) };
const spinnerLocator = page.locator;
page.locator = (selector) => selector.includes('spinner')
  ? spinnerLocator(selector)
  : { first: () => ({ ...node('element'), waitFor: async () => {
      if (process.argv[2] === 'missing') throw new Error('timeout');
    } }) };
if (process.argv[4]) page.locator = (selector) => selector.includes('spinner')
  ? spinnerLocator(selector)
  : { first: () => ({ waitFor: async () => {
      calls.push('chart:wait');
      if (process.argv[4] === 'undrawn') throw new Error('timeout');
    } }) };
const written = await capture(page, 'x', 'x.png', {
  selector: process.argv[3] || undefined, drawn: process.argv[4] ? '.chart canvas' : undefined, timeout: 1 });
console.log('RESULT ' + JSON.stringify({ written, calls }));
"""


def run(state: str, selector: str = "", chart: str = "") -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    out = subprocess.run(
        [node, "--input-type=module", "-e", HARNESS, CAPTURE.as_uri(), state, selector, chart],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    return json.loads(out.split("RESULT ", 1)[1])


@pytest.mark.parametrize("selector, who", [("", "page"), ('[data-testid="p"]', "element")])
def test_it_waits_for_the_spinner_before_the_picture(selector, who):
    assert run("loads", selector) == {
        "written": True, "calls": [f"{who}:wait-for-spinner", f"{who}:screenshot"]}


@pytest.mark.parametrize("selector", ["", '[data-testid="p"]'])
def test_a_spinner_that_stays_means_no_picture(selector):
    result = run("stuck", selector)
    assert result["written"] is False
    assert not [c for c in result["calls"] if c.endswith(":screenshot")]


def test_a_missing_element_means_no_picture_of_the_page_instead():
    result = run("missing", '[data-testid="p"]')
    assert result["written"] is False
    assert not [c for c in result["calls"] if c.endswith(":screenshot")]


def test_a_chart_is_waited_for_before_the_picture():
    assert run("loads", chart="drawn") == {"written": True, "calls": [
        "page:wait-for-spinner", "chart:wait", "pause:1500", "page:screenshot"]}


def test_a_chart_that_is_never_drawn_means_no_picture():
    result = run("loads", chart="undrawn")
    assert result["written"] is False
    assert "page:screenshot" not in result["calls"]


def test_the_hive_picture_waits_for_its_chart():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "'hive-detail-web', { drawn: '.dash-chart-box canvas' }" in source


def test_the_web_script_takes_every_picture_through_it():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "from './web-screenshot-capture.mjs'" in source
    assert ".screenshot(" not in source


def test_the_dashboard_picture_waits_for_the_summary():
    source = SCRIPT.read_text(encoding="utf-8")
    picture = source.index("shot(page, 'dashboard-apiary-list')")
    assert "getByTestId('home-summary').waitFor(" in source[:picture]
