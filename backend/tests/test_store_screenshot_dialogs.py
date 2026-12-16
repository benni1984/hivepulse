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


class LoginScreen:
    """French login screen: the link's own text contains the login button's label."""

    def __init__(self, module, monkeypatch, missed_taps=0, dialog_at=None):
        self.taps, self.looks = 0, 0
        link, login = module.S("action_sign_in_with_email"), module.S("action_login")
        assert login in link, "the case this test is about"
        clock = [0.0]
        monkeypatch.setattr(module.time, "time", lambda: clock[0])
        monkeypatch.setattr(module.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s))
        dialog_left = [1 if dialog_at else 0]

        def dump():
            self.looks += 1
            if dialog_left[0] and self.looks >= dialog_at:
                return "dialog"
            return login if self.taps > missed_taps else link

        def tap(seen, text):
            self.taps += 1

        def dismiss(seen):
            if seen != "dialog":
                return None
            dialog_left[0] = 0
            return "Pixel Launcher isn't responding"

        monkeypatch.setattr(module.A, "get_ui_dump", dump)
        monkeypatch.setattr(module.A, "tap_node", tap)
        monkeypatch.setattr(module.A, "dismiss_blocking_system_dialog", dismiss)


def test_a_tap_that_missed_is_tried_again_although_the_link_names_the_login(store, monkeypatch):
    screen = LoginScreen(store, monkeypatch, missed_taps=1)
    store.reveal_email_form()
    assert screen.taps == 2


def test_a_dialog_over_the_link_is_not_taken_for_an_open_form(store, monkeypatch):
    # Look 1 finds the link, the dialog appears before the first tap.
    screen = LoginScreen(store, monkeypatch, dialog_at=2)
    store.reveal_email_form()
    assert screen.taps == 1
