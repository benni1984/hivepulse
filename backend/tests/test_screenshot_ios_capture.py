"""The iPhone help pictures must not show an error or an unloaded map (#839)."""

import json
import re
from pathlib import Path

from app.schemas import HornetStatsOut

ROOT = Path(__file__).resolve().parents[2]
UI_TEST = (ROOT / "ios/HivePulseUITests/ScreenshotUITests.swift").read_text(encoding="utf-8")
MOCKS = (ROOT / "ios/HivePulse/Testing/MockURLProtocol.swift").read_text(encoding="utf-8")


def block(source: str, start: str) -> str:
    """From `start` up to the closing brace or bracket on the same indentation."""
    body = source[source.index(start):]
    return body[:re.search(r"\n    [}\]]", body).end()]


def test_the_hornet_tracker_gets_an_answer_it_can_read():
    handlers = block(MOCKS, "static let authenticatedHandlers:")
    assert '"hornets/stats"' in handlers
    answer = re.search(r'hornetStatsJSON = """\s*(\{.*?\})\s*"""', MOCKS, re.S).group(1)
    assert set(json.loads(answer)) == set(HornetStatsOut.model_fields)


def test_a_screen_with_an_alert_is_not_written():
    snap = block(UI_TEST, "private func snap(")
    guard = snap.index("app.alerts.firstMatch.exists")
    assert guard < snap.index("return") < snap.index(".write(to: url)")


def test_the_members_map_waits_for_its_tiles():
    capture = block(UI_TEST, "func test_capture_members_supporter()")
    assert capture.index("forTimeInterval: mapTileWait") < capture.index('snap("10-members-supporter"')
