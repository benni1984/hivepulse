"""The store script's waits click away a system dialog, not only its start-up loops.

Run 49833064436: the launcher hung again after the login screen had appeared, `wait_for_label`
looked behind its dialog for sixty seconds, and French and Polish failed on a healthy app.
"""
import importlib.util
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setenv("SCREENSHOT_LANG", "fr")
    monkeypatch.syspath_prepend(str(REPO / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "store_shots_dialogs", REPO / "scripts/android-store-screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop("store_shots_dialogs", None)


class Screen:
    """A dialog covers the login button until it has been dismissed `dialogs` times."""

    def __init__(self, module, monkeypatch, dialogs, clock_step=25):
        self.left = dialogs
        self.now = 0.0
        label = module.S("action_login")
        monkeypatch.setattr(module.time, "time", lambda: self.now)
        monkeypatch.setattr(module.time, "sleep", lambda s: None)

        def dump():
            self.now += clock_step
            return "dialog" if self.left else label

        def dismiss(seen):
            if seen != "dialog":
                return None
            self.left -= 1
            return "Pixel Launcher isn't responding"

        monkeypatch.setattr(module.A, "get_ui_dump", dump)
        monkeypatch.setattr(module.A, "dismiss_blocking_system_dialog", dismiss)
        monkeypatch.setattr(module, "label_in", lambda seen, key: label if seen == label else None)


def test_waiting_for_a_label_clicks_the_dialog_away_and_gives_the_time_back(store, monkeypatch):
    screen = Screen(store, monkeypatch, dialogs=4)
    assert store.wait_for_label("action_login", timeout=60) == store.S("action_login")
    assert screen.left == 0


def test_a_label_that_never_comes_still_fails(store, monkeypatch):
    Screen(store, monkeypatch, dialogs=0)
    monkeypatch.setattr(store, "label_in", lambda seen, key: None)
    with pytest.raises(TimeoutError):
        store.wait_for_label("action_login", timeout=60)
