#!/usr/bin/env python3 -u
"""Capture the Play store screenshots for one language.

The help-page capture in android-screenshots.py navigates by English labels, which is fine
when it only ever runs in English. A store listing needs every language it is offered in, and a German
listing showing an English interface reads as "not translated" — the one screenshot detail
that actually changes whether somebody installs.

So every label this script waits for or taps is looked up in the app's own strings.xml for
the target language, with the same fall back to English the app does at runtime. If a label
is missing from a translation, the script says which key and keeps going in English rather
than failing the whole language.

Play accepts up to 8 phone screenshots per language, each side between 320 and 3840 pixels,
as a JPEG or a 24-bit PNG. `adb screencap -p` writes RGBA, so every capture is flattened
onto white before it is saved.

Usage (inside the android-emulator-runner step):
    SCREENSHOT_LANG=de python3 -u scripts/android-store-screenshots.py
"""
import importlib.util
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_distinct_pictures import identical_pictures  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
LANG = os.environ.get("SCREENSHOT_LANG", "en")
OUT_DIR = Path(os.environ.get("SCREENSHOT_DIR", REPO / "store-screenshots")) / LANG

# Play's limits for a phone screenshot.
MIN_SIDE, MAX_SIDE = 320, 3840


# ── The app's own translations ────────────────────────────────────────────────

def _load_strings(folder: str) -> dict[str, str]:
    path = REPO / "android/app/src/main/res" / folder / "strings.xml"
    tree = ET.parse(path)
    return {
        node.get("name"): "".join(node.itertext())
        for node in tree.getroot().findall("string")
        if node.get("name")
    }


ENGLISH = _load_strings("values")
TRANSLATED = ENGLISH if LANG == "en" else _load_strings(f"values-{LANG}")
_reported_gaps: set[str] = set()


def S(key: str) -> str:
    """The label this key has in the language under capture.

    Android falls back to English for a missing key instead of crashing, so a screenshot
    would silently show an English word. Say so once per key — the screenshot is still
    usable, and check_i18n.py is the place that turns gaps into a failure.
    """
    if key not in ENGLISH:
        raise KeyError(f"{key} is not a string in values/strings.xml")
    if key not in TRANSLATED and key not in _reported_gaps:
        _reported_gaps.add(key)
        print(f"  [i18n] {key} is missing in {LANG} — the app shows English here", flush=True)
    # Android unescapes these when it loads the resource; adb dumps carry the real characters.
    return TRANSLATED.get(key, ENGLISH[key]).replace("\\'", "'").replace("\\\"", '"')


# ── The driving helpers already written for the help-page capture ─────────────

def _load_helpers():
    """android-screenshots.py cannot be imported by name because of the dash."""
    spec = importlib.util.spec_from_file_location(
        "android_screenshots", REPO / "scripts/android-screenshots.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A = _load_helpers()


def screenshot(name: str) -> Path:
    """Capture, flatten away the alpha channel Play rejects, and save."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw = OUT_DIR / f"{name}.raw.png"
    # The helper module's adb() decodes stdout as text, which would corrupt a PNG.
    captured = subprocess.run(
        ["adb", "exec-out", "screencap", "-p"], capture_output=True, check=True
    ).stdout
    with open(raw, "wb") as f:
        f.write(captured)

    with Image.open(raw) as image:
        flattened = Image.new("RGB", image.size, "white")
        flattened.paste(image, mask=image.split()[-1] if image.mode == "RGBA" else None)
        width, height = flattened.size
        if not (MIN_SIDE <= width <= MAX_SIDE and MIN_SIDE <= height <= MAX_SIDE):
            raise RuntimeError(
                f"{name}: {width}x{height} is outside Play's {MIN_SIDE}–{MAX_SIDE} px range"
            )
        out = OUT_DIR / f"{name}.png"
        flattened.save(out, "PNG")
    raw.unlink()
    # Not relative_to(REPO): SCREENSHOT_DIR is usually a relative path, and the resulting
    # ValueError was thrown *after* the image was saved — losing every later capture in the
    # same step to an error about a log line.
    print(f"  saved {out} ({width}x{height})", flush=True)
    return out


# ── Flows, in the language under capture ──────────────────────────────────────

def label_in(dump: str, key: str) -> str | None:
    """Whichever wording of this label is on screen — the translation or the English fallback.

    Signing in has to tolerate both, or a locale that failed to apply shows up as a vague
    timeout here instead of the precise complaint confirm_the_app_speaks() makes.
    """
    for candidate in (S(key), ENGLISH[key]):
        if candidate in dump:
            return candidate
    return None


def wait_for_label(key: str, timeout: int = 30) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        dump = A.get_ui_dump()
        found = label_in(dump, key)
        if found:
            return found
        # The launcher can hang at any point of a run, not only at start-up, and its dialog
        # covers whatever is waited for (run 49833064436, fr and pl). Bounded by the helper,
        # which raises once one dialog has had its budget (#608).
        dismissed = A.dismiss_blocking_system_dialog(dump)
        if dismissed:
            print(f"  dismissed a system dialog: {dismissed!r}", flush=True)
            deadline = max(deadline, time.time() + timeout)
        time.sleep(1)
    raise TimeoutError(f"{key} ({S(key)!r}) never appeared within {timeout}s")


def reveal_email_form(timeout=12, attempts=4):
    """Open the email form when the login screen tucks it behind a link.

    Same reason as in android-screenshots.py: with Google sign-in on offer, the form sits
    behind "Sign in with an email address instead", in the language under capture.

    **Tap, look, tap again** (#564). This tapped once, slept a second and believed itself
    finished, and a tap that did not land was then indistinguishable from one that did: the next
    wait sat for a minute on a button that was never coming, and the run died with
    "action_login never appeared within 60s" sixty seconds away from the truth. On a loaded
    emulator the link is in the dump before it has settled where it will finally sit, so the tap
    goes beside it — five of these jobs run at once, and it takes whichever two runners are
    slowest that morning.

    Returns once the form is open, which is the only thing the caller cares about.
    """
    deadline = time.time() + timeout
    toggle = None
    while time.time() < deadline:
        dump = A.get_ui_dump()
        # **The link first, always.** Asking "is the login button there?" before dealing with the
        # link reads as "the form is already open" in four of the five languages, because the
        # login label is a substring of something else on that screen: of the link itself in
        # French ("Se connecter avec une adresse e-mail"), Spanish and Polish, and of the
        # subtitle in German ("Anmelden, um deine Völker zu verwalten"). English escapes only by
        # a capital letter — "Sign In" is not inside "Sign in with an email address instead" —
        # which is exactly why the English run passed while the other four died further down on
        # "Editable field 0 not found": a form nobody had opened.
        toggle = label_in(dump, "action_sign_in_with_email")
        if toggle:
            break
        if label_in(dump, "action_login"):
            return  # No link anywhere: the form is already open and nothing is tucked away.
        # The launcher hangs under load and its "isn't responding" dialog covers the link for
        # these twelve seconds (runs 49161457426 de and es, 49122119749). The app underneath is
        # healthy. Dismiss the dialog and give the time back; the helper is bounded (#608), so
        # this cannot loop for ever.
        dismissed = A.dismiss_blocking_system_dialog(dump)
        if dismissed:
            print(f"  dismissed a system dialog: {dismissed!r}", flush=True)
            deadline = max(deadline, time.time() + timeout)
            continue
        time.sleep(1)

    if not toggle:
        # Failing here says what is wrong. Returning silently only moved the complaint one wait
        # downstream, where it named the wrong control.
        raise TimeoutError(
            f"neither the login form nor the link to it "
            f"({S('action_sign_in_with_email')!r}) appeared within {timeout}s"
        )

    for attempt in range(1, attempts + 1):
        dump = A.get_ui_dump()
        # A dialog over the screen hides the link too, and that is not an open form.
        dismissed = A.dismiss_blocking_system_dialog(dump)
        if dismissed:
            print(f"  dismissed a system dialog: {dismissed!r}", flush=True)
            dump = A.get_ui_dump()
        found = label_in(dump, "action_sign_in_with_email")
        if not found:
            # Gone from the screen: the form is open, or opening.
            return
        A.tap_node(dump, text=found)
        # Short, because this is a check and not the wait: the caller has a long one.
        for _ in range(6):
            time.sleep(1)
            opened = A.get_ui_dump()
            # The link has to be gone: in French, Spanish and Polish its own text contains
            # the login label, so a tap that missed would look like an open form (#717).
            if (label_in(opened, "action_login")
                    and not label_in(opened, "action_sign_in_with_email")):
                if attempt > 1:
                    print(f"  the email form opened on attempt {attempt}", flush=True)
                return

    raise TimeoutError(
        f"the email form did not open after {attempts} taps on {toggle!r}"
    )


LOGIN_ATTEMPTS = 3


def reach_the_email_form(attempts=LOGIN_ATTEMPTS):
    """Open the email form, and recover when the emulator was too slow or hung.

    One miss used to fail the whole language: "neither the login form nor the link to it
    appeared" (run 49161457426, de and es, behind the launcher's ANR dialog). The app is healthy
    underneath, so on a timeout it is brought back to the front and looked at again, as the help
    page capture does (#660). Only the timeouts are retried; the last one is raised unchanged.
    """
    for attempt in range(1, attempts + 1):
        try:
            reveal_email_form()
            return
        except TimeoutError as error:
            if attempt == attempts:
                raise
            print(f"  [login] attempt {attempt}/{attempts} failed ({error}) -- "
                  f"bringing the app back to the front and looking again", flush=True)
            A.bring_the_app_to_the_front()


def login():
    # The login screen shows either the form or, when a provider is on offer, the link that
    # opens it; either one means the app is up.
    deadline = time.time() + 60
    while time.time() < deadline:
        dump = A.get_ui_dump()
        if label_in(dump, "action_login") or label_in(dump, "action_sign_in_with_email"):
            break
        if A.dismiss_blocking_system_dialog(dump):
            deadline = max(deadline, time.time() + 60)
        time.sleep(1)
    reach_the_email_form()
    wait_for_label("action_login", timeout=60)
    time.sleep(1.5)

    for attempt in range(1, 4):
        A.tap_editable_field(0)
        time.sleep(0.5)
        A.type_text(A.DEMO_EMAIL)
        A.tap_editable_field(1)
        time.sleep(0.5)
        A.type_text(A.DEMO_PASSWORD)
        A.keyevent("KEYCODE_BACK")
        time.sleep(0.5)

        dump = A.get_ui_dump()
        sign_in = label_in(dump, "action_login")
        # Compose keeps the button disabled until both fields are non-blank; tapping it then
        # is a silent no-op and every later wait would time out for the wrong reason.
        if sign_in and A.node_enabled(dump, sign_in):
            break
        print(f"  [login] button still disabled after attempt {attempt} — retrying", flush=True)
    else:
        raise RuntimeError("Sign-in button never became enabled")

    for attempt in range(1, 6):
        A.tap_node(dump, text=sign_in)
        skip_guided_tour()
        try:
            wait_for_label("screen_apiaries", timeout=30)
            print("  logged in", flush=True)
            return
        except TimeoutError:
            print(f"  [login] no apiary list on attempt {attempt} — retrying", flush=True)
            time.sleep(min(3 * attempt, 12))
            dump = A.get_ui_dump()
    raise RuntimeError("Login failed after repeated attempts")


def skip_guided_tour(timeout=15):
    """Close the tour the first sign-in starts (#449).

    **Look for the tour, not for the absence of it.** This used to find the apiary list and
    return, because the carousel was a screen of its own and the list behind it meant the tour
    was over. The tour now runs *on* the apiary list, so the list is in the dump the whole time
    and that test said "gone" while the tour was up. Its caption card is a real view and takes
    the taps meant for whatever is behind it.

    `tour_skip` belonged to the carousel and no longer exists in `strings.xml`; the button is
    `tour_close`.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        dump = A.get_ui_dump()
        close = label_in(dump, "tour_close")
        if close:
            A.tap_node(dump, text=close)
            time.sleep(1)
            continue  # and look again: closing one step must not be mistaken for being done
        if label_in(dump, "screen_apiaries"):
            return
        time.sleep(1)


def capture_apiary_list():
    A.wait_for(S("screen_apiaries"), timeout=30)
    time.sleep(1)
    screenshot("1-apiaries")


def capture_hive_detail():
    if S("screen_apiaries") not in A.get_ui_dump():
        back_to_apiaries()
    time.sleep(1.5)

    A.tap_first_apiary()
    deadline = time.time() + 25
    while time.time() < deadline:
        if S("screen_apiaries") not in A.get_ui_dump():
            break
        time.sleep(1)
    else:
        raise TimeoutError("never left the apiary list")
    time.sleep(1)

    A.tap_first_content_item()
    # The picture is of the card at the top of the page (#656): the last visit with its notes
    # and the queen seen. Wait for that, not for the list below it, which a short screen pushes
    # out of the dump.
    A.wait_for(S("last_visit_title"), timeout=25)
    time.sleep(0.5)
    screenshot("2-hive-detail")
    # The next step taps "new inspection" from the list of visits, so make sure the list is
    # there; a short screen needs a nudge, the picture has been taken by now.
    if S("section_inspections") not in A.get_ui_dump():
        A.swipe(540, 1600, 540, 900)
        time.sleep(1)
    A.wait_for(S("section_inspections"), timeout=25)


def capture_inspection_form():
    A.wait_for(S("section_inspections"), timeout=20)
    # A content description, not a text node — the extended button carries its label there.
    A.tap_node(A.get_ui_dump(), content_desc=S("action_new_inspection"))
    A.wait_for(S("section_date"), timeout=20)
    time.sleep(1.5)
    screenshot("3-inspection-form")
    # The glove-friendly tap grid is the thing that sets this app apart at the hive, and it
    # sits below the fold.
    A.swipe(540, 1600, 540, 700)
    time.sleep(1.5)
    screenshot("4-inspection-frames")
    A.keyevent("KEYCODE_BACK")
    time.sleep(1)
    dump = A.get_ui_dump()
    if S("section_inspections") not in dump:
        A.keyevent("KEYCODE_BACK")


def leave_the_apiary_list(timeout=25):
    """Wait until the list is gone. Not until the new title shows: the toolbar icon that opened a
    screen carries the same words as its title, so waiting for the words proves nothing."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if S("screen_apiaries") not in A.get_ui_dump():
            return
        time.sleep(1)
    raise TimeoutError("never left the apiary list")


def capture_beekeeping_year():
    back_to_apiaries()
    A.wait_for(S("screen_apiaries"), timeout=20)
    A.tap_node(A.get_ui_dump(), content_desc=S("calendar_title"))
    leave_the_apiary_list()
    # The list lays itself out and scrolls itself to today a moment after it opens.
    time.sleep(4)
    screenshot("5-beekeeping-year")
    A.keyevent("KEYCODE_BACK")


def capture_moves_map():
    back_to_apiaries()
    A.wait_for(S("screen_apiaries"), timeout=20)
    A.tap_node(A.get_ui_dump(), content_desc=S("moves_overview_title"))
    leave_the_apiary_list()
    # The map tiles come from the network and draw after the screen does.
    time.sleep(5)
    screenshot("6-moves-map")
    A.keyevent("KEYCODE_BACK")


def capture_treatments():
    back_to_apiaries()
    A.wait_for(S("screen_apiaries"), timeout=20)
    A.tap_first_apiary()
    leave_the_apiary_list()
    time.sleep(1)
    # A content description: it is an icon in the apiary's toolbar.
    A.tap_node(A.get_ui_dump(), content_desc=S("treatments_title"))
    time.sleep(2.5)
    screenshot("7-treatments")
    A.keyevent("KEYCODE_BACK")
    time.sleep(1)
    A.keyevent("KEYCODE_BACK")


def capture_health_map():
    back_to_apiaries()
    A.wait_for(S("screen_apiaries"), timeout=20)
    # The bottom bar item carries a text label, not a content description.
    A.tap_node(A.get_ui_dump(), text=S("tab_members"))
    A.wait_for(S("heatmap_section_title"), timeout=30)
    # The map sits under the community figures: bring it up, then a little further so that the
    # whole map and not only its heading is in the picture.
    for _ in range(5):
        if S("heatmap_section_title") in A.get_ui_dump():
            break
        A.swipe(540, 1700, 540, 900)
        time.sleep(0.8)
    A.swipe(540, 1500, 540, 1000)
    # Tiles, and the soft patches drawn over them.
    time.sleep(6)
    screenshot("8-health-map")


def back_to_apiaries():
    for _ in range(4):
        if S("screen_apiaries") in A.get_ui_dump():
            return
        A.keyevent("KEYCODE_BACK")
        time.sleep(1.2)


def set_app_language():
    """Set the app's language and read it back.

    The first two attempts at this set the locale blind: the helper's shell() swallows both
    output and exit code, so a rejected command looked exactly like a successful one and the
    failure only surfaced much later, as "the app is showing English". Anything worth setting
    on a device is worth reading back.
    """
    attempt = subprocess.run(
        ["adb", "shell", "cmd", "locale", "set-app-locales", A.PACKAGE,
         "--user", "current", "--locales", LANG],
        capture_output=True, text=True,
    )
    said = (attempt.stdout + attempt.stderr).strip()
    if said:
        print(f"  set-app-locales: {said}", flush=True)

    readback = subprocess.run(
        ["adb", "shell", "cmd", "locale", "get-app-locales", A.PACKAGE],
        capture_output=True, text=True,
    ).stdout.strip()
    print(f"  get-app-locales: {readback or '(nothing set)'}", flush=True)

    # English needs no override — it is what the resources fall back to anyway.
    if LANG != "en" and LANG not in readback:
        raise RuntimeError(
            f"Asked Android for {LANG} and it reports {readback or 'no app locale'}. "
            f"set-app-locales said: {said or '(nothing)'}"
        )


def install_in_language():
    """Install, set the app's language, then launch.

    Per-app languages (Android 13+) beat changing the device locale: no reboot, and the
    system keeps it per package. The order matters — the app reads its resources at launch,
    so a locale set afterwards would only take effect on the next start.
    """
    print(f"Installing and setting the app language to {LANG}", flush=True)
    A.quiet_system_dialogs()
    A.adb("install", "-r", A.APK_PATH)
    A.shell("pm", "grant", A.PACKAGE, "android.permission.POST_NOTIFICATIONS")
    set_app_language()
    time.sleep(1)

    # A flat sleep after `am start` was enough for the English run and not for the Spanish one,
    # which reported no login screen at all after 60s — a cold emulator can simply be slower than
    # any fixed wait. So: poll, and start the app again rather than give up on the first attempt.
    #
    # Twice sixty seconds was then not enough either. Five of these jobs run at once, and on
    # 2026-11-06 the Spanish and French emulators both ran out while English, German and Polish
    # finished; a re-run of the same commit passed both. Nothing was wrong with them but the
    # minute. Three attempts of ninety: polling costs nothing when the screen is there, so a
    # longer ceiling is only ever paid on a run that would otherwise have failed.
    started = time.time()
    for attempt in (1, 2, 3):
        A.shell("am", "start", "-n", A.MAIN_ACTIVITY)
        deadline = time.time() + 90
        while time.time() < deadline:
            dump = A.get_ui_dump()
            if label_in(dump, "action_login") or label_in(dump, "action_sign_in_with_email"):
                if attempt > 1:
                    print(f"  login screen after {time.time() - started:.0f}s "
                          f"(attempt {attempt})", flush=True)
                return
            # What this loop actually kept waiting behind (#551): the emulator's launcher hangs
            # under load and its "isn't responding" dialog covers the screen. Our app is resumed
            # and healthy underneath it. Dismiss it and give the time back -- the dialog ate it,
            # not the app, so it must not count against the attempt.
            dismissed = A.dismiss_blocking_system_dialog(dump)
            if dismissed:
                print(f"  dismissed a system dialog: {dismissed!r}", flush=True)
                # Bounded by A.dismiss_blocking_system_dialog, which raises once one dialog
                # has eaten its budget -- this loop held a runner for 47 minutes (#608).
                deadline = max(deadline, time.time() + 60)
                continue
            time.sleep(2)
        print(f"  no login screen {time.time() - started:.0f}s after the first launch "
              f"— starting the app again", flush=True)
    # The elapsed time is in the message because "never" tells the next reader nothing about
    # whether it was close.
    raise RuntimeError(
        f"The app never reached its login screen in {time.time() - started:.0f}s, 3 attempts"
    )


def confirm_the_app_speaks(language: str):
    """Refuse to capture a language the app is not actually showing.

    Three of the four iOS languages once captured English and the job still passed, because
    nothing checked. An English screenshot in the German listing is worse than none.
    """
    if language == "en":
        return
    dump = A.get_ui_dump()
    translated, english = S("screen_apiaries"), ENGLISH["screen_apiaries"]
    if translated in dump:
        return
    if english in dump:
        raise RuntimeError(
            f"The app is showing English ({english!r}) although {language} was requested — "
            f"expected {translated!r}. Per-app locale did not take effect."
        )
    raise RuntimeError(f"Neither {translated!r} nor {english!r} is on screen after signing in")


def main():
    print(f"Capturing Play screenshots in {LANG} → {OUT_DIR}", flush=True)
    install_in_language()
    login()
    confirm_the_app_speaks(LANG)

    # Eight, in the order the listing tells the story: what you keep and what is due, one hive,
    # recording a visit, the tap grid at the hive, the season ahead, where the hives went, what
    # is planned for them, and how the region is doing.
    steps = [
        capture_apiary_list,
        capture_hive_detail,
        capture_inspection_form,
        capture_beekeeping_year,
        capture_moves_map,
        capture_treatments,
        capture_health_map,
    ]
    for step in steps:
        print(f"→ {step.__name__}", flush=True)
        try:
            step()
        except Exception as error:
            # One screen that will not load must not cost the other seven.
            print(f"  [failed] {step.__name__}: {error}", flush=True)
            A.dump_failure_diagnostics(f"store-{LANG}-{step.__name__}")

    captured = sorted(OUT_DIR.glob("*.png"))
    print(f"\n{len(captured)} screenshots in {LANG}:", flush=True)
    for shot in captured:
        print(f"  {shot.name}", flush=True)
    if len(captured) != 8:
        # Half a set passed silently once already, because nothing counted them.
        print(f"Expected 8 screenshots, got {len(captured)} — the listing needs all eight.",
              flush=True)
        return 1
    # A swipe that did not move leaves two pictures of one screen (check_distinct_pictures.py).
    twins = identical_pictures(OUT_DIR)
    if twins:
        print(f"Identical pictures: {twins}", flush=True)
        return 1
    if _reported_gaps:
        print(f"\nShown in English because {LANG} has no translation: "
              f"{', '.join(sorted(_reported_gaps))}", flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as error:
        # Everything before the first screen — installing, setting the per-app locale, signing in,
        # checking the app really speaks this language — used to escape with no evidence at all
        # (#543). The per-step failures inside main() have had diagnostics all along; the steps
        # that run before them had none, and those are the ones that fail on a cold emulator.
        print(f"\nERROR: {error}", file=sys.stderr, flush=True)
        A.dump_failure_diagnostics(f"store-{LANG}-startup")
        sys.exit(1)
