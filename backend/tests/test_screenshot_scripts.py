"""The screenshot scripts drive the real login screen and have to know its words.

They broke once already: the login screen began tucking the email form behind
"Sign in with an email address instead", the help-page script went on waiting for "Sign In", and
the "Update help page screenshots" job that follows every green CI turned red on main with
nothing in the application to point at.
"""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
STRINGS = ROOT / "android/app/src/main/res/values/strings.xml"
# The hornet tracker's screens, and their words, live in the :hornetkit library.
STRING_FILES = (STRINGS, ROOT / "android/hornetkit/src/main/res/values/strings.xml")


def _string(name: str) -> str:
    for path in STRING_FILES:
        for node in ET.parse(path).getroot().findall("string"):
            if node.get("name") == name:
                return "".join(node.itertext())
    raise AssertionError(f"{name} is not in values/strings.xml")


def test_the_help_script_uses_the_wording_the_app_actually_shows():
    script = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")
    declared = re.search(r'EMAIL_TOGGLE\s*=\s*"([^"]+)"', script)

    assert declared, "android-screenshots.py no longer names the link that opens the email form"
    # If somebody rewords the link in the app, this fails here instead of in a nightly job.
    assert declared.group(1) == _string("action_sign_in_with_email")


def test_the_help_script_opens_the_email_form_before_it_waits_for_sign_in():
    script = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")
    body = script[script.index("def login():"):]

    assert body.index("reach_the_login_form()") < body.index('wait_for("Sign In"')


def test_the_store_script_looks_the_link_up_in_every_language():
    script = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")

    # Looked up by key, so the German listing is photographed with the German link.
    assert 'label_in(dump, "action_sign_in_with_email")' in script
    for folder in ("values", "values-de", "values-fr", "values-es", "values-pl"):
        text = (ROOT / "android/app/src/main/res" / folder / "strings.xml").read_text(encoding="utf-8")
        assert 'name="action_sign_in_with_email"' in text, f"{folder} has no translation"


# ── The walk through the app has to survive new screens ────────────────────────

def test_the_help_script_taps_an_apiary_card_not_just_the_first_wide_row():
    """The home summary sits above the apiary list and has clickable rows of its own. Tapping the
    first wide clickable opened a hive, and the walk through the app lost its place."""
    script = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")

    assert "def tap_first_apiary" in script
    body = script[script.index("def navigate_to_hive_detail"):]
    assert body.index("tap_first_apiary()") < body.index("tap_first_content_item()")

    # The card reads "<count> <label_hives>" in every language of the store listing.
    pattern = re.search(r'APIARY_CARD_TEXT\s*=\s*re\.compile\(r"([^"]+)"', script).group(1)
    for folder in ("values", "values-de", "values-fr", "values-es", "values-pl"):
        tree = ET.parse(ROOT / "android/app/src/main/res" / folder / "strings.xml")
        label = next("".join(n.itertext()) for n in tree.getroot().findall("string") if n.get("name") == "label_hives")
        assert re.match(pattern, f"3 {label}"), f"{folder}: the apiary card text '3 {label}' is not recognised"
    assert not re.match(pattern, "Hive 3")
    store = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")
    assert "A.tap_first_apiary()" in store


def test_the_extra_screens_use_the_wording_the_app_shows():
    script = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")

    for key in ("moves_title", "sharing_title", "treatments_title", "moves_overview_title",
                "tab_hornets", "tab_members", "tab_settings", "calendar_title", "hornet_tab_report",
                "hornet_tab_community", "hornet_tab_traps", "reminder_enabled"):
        assert f'"{_string(key)}"' in script, f'the script no longer says "{_string(key)}" ({key})'


def test_every_extra_screen_is_best_effort():
    """A screen that cannot be reached must not cost the ones that can."""
    script = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")
    main = script[script.index("def main():"):]

    for name in ("capture_home_and_apiary_list", "capture_apiary_screens", "capture_moves_overview",
                 "capture_settings_screens", "capture_hornets_and_members"):
        assert name in main[main.index("best_effort"):] or name in main.split("for extra in (")[1]
    assert "best_effort(extra)" in main


def test_the_apiary_card_is_looked_for_below_the_fold_before_anything_else_is_tapped():
    """The home summary is tall and a lazy list composes only what is on screen, so the cards can
    start below the fold. The old walk then tapped the summary's first row, which opens a hive,
    and every later screenshot of the run failed (all five languages, 2026-10-08)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("android_screenshots", ROOT / "scripts/android-screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def dump(with_card: bool) -> str:
        card = (
            '<node clickable="true" bounds="[40,900][1040,1100]">'
            '<node text="Orchard" bounds="[0,0][1,1]"/><node text="3 hives" bounds="[0,0][1,1]"/></node>'
            if with_card else ""
        )
        summary = '<node clickable="true" bounds="[40,300][1040,500]"><node text="Next inspection" bounds="[0,0][1,1]"/></node>'
        return f"<hierarchy>{summary}{card}</hierarchy>"

    dumps = iter([dump(False), dump(False), dump(True)])
    swipes, taps = [], []
    module.get_ui_dump = lambda *a, **k: next(dumps)
    module.swipe = lambda *a, **k: swipes.append(a)
    module.swipe_tap = lambda x, y, *r: taps.append((x, y))
    module.time.sleep = lambda *a: None

    module.tap_first_apiary()

    assert len(swipes) == 2, "it should scroll until the card appears"
    assert taps == [(40 + 1000 // 3, 1000)], "it should tap the card, not the summary row above it"


def test_a_list_that_is_still_loading_is_waited_for(monkeypatch):
    """The hive list comes from the server, and the walk used to tap one second after opening the
    apiary. On a slow answer there was only the spinner and the whole run failed (#644)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("android_screenshots_loading", ROOT / "scripts/android-screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    fab = '<node clickable="true" content-desc="New Hive" bounds="[692,1875][1038,2022]"/>'
    hive = '<node clickable="true" bounds="[40,500][1040,700]"/>'
    dumps = iter([f"<hierarchy>{fab}</hierarchy>"] * 3 + [f"<hierarchy>{fab}{hive}</hierarchy>"])
    taps = []
    monkeypatch.setattr(module, "get_ui_dump", lambda *a, **k: next(dumps))
    monkeypatch.setattr(module, "swipe_tap", lambda x, y, *r: taps.append((x, y)))
    monkeypatch.setattr(module.time, "sleep", lambda *a: None)

    module.tap_first_content_item()

    assert taps == [(40 + 1000 // 3, 600)]


def test_the_smoke_test_counts_apiaries_not_the_keys_of_the_answer():
    """GET /apiaries is paginated, so `length` was 5 for an account with no apiary at all."""
    workflow = (ROOT / ".github/workflows/android-release-smoke.yml").read_text(encoding="utf-8")
    assert "jq '.total'" in workflow


# ── The eight store screenshots ────────────────────────────────────────────────

STORE_LANGUAGES = ("values", "values-de", "values-fr", "values-es", "values-pl")
STORE_SCREEN_KEYS = ("calendar_title", "moves_overview_title", "treatments_title", "tab_members",
                     "heatmap_section_title", "action_new_inspection", "section_inspections",
                     "last_visit_title")


def test_the_store_script_names_the_eight_screens_the_listing_tells_its_story_with():
    script = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")

    names = re.findall(r'screenshot\("(\d-[a-z-]+)"\)', script)
    assert sorted(names) == [
        "1-apiaries", "2-hive-detail", "3-inspection-form", "4-inspection-frames",
        "5-beekeeping-year", "6-moves-map", "7-treatments", "8-health-map",
    ], "the listing has room for eight, and the new tools belong in it"


def test_the_second_store_picture_waits_for_the_last_visit_card_and_not_only_for_the_list():
    """Picture two is of the card for the last visit (#656). Waiting for the list below it would
    take the picture of a page whose card has not been drawn, or, on a short screen, never get
    one: the card pushes the list out of the dump."""
    script = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")
    body = script[script.index("def capture_hive_detail"):script.index("def capture_inspection_form")]
    assert body.index('S("last_visit_title")') < body.index('screenshot("2-hive-detail")')
    assert "last_visit_title" in STORE_SCREEN_KEYS


def test_every_label_the_new_store_screens_look_up_exists_in_every_store_language():
    """A missing key falls back to English silently; a German listing would show an English word."""
    for folder in STORE_LANGUAGES:
        tree = ET.parse(ROOT / "android/app/src/main/res" / folder / "strings.xml")
        defined = {n.get("name") for n in tree.getroot().findall("string")}
        for key in STORE_SCREEN_KEYS:
            assert key in defined, f"{folder} has no {key}"


def test_the_store_script_does_not_wait_for_words_the_toolbar_icon_already_carries():
    """The icon that opens a screen has the same words as its title in its content description, so
    waiting for them passes before the screen has opened. The script waits for the list to go."""
    script = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")

    for function in ("capture_beekeeping_year", "capture_moves_map", "capture_treatments"):
        body = script[script.index(f"def {function}"):]
        body = body[:body.index("\n\n\n")]
        assert "leave_the_apiary_list()" in body, f"{function} does not wait for the list to go"


# ── What a failed capture leaves behind (#543) ────────────────────────────────


def test_the_store_script_collects_evidence_when_it_fails_before_the_first_screen():
    """A Play-screenshot job waited 275s for the login screen, gave up, and left nothing.

    The per-step failures inside main() have had diagnostics since they were written. Installing,
    setting the per-app locale, signing in and confirming the language run *before* those, had
    none, and they are the ones a cold-booted emulator loses. Without this wrapper the artifact
    is empty and the next reader guesses between a slow boot, a crash on launch and a system
    dialog the UI dump does not match.
    """
    script = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")
    entry = script[script.index('if __name__ == "__main__":'):]

    assert "dump_failure_diagnostics" in entry, (
        "the store script must capture diagnostics for anything that escapes main()"
    )
    assert "except SystemExit" in entry, (
        "main() returns 1 through sys.exit for an incomplete set; that must not be reported as a "
        "crash, and must not re-enter the diagnostics path"
    )


def test_the_diagnostics_say_what_was_on_top_and_keep_the_logcat():
    """A screenshot of a black emulator says nothing; logcat says whether the app died.

    Both are best effort and each sits in its own try, because a failure whose diagnostics throw
    is a failure with no diagnostics at all — which is the state #543 was about.
    """
    script = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")
    body = script[script.index("def dump_failure_diagnostics("):]
    body = body[:body.index("\n\n\n")]

    assert "logcat" in body, "a crash or an ANR is only visible in logcat"
    assert "-t" in body, "the whole buffer is tens of megabytes of emulator noise; take the tail"
    assert "DEBUG_DIR" in body, (
        "the logcat belongs in the gitignored debug directory, never in public/docs/screenshots, "
        "which the workflow commits wholesale"
    )
    assert "dumpsys" in body, "'did the app even start' is the first question every time"
    assert "FATAL EXCEPTION" in body, "the job log should name the crash, not just link a file"
    assert body.count("except Exception") >= 4, (
        "screenshot, UI dump, dumpsys and logcat each need their own guard"
    )


def _helpers(monkeypatch, tmp_path, *, logcat: str, dumpsys: str = ""):
    """Load android-screenshots.py with adb replaced, and its output redirected into tmp_path.

    Static assertions keep the shape of the diagnostics; this one runs them, because the way to
    get this wrong is a typo in an adb argument list that nothing executes until the night it is
    needed — which is exactly how #543 was discovered.
    """
    import importlib.util
    import subprocess

    spec = importlib.util.spec_from_file_location(
        "android_screenshots_under_test", ROOT / "scripts/android-screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[:2] == ["adb", "logcat"]:
            return subprocess.CompletedProcess(cmd, 0, stdout=logcat, stderr="")
        if "dumpsys" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout=dumpsys, stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    monkeypatch.setattr(module, "DEBUG_DIR", str(tmp_path))
    monkeypatch.setattr(module, "screenshot", lambda *a, **k: None)
    monkeypatch.setattr(module, "get_ui_dump", lambda *a, **k: "<hierarchy/>")
    return module, calls


def test_a_failure_writes_the_logcat_tail_and_names_the_crash(monkeypatch, tmp_path, capsys):
    crash = "11-21 14:39:55.000 E AndroidRuntime: FATAL EXCEPTION: main\n"
    module, calls = _helpers(monkeypatch, tmp_path, logcat="boot noise\n" + crash)

    module.dump_failure_diagnostics("store-pl-startup")

    written = list(tmp_path.glob("logcat-*.txt"))
    assert written, "the logcat has to reach the artifact directory"
    assert "FATAL EXCEPTION" in written[0].read_text(encoding="utf-8")
    out = capsys.readouterr().out
    assert "FATAL EXCEPTION" in out, "the job log should name the crash, not only link a file"
    assert any(cmd[:2] == ["adb", "logcat"] and "-t" in cmd for cmd in calls), (
        "take the tail; the whole buffer is tens of megabytes of emulator noise"
    )


def test_a_failure_with_a_clean_log_says_so_rather_than_nothing(monkeypatch, tmp_path, capsys):
    """The informative half of #543: no crash means the emulator was merely slow, and that is a
    different repair from a crash. Silence would leave both looking the same."""
    module, _ = _helpers(monkeypatch, tmp_path, logcat="nothing of note\n",
                         dumpsys="  mResumedActivity: ActivityRecord{u0 com.hivepulse.app/.MainActivity}")

    module.dump_failure_diagnostics("store-pl-startup")

    out = capsys.readouterr().out
    assert "no fatal lines" in out
    assert "com.hivepulse.app/.MainActivity" in out, "say what was on top"


def test_diagnostics_never_raise_even_when_every_probe_fails(monkeypatch, tmp_path, capsys):
    """A failure whose diagnostics throw is a failure with no diagnostics — the state #543 was
    about. The caller is already on its way out; this must not become the error it reports."""
    module, _ = _helpers(monkeypatch, tmp_path, logcat="")
    monkeypatch.setattr(module.subprocess, "run",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("no adb")))
    monkeypatch.setattr(module, "screenshot",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("no adb")))
    monkeypatch.setattr(module, "get_ui_dump",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("no adb")))

    module.dump_failure_diagnostics("store-pl-startup")

    out = capsys.readouterr().out
    assert out.count("[diagnostics]") >= 4, "each probe reports its own failure and moves on"


# ── The dialog the runs kept waiting behind (#551) ────────────────────────────


def _dump(*nodes: str) -> str:
    return "<hierarchy>" + "".join(nodes) + "</hierarchy>"


def _node(text: str, *, clickable: bool = False, bounds: str = "[0,0][100,100]") -> str:
    return (f'<node text="{text}" content-desc="" clickable="{str(clickable).lower()}" '
            f'enabled="true" bounds="{bounds}" />')


ANR = _dump(
    _node("Pixel Launcher isn\u2019t responding".replace("\u2019", "'")),
    _node("Close app", clickable=True, bounds="[70,1170][1010,1296]"),
    _node("Wait", clickable=True, bounds="[70,1296][1010,1422]"),
)


def _screenshot_module(monkeypatch, taps, keys):
    """Load android-screenshots.py with adb replaced by two recorders."""
    import importlib.util
    import subprocess

    spec = importlib.util.spec_from_file_location(
        "android_screenshots_anr", ROOT / "scripts/android-screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def fake_run(cmd, **kwargs):
        if cmd[:4] == ["adb", "shell", "input", "tap"]:
            taps.append((int(cmd[4]), int(cmd[5])))
        if cmd[:4] == ["adb", "shell", "input", "keyevent"]:
            keys.append(cmd[4])
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    monkeypatch.setattr(module.time, "sleep", lambda *_: None)
    return module


def test_an_anr_dialog_is_tapped_away_and_named(monkeypatch):
    """Our app was resumed and healthy the whole time; the launcher's dialog was in front."""
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)

    message = module.dismiss_blocking_system_dialog(ANR)

    assert message is not None and "responding" in message
    # "Wait" and not "Close app": the hung process is the launcher, not us, and closing it
    # invites the same hang again on the way back.
    assert taps == [(540, 1359)], taps


def test_an_ordinary_screen_is_left_alone(monkeypatch):
    """A helper that dismissed anything it found would tap through a real failure and
    photograph the wrong screen."""
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)

    ordinary = _dump(_node("My Apiaries"), _node("Sign In", clickable=True))

    assert module.dismiss_blocking_system_dialog(ordinary) is None
    assert taps == []


def test_a_dialog_with_no_button_we_know_still_gets_closed(monkeypatch):
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)

    message = module.dismiss_blocking_system_dialog(
        _dump(_node("Something keeps stopping"), _node("Report", clickable=True)))

    assert message is not None
    assert taps == [], "an unknown button is not a button to press"
    assert keys == ["KEYCODE_BACK"]


def test_both_waiting_loops_dismiss_it():
    """The store capture is where it bit, and the help-page capture reaches the same first
    launch through the same cold emulator."""
    store = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")
    helper = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")

    launch = store[store.index("def install_in_language"):]
    launch = launch[:launch.index("\n\n\n")]
    assert "dismiss_blocking_system_dialog" in launch

    wait = helper[helper.index("def wait_for("):]
    wait = wait[:wait.index("\n\n\n")]
    assert "dismiss_blocking_system_dialog" in wait


def test_dismissing_gives_the_time_back_instead_of_spending_an_attempt():
    """Three attempts of ninety seconds is already the second widening of this loop. A dialog
    that ate a minute must not also cost an attempt, or the fix is just a slower failure."""
    store = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")
    launch = store[store.index("def install_in_language"):]
    launch = launch[:launch.index("\n\n\n")]

    assert "deadline = max(deadline" in launch, "the deadline has to move when a dialog is gone"
    assert "continue" in launch, "and the poll resumes rather than falling through to a sleep"


# ── And the dialog that would not stay dismissed (#608) ───────────────────────


def test_a_dialog_that_keeps_coming_back_gives_up_instead_of_holding_the_runner(monkeypatch):
    """The failure this is named after: run 48287871119 printed the same dismissal line every
    seven seconds for 47 minutes, walked into `timeout-minutes: 60`, and GitHub reported that as
    `cancelled` -- indistinguishable at a glance from somebody pressing a button. The release
    build itself had succeeded in five minutes."""
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)

    # A launcher hanging again every seven seconds, exactly as the log showed it.
    clock = [1000.0]
    monkeypatch.setattr(module.time, "time", lambda: clock[0])

    dismissals = 0
    with pytest.raises(module.SystemDialogStorm) as caught:
        for _ in range(500):
            module.dismiss_blocking_system_dialog(ANR)
            dismissals += 1
            clock[0] += 7

    assert dismissals == module.SYSTEM_DIALOG_MAX_DISMISSALS, (
        f"gave up after {dismissals} dismissals, not {module.SYSTEM_DIALOG_MAX_DISMISSALS}")
    # Ninety seconds instead of fifty-five minutes.
    assert clock[0] - 1000.0 <= module.SYSTEM_DIALOG_BUDGET_SECONDS
    # And it says which dialog, so the diagnosis is a glance and not a log read.
    assert "responding" in str(caught.value)
    assert "#608" in str(caught.value)


def test_the_budget_is_wall_clock_too_not_only_a_count(monkeypatch):
    """A launcher that hangs every half minute would never reach twelve inside a sane run, and
    waiting ten minutes for it is the same held runner by a slower route."""
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)

    clock = [1000.0]
    monkeypatch.setattr(module.time, "time", lambda: clock[0])

    with pytest.raises(module.SystemDialogStorm):
        for _ in range(500):
            module.dismiss_blocking_system_dialog(ANR)
            clock[0] += 40

    assert clock[0] - 1000.0 <= module.SYSTEM_DIALOG_BUDGET_SECONDS + 40


def test_one_hang_per_language_is_not_a_storm(monkeypatch):
    """The store captures relaunch the app once per listing language and each cold start may
    legitimately hang the launcher once. Five of those, minutes apart, must still photograph
    five listings -- a budget that counted them together would turn the fix into a new failure."""
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)

    clock = [1000.0]
    monkeypatch.setattr(module.time, "time", lambda: clock[0])

    for _ in range(5):
        assert module.dismiss_blocking_system_dialog(ANR) is not None
        clock[0] += module.SYSTEM_DIALOG_FORGET_SECONDS + 1


def test_an_ordinary_screen_never_counts_against_the_budget(monkeypatch):
    """Polling a healthy screen runs through the same helper hundreds of times per run."""
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)

    ordinary = _dump(_node("My Apiaries"), _node("Sign In", clickable=True))
    for _ in range(200):
        assert module.dismiss_blocking_system_dialog(ordinary) is None
    assert module._system_dialog_bursts == {}


def test_the_bound_sits_in_the_helper_so_a_fourth_waiting_loop_inherits_it():
    """Three loops hand the time back when a dialog is dismissed, and a fourth will be written
    one day. The budget is in `dismiss_blocking_system_dialog`, which all of them go through, so
    none of them carries a count of its own and none of them can forget to."""
    helper = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")
    store = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")

    body = helper[helper.index("def dismiss_blocking_system_dialog("):]
    body = body[:body.index(chr(10) * 3)]
    assert "note_system_dialog(message)" in body, (
        "the budget has to be spent inside the helper every loop calls")

    # Every place that hands time back for a dismissal, and nothing else, so this test fails if
    # a loop grows its own private counter instead.
    assert helper.count("deadline = max(deadline") == 3
    # The store script has four: the wait for the first screen, the email-form wait, the first
    # look in login() and wait_for_label (all call the bounded helper, none counts for itself).
    assert store.count("deadline = max(deadline") == 4
    assert "SYSTEM_DIALOG_MAX_DISMISSALS" not in store, (
        "the store script reads the budget through the shared helper, not a copy of it")


def test_the_email_form_link_is_tapped_until_the_form_is_actually_open():
    """A tap that did not land must not read like one that did (#564).

    Both scripts used to tap the link once, sleep a second and return. The next wait then sat
    for a minute on a login button that was never coming, and the run died sixty seconds and
    one control away from the truth — "action_login never appeared", when what had happened was
    that a tap went beside a link the emulator had not finished laying out. Five of these jobs
    run at once; it took whichever two runners were slowest that morning, which is why it read
    as a language problem and was not one.
    """
    for name, opened in (
        ("scripts/android-store-screenshots.py", 'label_in(A.get_ui_dump(), "action_login")'),
        ("scripts/android-screenshots.py", '"Sign In" in get_ui_dump()'),
    ):
        script = (ROOT / name).read_text(encoding="utf-8")
        body = script[script.index("def reveal_email_form("):]
        body = body[:body.index("\n\n\n")]

        assert "for attempt in range(" in body, f"{name}: one tap is not a retry"
        assert opened in body, (
            f"{name}: the retry has to look for the form it opened, or it is a sleep with a "
            f"loop around it"
        )
        assert "raise TimeoutError" in body, (
            f"{name}: giving up quietly only moves the complaint downstream, where it names "
            f"the wrong control"
        )


def test_the_scripts_close_the_tour_instead_of_looking_for_the_carousel():
    """The tour runs *on* the apiary list now, not instead of it (#449).

    Both scripts used to find the apiary list and conclude the tour was over, because the
    carousel had been a screen of its own. Once the tour became an overlay the list was in the
    dump the whole time, so that test said "gone" while the tour was up — and its caption card,
    being a real view, swallowed the taps meant for what was behind it. The smoke test then died
    at "Timed out waiting for: 'Inspections'", a screen it never reached.

    So: look for the tour first, and close it by the button that exists.
    """
    strings = (ROOT / "android/app/src/main/res/values/strings.xml").read_text(encoding="utf-8")
    assert 'name="tour_close"' in strings, "the button the scripts tap has to exist"
    assert 'name="tour_skip"' not in strings, "the carousel's button is gone; nothing may want it"

    for name, helper in (
        ("scripts/android-screenshots.py", "def skip_guided_tour_if_shown("),
        ("scripts/android-store-screenshots.py", "def skip_guided_tour("),
    ):
        script = (ROOT / name).read_text(encoding="utf-8")
        body = script[script.index(helper):]
        body = body[:body.index("\n\n\n")]
        code = body[body.index('"""', body.index('"""') + 3):]  # past the docstring

        assert "tour_close" in code or "TOUR_CLOSE" in code, f"{name}: closes nothing"
        assert "tour_skip" not in code and 'text="Skip"' not in code, (
            f"{name}: still reaching for the carousel's button"
        )
        # The apiary list is visible *underneath* the tour, so finding it proves nothing until
        # the tour has been dealt with. Order is the whole fix.
        assert code.index("tour_close" if "tour_close" in code else "TOUR_CLOSE") < code.index(
            "screen_apiaries" if "screen_apiaries" in code else "My Apiaries"
        ), f"{name}: checks for the apiary list before the tour, which is what broke"


def test_the_help_script_waits_for_the_login_screen_before_it_demands_the_link():
    """Strictness needs patience in front of it (#564).

    `reveal_email_form` raises now instead of returning quietly, which is right — but the
    silence used to be what gave a cold emulator its extra half minute, and removing it without
    putting the waiting somewhere else only made the run die earlier, on "neither the login form
    nor the link to it appeared within 12s" while the app was still starting.
    """
    script = (ROOT / "scripts/android-screenshots.py").read_text(encoding="utf-8")
    assert "reach_the_login_form()" in script[script.index("def login():"):]
    body = script[script.index("def reach_the_login_form("):]
    body = body[:body.index("\n\n\n")]

    assert body.index("wait_for_the_login_screen()") < body.index("reveal_email_form()"), (
        "the app has to be on the sign-in screen before anything insists on the link"
    )

    waiter = script[script.index("def wait_for_the_login_screen("):]
    waiter = waiter[:waiter.index("\n\n\n")]
    assert "dismiss_blocking_system_dialog" in waiter, (
        "the launcher's ANR dialog covers our screen while the app is healthy (#551)"
    )


def test_the_link_is_looked_for_before_the_login_button():
    """Order again, and the same shape as the tour (#564).

    Asking "is the login button there?" before dealing with the link that hides the form reads
    as "already open" in four of the five store languages, because the login label is a
    substring of something else on that screen: of the link itself in French, Spanish and
    Polish, and of the subtitle in German. English escapes by a capital letter — "Sign In" is
    not inside "Sign in with an email address instead" — so the wrong order passes in English
    and kills everything else on "Editable field 0 not found", a form nobody had opened.
    """
    for name, toggle, login in (
        ("scripts/android-store-screenshots.py",
         'label_in(dump, "action_sign_in_with_email")', 'label_in(dump, "action_login")'),
        ("scripts/android-screenshots.py", "EMAIL_TOGGLE in dump", '"Sign In" in dump'),
    ):
        script = (ROOT / name).read_text(encoding="utf-8")
        body = script[script.index("def reveal_email_form("):]
        body = body[:body.index("\n\n\n")]
        code = body[body.index('"""', body.index('"""') + 3):]

        assert code.index(toggle) < code.index(login), (
            f"{name}: the login label can be on screen while the form is still hidden, so the "
            f"link has to be looked for first"
        )


def test_the_login_label_really_is_a_substring_in_those_languages():
    """The fixture behind the test above, so nobody 'tidies' the order back (#564).

    If a future wording made these independent, the order would stop mattering and the comment
    explaining it would start lying. Then this fails and says so.
    """
    import re

    caught = []
    for folder in ("values-fr", "values-es", "values-pl"):
        text = (ROOT / "android/app/src/main/res" / folder / "strings.xml").read_text(encoding="utf-8")

        def value(key: str) -> str:
            return re.search(rf'<string name="{key}">(.*?)</string>', text, re.S).group(1)

        if value("action_login") in value("action_sign_in_with_email"):
            caught.append(folder)

    assert caught == ["values-fr", "values-es", "values-pl"], (
        f"only {caught} still contain the login label inside the link — if that changed on "
        f"purpose, the comments in reveal_email_form need rewriting, not the order"
    )


# ── The picture Apple wants of the purchase itself ─────────────────────────────

IOS_SHOTS = ROOT / "ios/HivePulseUITests/ScreenshotUITests.swift"


def test_the_paywall_is_photographed_at_all():
    """Apple requires one image per in-app purchase, showing where it is bought inside the app.
    A missing one rejects the product rather than the app, and nothing else in this repository
    would notice. `test_capture_members_supporter` is not it: that is the health map a supporter
    already has, not the screen where the subscription is bought."""
    swift = IOS_SHOTS.read_text(encoding="utf-8")

    assert "func test_capture_supporter_paywall" in swift
    assert '"31-supporter-paywall"' in swift


def test_the_paywall_capture_stands_the_store_in():
    """A simulator has no store account, so without the mock the real service reaches only
    "cannot be bought here" — and a reviewer reads a picture of that as a broken purchase. The
    shot also has to wait for the offer, which arrives asynchronously, or it catches a paywall
    with nothing on it."""
    swift = IOS_SHOTS.read_text(encoding="utf-8")
    body = swift[swift.index("func test_capture_supporter_paywall"):]
    body = body[:body.index(chr(10) + "    }")]

    assert "-mockStoreOffers" in body, "the capture would photograph an unavailable purchase"
    assert body.index("supporterBuy_") < body.index('snap("31-supporter-paywall"'),         "it must wait for the price before taking the picture"


def test_the_mock_till_says_what_the_real_one_will_say():
    """The picture goes to Apple beside the product, so the stand-in must not show a name the
    store never shows. App Store Connect carries "HivePulse Supporter" in all five languages."""
    mock = (ROOT / "ios/HivePulse/Testing/MockPurchaseService.swift").read_text(encoding="utf-8")

    assert 'title: "HivePulse Supporter"' in mock


def _login_module(monkeypatch, taps):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "android_screenshots_login_recovery", ROOT / "scripts/android-screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "tap", lambda x, y: taps.append((x, y)))
    monkeypatch.setattr(module, "keyevent", lambda *_: None)
    monkeypatch.setattr(module.time, "sleep", lambda *_: None)
    return module


def test_a_launcher_hang_while_the_link_is_looked_for_is_cleared_not_fatal(monkeypatch):
    """Run 48570768756: the ANR was dismissed once while waiting for the login screen, the launcher
    hung again during the 12 seconds `reveal_email_form` looks for the link, and nothing there
    dismissed it -- the run died on "neither the login form nor the link to it appeared"."""
    taps = []
    module = _login_module(monkeypatch, taps)
    link = _dump(_node(module.EMAIL_TOGGLE, clickable=True, bounds="[10,10][500,100]"))
    form = _dump(_node("Sign In", clickable=True, bounds="[10,10][500,100]"))
    state = {"calls": 0, "tapped": False}

    def dump(*a, **k):
        state["calls"] += 1
        if state["tapped"]:
            return form
        return ANR if state["calls"] <= 5 else link

    monkeypatch.setattr(module, "get_ui_dump", dump)
    monkeypatch.setattr(module, "tap_node", lambda *a, **k: state.update(tapped=True))

    module.reveal_email_form()  # used to raise TimeoutError after 12 looks at the dialog

    assert (540, 1359) in taps, "the dialog must be dismissed while the link is awaited"
    assert state["tapped"], "and the link must still be tapped once the dialog is gone"


def test_the_login_screen_is_reached_again_when_the_first_try_runs_out(monkeypatch):
    """When the login screen never shows (or the link does not), the app is brought back to the
    front and looked at again, instead of failing the whole run on the first miss."""
    taps = []
    module = _login_module(monkeypatch, taps)
    calls, fronted = [], []
    outcomes = iter([TimeoutError("never showed"), None])

    def wait_for_login(*a, **k):
        calls.append("wait")
        outcome = next(outcomes)
        if outcome:
            raise outcome

    monkeypatch.setattr(module, "wait_for_the_login_screen", wait_for_login)
    monkeypatch.setattr(module, "reveal_email_form", lambda *a, **k: calls.append("reveal"))
    monkeypatch.setattr(module, "bring_the_app_to_the_front", lambda: fronted.append(1))

    module.reach_the_login_form()

    assert calls == ["wait", "wait", "reveal"]
    assert fronted == [1]


def test_the_login_screen_gives_up_after_its_attempts_and_says_why(monkeypatch):
    module = _login_module(monkeypatch, [])
    monkeypatch.setattr(module, "wait_for_the_login_screen",
                        lambda *a, **k: (_ for _ in ()).throw(TimeoutError("never showed")))
    monkeypatch.setattr(module, "bring_the_app_to_the_front", lambda: None)

    with pytest.raises(TimeoutError, match="never showed"):
        module.reach_the_login_form()


def test_a_launcher_that_keeps_hanging_is_closed_after_waiting_twice(monkeypatch):
    """Run 48997061408: "Wait" leaves the hung launcher alone, so it hung again every seven
    seconds until the storm limit (#608) ended the run. The first sightings wait; if it keeps
    coming back, "Close app" restarts the launcher, and our app is not the one being closed."""
    taps, keys = [], []
    module = _screenshot_module(monkeypatch, taps, keys)
    module._system_dialog_bursts.clear()

    for _ in range(4):
        module.dismiss_blocking_system_dialog(ANR)

    assert taps == [(540, 1359), (540, 1359), (540, 1233), (540, 1233)], taps


def test_the_ios_store_mock_keeps_population_strength_on_the_real_scale():
    """The picture once showed the key `strength.4` where a word belongs: the mock sent a 4,
    and the scale is 1-3 (api-contract.md). The app prints the key when it has no text."""
    import re
    mock = (ROOT / "ios/HivePulse/Testing/MockURLProtocol.swift").read_text(encoding="utf-8")
    values = [int(v) for v in re.findall(r'"population_strength":\s*(\d+)', mock)]
    assert values, "the mock no longer carries population_strength; update this guard"
    assert all(1 <= v <= 3 for v in values), values


def test_the_store_script_gets_past_the_launchers_not_responding_dialog():
    """Runs 49161457426 (de, es) and 49122119749 died on "neither the login form nor the link to
    it appeared within 12s" while the emulator's launcher showed "isn't responding" over a healthy
    app. The help page script learned to dismiss that dialog and to bring the app back to the
    front (#660); the store script has its own login and must do the same, not only the wait for
    the first screen."""
    script = (ROOT / "scripts/android-store-screenshots.py").read_text(encoding="utf-8")
    reveal = script.split("def reveal_email_form", 1)[1].split("\ndef ", 1)[0]
    assert "A.dismiss_blocking_system_dialog(" in reveal, \
        "reveal_email_form waits twelve seconds behind a dialog it never dismisses"
    login = script.split("\ndef login():", 1)[1].split("\ndef ", 1)[0]
    assert "reach_the_email_form()" in login and "reveal_email_form()" not in login, \
        "login() must go through the retrying wrapper, not call reveal_email_form directly"
    wrapper = script.split("def reach_the_email_form", 1)[1].split("\ndef ", 1)[0]
    assert "A.bring_the_app_to_the_front()" in wrapper and "except TimeoutError" in wrapper
