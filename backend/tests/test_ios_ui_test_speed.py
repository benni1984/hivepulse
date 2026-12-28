"""Two things keep the iPhone UI tests from waiting for nothing (#797); both are easy to lose."""
import re
from pathlib import Path

IOS = Path(__file__).resolve().parents[2] / "ios"


def test_waits_go_through_the_helper_that_looks_first():
    """`waitForExistence` costs a second even when the element is there."""
    plain = [
        f"{f.name}:{i}"
        for f in sorted((IOS / "HivePulseUITests").glob("*.swift"))
        if f.name != "Waiting.swift"
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"\.waitForExistence\(", line)
    ]
    assert plain == [], "use `appears(within:)` (Waiting.swift)"
    helper = (IOS / "HivePulseUITests" / "Waiting.swift").read_text(encoding="utf-8")
    assert "exists || waitForExistence(timeout: timeout)" in helper


def test_the_app_switches_animations_off_for_ui_tests_and_only_in_debug():
    app = (IOS / "HivePulse" / "HivePulseApp.swift").read_text(encoding="utf-8")
    at = app.index("UIView.setAnimationsEnabled(false)")
    assert app.count("setAnimationsEnabled") == 1
    assert app.rindex("#if DEBUG", 0, at) > app.rfind("#endif", 0, at), "a release build keeps its animations"
    assert '$0 == "-resetKeychain" || $0.hasPrefix("-mock")' in app[:at]
