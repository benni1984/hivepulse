#!/usr/bin/env python3 -u
"""
Capture HivePulse Android help-page screenshots via ADB.

Usage:
  Runs inside the android-emulator-runner GitHub Actions step.
  Also works locally after: adb install android/app/build/outputs/apk/debug/app-debug.apk

Output: public/docs/screenshots/android-*.png
"""

import subprocess
import sys
import re
import time
import os
import xml.etree.ElementTree as ET

# ── Config ────────────────────────────────────────────────────────────────────

PACKAGE       = "com.hivepulse.app"
MAIN_ACTIVITY = "com.hivepulse.app/.MainActivity"
# The release smoke test (android-release-smoke.yml) points this at the minified release APK.
APK_PATH      = os.environ.get("APK_PATH", "android/app/build/outputs/apk/debug/app-debug.apk")
OUT_DIR       = "public/docs/screenshots"
# Failure diagnostics must never land in the published help screenshots (a DEBUG capture of the
# login screen — with the password field filled and an HTTP 500 banner — ended up in PR #261).
DEBUG_DIR     = "_screenshot-debug"
DEMO_EMAIL    = os.environ.get("DEMO_EMAIL",    "demo@apiscan.app")
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "demo1234")

# ── Low-level ADB helpers ─────────────────────────────────────────────────────

def adb(*args, check=True, capture=False):
    cmd = ["adb"] + list(args)
    if capture:
        r = subprocess.run(cmd, capture_output=True, text=True, check=check)
        return r.stdout
    subprocess.run(cmd, check=check)


def shell(*args):
    """Run adb shell command, ignoring non-zero exit (UI interactions are fire-and-forget)."""
    subprocess.run(["adb", "shell"] + list(args), capture_output=True)


def tap(x, y):
    shell("input", "tap", str(x), str(y))
    time.sleep(0.5)


def swipe(x1, y1, x2, y2, ms=400):
    shell("input", "swipe", str(x1), str(y1), str(x2), str(y2), str(ms))
    time.sleep(0.5)


def keyevent(code):
    shell("input", "keyevent", code)
    time.sleep(0.4)


def type_text(text):
    # ADB input text: spaces → %s, special chars escaped
    escaped = text.replace("\\", "\\\\").replace(" ", "%s").replace("'", "\\'").replace("&", "\\&")
    shell("input", "text", escaped)
    time.sleep(0.4)

# ── UI-dump helpers ───────────────────────────────────────────────────────────

def get_ui_dump(retries=6):
    """Dump the UI hierarchy, retrying on 'null root node' errors."""
    for _ in range(retries):
        shell("uiautomator", "dump", "/sdcard/window_dump.xml")
        r = subprocess.run(["adb", "shell", "cat", "/sdcard/window_dump.xml"],
                           capture_output=True, text=True)
        if r.returncode == 0 and "<hierarchy" in r.stdout:
            return r.stdout
        time.sleep(2)
    raise RuntimeError("uiautomator dump failed after retries")


def wait_for(text, timeout=25):
    deadline = time.time() + timeout
    while time.time() < deadline:
        dump = get_ui_dump()
        if text in dump:
            return
        # The same launcher ANR that stalls the store captures can land here (#551); this
        # screen is reached through the same cold first launch.
        dismissed = dismiss_blocking_system_dialog(dump)
        if dismissed:
            print(f"  dismissed a system dialog: {dismissed!r}", flush=True)
            # Giving the time back cannot extend for ever any more: the helper raises
            # once one dialog has eaten its budget (#608).
            deadline = max(deadline, time.time() + timeout)
        time.sleep(1)
    raise TimeoutError(f"Timed out waiting for: {text!r}")


def _bounds(node):
    b = node.get("bounds", "")
    if not b:
        return None
    parts = b.replace("][", ",").strip("[]").split(",")
    x1, y1, x2, y2 = int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])
    return x1, y1, x2, y2


def tap_node(dump, *, text=None, content_desc=None):
    root = ET.fromstring(dump)
    for node in root.iter("node"):
        if text is not None and node.get("text") != text:
            continue
        if content_desc is not None and node.get("content-desc") != content_desc:
            continue
        b = _bounds(node)
        if b:
            tap((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)
            return
    label = text or content_desc
    raise RuntimeError(f"Node not found: {label!r}")


# Dialogs the system puts in front of everything (#551). They are in the *device's* language,
# which these scripts never change -- the per-app locale is set with `set-app-locales`, so the
# emulator's own UI stays English however many languages we photograph.
SYSTEM_DIALOG_MARKERS = ("isn't responding", "keeps stopping", "has stopped", "Not Responding")
# In the order we would choose them. "Wait" leaves the hung process alone, which is what we want
# when the hung process is the launcher and not us; "Close app" is the fallback the ANR dialog
# offers when there is no Wait.
SYSTEM_DIALOG_BUTTONS = ("Wait", "Close app", "Close", "OK", "Got it")

# How much of one run a single system dialog may eat (#608). Dismissing the launcher's ANR is
# right -- it does hang on a cold hosted emulator and it does not go away by itself -- but the
# loop that did it had no upper bound at all. In run 48287871119 the launcher hung again every
# seven seconds, the same line was printed for 47 minutes, the job walked into its
# `timeout-minutes: 60`, and GitHub then reported that as `cancelled` -- which reads like
# somebody pressed a button. A fast red carrying the dialog's own words is worth more than an
# hour of silence.
# How often the same dialog is answered with "Wait" before "Close app" is tried instead.
SYSTEM_DIALOG_WAITS = 2
SYSTEM_DIALOG_MAX_DISMISSALS = 12
SYSTEM_DIALOG_BUDGET_SECONDS = 120
# A dialog that comes back once per language, twenty minutes apart, is not a storm: the store
# captures relaunch the app once per listing language, and each of those cold starts may
# legitimately hang the launcher once. A dialog unseen for this long starts a new burst, so the
# budget above measures a burst and never a whole run.
SYSTEM_DIALOG_FORGET_SECONDS = 300


class SystemDialogStorm(RuntimeError):
    """A system dialog that will not stay dismissed (#608).

    Raised instead of tapping at it for ever, and deliberately caught nowhere: the point is that
    the run dies in about ninety seconds naming the dialog, instead of holding a runner until a
    timeout turns the job into an ambiguous `cancelled`.
    """


# message -> {"count": int, "first": float, "last": float}
_system_dialog_bursts = {}


def note_system_dialog(message, *, now=None):
    """Count one sighting of `message` against its budget, and raise when that is spent.

    Returns how often this dialog has now been seen in the current burst. Separate from the
    dismissing so a test can spend a budget without an emulator and without twelve real taps.
    """
    now = time.time() if now is None else now
    burst = _system_dialog_bursts.get(message)
    if burst is None or now - burst["last"] > SYSTEM_DIALOG_FORGET_SECONDS:
        burst = {"count": 0, "first": now, "last": now}

    waited = now - burst["first"]
    if burst["count"] >= SYSTEM_DIALOG_MAX_DISMISSALS or waited > SYSTEM_DIALOG_BUDGET_SECONDS:
        raise SystemDialogStorm(
            f"{message!r} was dismissed {burst['count']} times in {waited:.0f}s and keeps "
            f"coming back -- giving up rather than holding the runner until this job's timeout "
            f"(#608). The emulator's launcher is hanging, not the app: re-run the job.")

    burst["count"] += 1
    burst["last"] = now
    _system_dialog_bursts[message] = burst
    return burst["count"]


def dismiss_blocking_system_dialog(dump):
    """Tap away an ANR or crash dialog sitting over the app. Returns its text, or None.

    This is what the Play screenshot runs kept waiting behind (#551). The diagnostics from #543
    caught it in the act: our own activity was resumed the whole time and the logcat had no
    fatal line, while `mFocusedWindow` was
    `Application Not Responding: com.google.android.apps.nexuslauncher` and the dump held
    "Pixel Launcher isn't responding" with a Wait button. Three `am start`s cannot help with
    that, because the app was never the problem -- the hosted runner was slow enough to hang its
    own launcher, and the dialog does not go away by itself.

    Deliberately narrow: it only fires on a dialog that says something is not responding, and it
    only taps a button whose label is one of a handful. A helper that dismissed anything it
    found would quietly tap through a real failure and leave a screenshot of the wrong screen.
    
    Raises `SystemDialogStorm` when one dialog has used up its budget -- see the constants
    above and #608.
    """
    root = ET.fromstring(dump)
    texts = [node.get("text", "") for node in root.iter("node")]
    message = next((t for t in texts if any(m in t for m in SYSTEM_DIALOG_MARKERS)), None)
    if message is None:
        return None

    # Counted here and not at the three waiting loops, so a fourth loop cannot be written
    # without the bound. Raises SystemDialogStorm once this dialog has had its budget (#608).
    seen = note_system_dialog(message)

    # "Wait" leaves a hung process alone, which is right the first times. When the same dialog
    # keeps coming back it only comes back again (run 48997061408: every seven seconds until the
    # storm limit), so from then on "Close app" restarts the hung launcher -- not our app.
    buttons = SYSTEM_DIALOG_BUTTONS
    if seen > SYSTEM_DIALOG_WAITS:
        buttons = ("Close app",) + tuple(b for b in buttons if b != "Close app")

    for label in buttons:
        for node in root.iter("node"):
            if node.get("text") != label or node.get("clickable") != "true":
                continue
            b = _bounds(node)
            if b:
                tap((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)
                return message
    # A dialog with no button we recognise: back usually closes it, and saying the message is
    # still better than silence.
    keyevent("KEYCODE_BACK")
    return message


def node_enabled(dump, text):
    """Whether the node with this text is currently enabled (Compose sets
    enabled=false on the Sign In button until both fields are non-blank —
    tapping it while disabled is a silent no-op, so callers must confirm
    this before tapping rather than assuming the tap will do something)."""
    root = ET.fromstring(dump)
    for node in root.iter("node"):
        if node.get("text") == text:
            return node.get("enabled") == "true"
    return False


# Content descriptions of FABs and nav items that should never be treated as list items
_SKIP_CONTENT_DESCS = frozenset({
    "New Apiary", "New Hive", "New Inspection",
    "Statistics", "Print QR codes", "Scan QR code", "Settings", "Beekeeping year",
    "My Apiaries", "Hornets", "Members",
})


def swipe_tap(x, y, duration_ms=200):
    """Deliberate touch-down / touch-up at (x, y) — more reliable than 'input tap' for Compose."""
    shell("input", "swipe", str(x), str(y), str(x), str(y), str(duration_ms))
    time.sleep(0.6)


# An apiary card reads "<count> <label_hives>" ("3 hives", "3 Völker", "3 ruches"), in any language. The
# home summary above the list has clickable rows too (hives that are due, hives to watch), and the first
# wide clickable on the screen is one of those: it opened a hive instead of the apiary and the walk through
# the app went wrong from there.
APIARY_CARD_TEXT = re.compile(r"^\d+ \S+$")


def _tap_apiary_card(dump):
    """Tap the first apiary card in this dump; False when none is on screen."""
    root = ET.fromstring(dump)
    for node in root.iter("node"):
        if node.get("clickable") != "true":
            continue
        texts = [child.get("text", "") for child in node.iter("node")]
        if not any(APIARY_CARD_TEXT.match(t) for t in texts):
            continue
        b = _bounds(node)
        if b:
            swipe_tap(b[0] + (b[2] - b[0]) // 3, (b[1] + b[3]) // 2)
            return True
    return False


def tap_first_apiary(scrolls=4):
    """Tap the first apiary card of the list, whatever sits above it.

    The home summary at the top of the list is tall, and a lazy list only composes what is on
    screen, so on a phone the cards can start below the fold and are simply not in the dump.
    Scroll down for them before giving up: the fallback below taps the first wide row, which is
    one of the summary's own rows and opens a hive instead.
    """
    for attempt in range(scrolls + 1):
        dump = get_ui_dump()
        if _tap_apiary_card(dump):
            return
        if attempt < scrolls:
            swipe(540, 1700, 540, 800)
            time.sleep(0.8)
    print("  no apiary card found after scrolling, the screen shows:", flush=True)
    print(summarize_ui_dump(get_ui_dump()), flush=True)
    print("  falling back to the first list item", flush=True)
    tap_first_content_item()


def tap_first_content_item(min_y=220, max_y_offset=220, attempts=20):
    """
    Tap the first clickable list-item node in the main content area.

    Excludes FABs and navigation elements by content-desc, and skips nodes
    whose height is very small (icon buttons) or whose width spans the full
    screen (likely a nav bar).

    Looks again once a second while there is none: the lists come from the server, and a
    screen that is still loading shows a spinner and the create button, nothing to tap.
    """
    for attempt in range(attempts):
        if _tap_content_item(get_ui_dump(), min_y, max_y_offset):
            return
        if attempt < attempts - 1:
            time.sleep(1)
    raise RuntimeError("No content-area list item found (all clickables matched exclusions)")


def _tap_content_item(dump, min_y, max_y_offset):
    """Tap the first list item in this dump; False when none is on screen."""
    root = ET.fromstring(dump)

    screen_h = 2400
    screen_w = 1080
    hier = root.find(".")
    if hier is not None:
        b = _bounds(hier)
        if b:
            screen_w, screen_h = b[2], b[3]

    max_y = screen_h - max_y_offset

    for node in root.iter("node"):
        if node.get("clickable") != "true":
            continue
        cd = node.get("content-desc", "")
        if cd in _SKIP_CONTENT_DESCS:
            continue
        b = _bounds(node)
        if not b:
            continue
        x1, y1, x2, y2 = b
        # Tap at 1/3 from left to avoid overlapping child buttons on the right
        cx = x1 + (x2 - x1) // 3
        cy = (y1 + y2) // 2
        width  = x2 - x1
        height = y2 - y1
        # Keep only card-sized items: wide enough to be a list card (not a square icon button),
        # and tall enough to be a row. Nav bars are excluded by the cy position check above.
        if width < screen_w * 0.45 or height < 80:
            continue
        if min_y < cy < max_y:
            swipe_tap(cx, cy)
            return True
    return False

# ── Screenshot helper ─────────────────────────────────────────────────────────

def screenshot(name, out_dir=OUT_DIR):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{name}.png")
    proc = subprocess.run(["adb", "exec-out", "screencap", "-p"],
                          capture_output=True, check=True)
    with open(path, "wb") as f:
        f.write(proc.stdout)
    print(f"  saved: {path}", flush=True)

# ── Editable-field helper (for login form) ────────────────────────────────────

def tap_editable_field(index=0):
    dump = get_ui_dump()
    root = ET.fromstring(dump)
    count = 0
    for node in root.iter("node"):
        if node.get("focusable") == "true" and node.get("long-clickable") == "true":
            b = _bounds(node)
            if b:
                if count == index:
                    tap((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)
                    return
                count += 1
    raise RuntimeError(f"Editable field {index} not found")

# ── Setup ─────────────────────────────────────────────────────────────────────

def quiet_system_dialogs():
    """Stop Android from showing "isn't responding" and crash dialogs at all (#752).

    A hung launcher is then restarted without a dialog over the app. Dismissing dialogs, below,
    stays for the one that was already open. A crash of our own app still fails the capture: the
    screen it waits for never comes, and the diagnostics hold the logcat.
    """
    shell("settings", "put", "global", "hide_error_dialogs", "1")


def install_and_launch():
    quiet_system_dialogs()
    print("Installing APK…", flush=True)
    adb("install", "-r", APK_PATH)
    # The system dialog would cover the first screen; before Android 13 this fails and nothing needs it.
    shell("pm", "grant", PACKAGE, "android.permission.POST_NOTIFICATIONS")
    print("Launching app…", flush=True)
    shell("am", "start", "-n", MAIN_ACTIVITY)
    time.sleep(8)

# ── Login ─────────────────────────────────────────────────────────────────────

TOUR_CLOSE = "Close tour"


def skip_guided_tour_if_shown(timeout=15):
    """The first sign-in on a fresh install starts the guided tour -- close it (#449).

    **Look for the tour, not for the absence of it.** This used to find "My Apiaries" and return,
    because the carousel was a screen of its own and the apiary list behind it meant the tour was
    over. The tour now runs *on* the apiary list: the list is in the dump the whole time, so that
    test said "gone" while the tour was plainly up. The caption card is a real view that takes
    the taps meant for whatever is behind it, and the run then died further down at
    "Timed out waiting for: 'Inspections'" -- a screen it never reached because a card was in the
    way.

    The button is "Close tour" now; "Skip" belonged to the carousel and no longer exists.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        dump = get_ui_dump()
        if f'text="{TOUR_CLOSE}"' in dump:
            tap_node(dump, text=TOUR_CLOSE)
            time.sleep(1)
            continue  # and look again: closing one step must not be mistaken for being done
        if "My Apiaries" in dump:
            return
        time.sleep(1)


EMAIL_TOGGLE = "Sign in with an email address instead"


def wait_for_the_login_screen(timeout=90):
    """Wait until the app is really showing the sign-in screen.

    A cold emulator with a freshly installed release APK takes far longer to get there than
    `reveal_email_form` is willing to wait — and that function raises now rather than returning
    quietly (#564). Strictness without patience in front of it only moves the failure earlier:
    the first run after that change died on "neither the login form nor the link to it appeared
    within 12s" while the app was still starting.

    The patience belongs here, where it can also clear the launcher's "isn't responding" dialog,
    which covers our screen while the app is perfectly healthy underneath it (#551).
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        dump = get_ui_dump()
        if "Sign In" in dump or EMAIL_TOGGLE in dump:
            return
        dismissed = dismiss_blocking_system_dialog(dump)
        if dismissed:
            print(f"  dismissed a system dialog: {dismissed!r}", flush=True)
            # Giving the time back cannot extend for ever any more: the helper raises
            # once one dialog has eaten its budget (#608).
            deadline = max(deadline, time.time() + 60)
            continue
        time.sleep(1)
    raise TimeoutError(f"the app never showed its sign-in screen within {timeout}s")


def reveal_email_form(timeout=12):
    """Open the email form when the login screen tucks it behind a link.

    With Google sign-in on offer the form sits behind "Sign in with an email address
    instead", so waiting for "Sign In" timed out and failed every run of this job. The link
    only appears once the app has asked the server which providers it accepts, so poll for it
    for a while; when there is no provider the form is already open and nothing is tapped.

    **Tap, look, tap again** (#564). This tapped once, slept a second and believed itself
    finished, and a tap that did not land was then indistinguishable from one that did: the next
    wait sat on a "Sign In" that was never coming and the run died one control away from the
    truth. The store captures lost two of their five locales to it at a time, and which two
    changed from run to run.
    """
    deadline = time.time() + timeout
    seen_toggle = False
    while time.time() < deadline:
        dump = get_ui_dump()
        # The link first, always — see the note in android-store-screenshots.py. This script runs
        # in English, where "Sign In" happens not to be inside "Sign in with an email address
        # instead", so the wrong order survives here by a capital letter. The store script's four
        # other languages were not so lucky, and the two have to read alike anyway.
        if EMAIL_TOGGLE in dump:
            seen_toggle = True
            break
        if "Sign In" in dump:
            return  # No link anywhere: the form is already open.
        # The launcher can hang again in these twelve seconds (run 48570768756): the dialog
        # covers the link, nothing here dismissed it and the run died on a healthy app. The
        # helper is bounded (#608), so this cannot loop for ever; the time it eats is given back.
        dismissed = dismiss_blocking_system_dialog(dump)
        if dismissed:
            print(f"  dismissed a system dialog: {dismissed!r}", flush=True)
            deadline = max(deadline, time.time() + 12)
            continue
        time.sleep(1)

    if not seen_toggle:
        raise TimeoutError(
            f"neither the login form nor the link to it ({EMAIL_TOGGLE!r}) "
            f"appeared within {timeout}s"
        )

    for attempt in range(1, 5):
        dump = get_ui_dump()
        if EMAIL_TOGGLE not in dump:
            return  # Gone from the screen: the form is open, or opening.
        tap_node(dump, text=EMAIL_TOGGLE)
        # Short, because this is a check and not the wait: the caller has a long one.
        for _ in range(6):
            time.sleep(1)
            if "Sign In" in get_ui_dump():
                if attempt > 1:
                    print(f"  the email form opened on attempt {attempt}", flush=True)
                return

    raise TimeoutError(f"the email form did not open after 4 taps on {EMAIL_TOGGLE!r}")


LOGIN_ATTEMPTS = 3


def bring_the_app_to_the_front():
    """Home, then the app's own activity again.

    A hung launcher or a stuck window leaves our activity resumed but not drawn. Going home and
    asking for MainActivity once more redraws it without reinstalling or clearing anything, so
    this is safe to do on a screen that was merely late.
    """
    keyevent("KEYCODE_HOME")
    time.sleep(2)
    shell("am", "start", "-n", MAIN_ACTIVITY)
    time.sleep(5)


def reach_the_login_form(attempts=LOGIN_ATTEMPTS):
    """Get to the open email form, and recover when the emulator was too slow or hung.

    One miss used to fail the whole run -- "neither the login form nor the link to it appeared"
    (runs 48570768756 and 48594523744, the launcher's ANR on a cold hosted emulator). The app
    is healthy underneath, so on a timeout it is brought back to the front and looked at again.
    Only the timeouts are retried; the last one is raised, with its own words.
    """
    for attempt in range(1, attempts + 1):
        try:
            wait_for_the_login_screen()
            reveal_email_form()
            return
        except TimeoutError as error:
            if attempt == attempts:
                raise
            print(f"  [login] attempt {attempt}/{attempts} failed ({error}) -- "
                  f"bringing the app back to the front and looking again", flush=True)
            dump_failure_diagnostics(f"login-recover-{attempt}")
            bring_the_app_to_the_front()


def login():
    # In CI the app is installed fresh every time, so it always starts signed out. Locally it
    # does not: a second run on the same emulator opens straight into the apiary list, and
    # waiting for a "Sign In" that will never come wasted a whole run.
    if "My Apiaries" in get_ui_dump():
        print("Already signed in — skipping the login.", flush=True)
        return

    print("Logging in…", flush=True)
    reach_the_login_form()
    wait_for("Sign In", timeout=30)
    time.sleep(1.5)  # let fields finish rendering

    # The Sign In button is only enabled once both fields are non-blank
    # (Compose: enabled = email.isNotBlank() && password.isNotBlank()).
    # Tapping it while disabled is a silent no-op — no request is ever sent,
    # so a downstream wait_for("My Apiaries") would time out no matter how
    # long, regardless of backend speed. Confirm the button is actually
    # enabled before tapping, retrying field entry if `adb input text`
    # raced the field gaining focus and didn't register.
    dump = None
    for attempt in range(1, 4):
        tap_editable_field(0)
        time.sleep(0.5)
        type_text(DEMO_EMAIL)

        tap_editable_field(1)
        time.sleep(0.5)
        type_text(DEMO_PASSWORD)

        keyevent("KEYCODE_BACK")  # dismiss keyboard
        time.sleep(0.5)

        dump = get_ui_dump()
        if node_enabled(dump, "Sign In"):
            break
        print(f"  [login] Sign In still disabled after attempt {attempt} "
              f"(email/password may not have registered) — retrying…", flush=True)
        dump_failure_diagnostics(f"login-retry-{attempt}")
    else:
        raise RuntimeError("Sign In button never became enabled — email/password fields never registered")

    # Tap Sign In, retrying on any failure to reach 'My Apiaries'. Confirmed
    # via a captured UI dump that one failure mode here is a real "HTTP 500 "
    # error banner from the staging backend (measured directly: login usually
    # succeeds in <1s once warm, ~5-6s on a cold Neon/Vercel start). But this
    # workflow runs immediately after a successful deploy-production (see
    # workflow_run trigger), so a second, silent failure mode has also been
    # observed: the request just hangs past the 30s wait with no error banner
    # yet rendered (cold start taking longer than usual right after a fresh
    # deploy) — retrying only on a visible "HTTP "/"Network" banner missed
    # that case entirely, so we now retry on any timeout here.
    # AuthViewModel.login() resets error=null at the start of every attempt,
    # so simply re-tapping Sign In is a clean retry — no need to dismiss the
    # banner first.
    for login_attempt in range(1, 6):
        tap_node(dump, text="Sign In")
        try:
            skip_guided_tour_if_shown()
            wait_for("My Apiaries", timeout=30)
            print("  Logged in ✓", flush=True)
            return
        except TimeoutError:
            print(f"  [login] did not reach 'My Apiaries' on attempt {login_attempt} — retrying…", flush=True)
            dump_failure_diagnostics(f"login-retry-{login_attempt}")
            time.sleep(min(3 * login_attempt, 12))
            dump = get_ui_dump()
    raise RuntimeError("Login failed after repeated attempts")

# ── Individual captures ───────────────────────────────────────────────────────

def debug_dump_clickables(tag=""):
    """Print all clickable nodes with their bounds — helps diagnose tapping failures."""
    dump = get_ui_dump()
    root = ET.fromstring(dump)
    screen_h, screen_w = 2400, 1080
    hier = root.find(".")
    if hier is not None:
        b = _bounds(hier)
        if b:
            screen_w, screen_h = b[2], b[3]
    print(f"  [DEBUG {tag}] screen={screen_w}x{screen_h}", flush=True)
    for node in root.iter("node"):
        if node.get("clickable") == "true":
            b = _bounds(node)
            cd = node.get("content-desc", "")[:30]
            txt = node.get("text", "")[:30]
            if b:
                x1,y1,x2,y2 = b
                w,h = x2-x1,y2-y1
                print(f"  [DEBUG] clickable cd={cd!r} txt={txt!r} bounds={b} wh={w}x{h}", flush=True)
    # Also save dump XML for artifact inspection
    os.makedirs(DEBUG_DIR, exist_ok=True)
    xml_path = os.path.join(DEBUG_DIR, f"debug-dump-{tag.replace(' ','_')}.xml")
    with open(xml_path, "w", encoding="utf-8") as f:
        f.write(dump)
    print(f"  [DEBUG] dump saved to {xml_path}", flush=True)


def navigate_to_hive_detail():
    """Navigate ApiaryList → ApiaryDetail → HiveDetail."""
    # Step 1: make sure we're on the apiaries list
    if "My Apiaries" not in get_ui_dump():
        back_to_apiaries()
    time.sleep(1.5)

    # Step 2: tap first apiary; wait until "My Apiaries" disappears (= left ApiaryListScreen)
    tap_first_apiary()
    deadline = time.time() + 25
    while time.time() < deadline:
        dump = get_ui_dump()
        if "My Apiaries" not in dump:
            break
        time.sleep(1)
    else:
        raise TimeoutError("Never left apiary list after tapping")

    time.sleep(1)  # let ApiaryDetailScreen settle

    # Step 3: now on ApiaryDetailScreen — tap first hive card
    print("  on apiary detail, tapping first hive…", flush=True)
    tap_first_content_item()
    # HiveDetailScreen has a static "Inspections" section header — reliable signal
    wait_for("Inspections", timeout=20)
    time.sleep(0.5)


def capture_hive_detail():
    print("Capturing: android-hive-detail", flush=True)
    navigate_to_hive_detail()
    screenshot("android-hive-detail")


def capture_hive_stats():
    print("Capturing: android-hive-stats", flush=True)
    wait_for("Inspections", timeout=20)
    dump = get_ui_dump()
    tap_node(dump, content_desc="Statistics")
    wait_for("Hive Statistics", timeout=20)
    time.sleep(0.5)
    screenshot("android-hive-stats")
    keyevent("KEYCODE_BACK")
    wait_for("Inspections", timeout=20)


def capture_qr_batches():
    print("Capturing: android-qr-batches", flush=True)
    # "Print QR codes" icon lives on ApiaryListScreen top bar
    back_to_apiaries()
    wait_for("My Apiaries", timeout=15)
    dump = get_ui_dump()
    tap_node(dump, content_desc="Print QR codes")
    wait_for("QR Batches", timeout=15)
    # Wait for the list itself, not just the title: capturing right after the title gave a blank
    # screen with a spinner (PR #261). Either batch rows ("Batch abc12345…") or the empty state show.
    deadline = time.time() + 20
    while time.time() < deadline:
        dump = get_ui_dump()
        if "Batch " in dump or "No QR batches" in dump:
            break
        time.sleep(0.5)
    time.sleep(1.0)
    screenshot("android-qr-batches")
    keyevent("KEYCODE_BACK")


def back_to_apiaries():
    for _ in range(4):
        dump = get_ui_dump()
        if "My Apiaries" in dump:
            return
        keyevent("KEYCODE_BACK")
    wait_for("My Apiaries", timeout=15)


def capture_data_export():
    print("Capturing: android-data-export", flush=True)
    back_to_apiaries()
    wait_for("My Apiaries", timeout=15)
    dump = get_ui_dump()
    # Settings moved from the apiary list top bar into the bottom navigation bar, where the item
    # carries a text label instead of a content description.
    tap_node(dump, text="Settings")
    # "Settings" is also the bottom-bar label, so it is on screen everywhere — wait for a control
    # that only the Settings screen has *above the fold*. "Inspection Reminders" sits below the
    # account and password sections and is never on screen without scrolling (CI run 35123747449).
    wait_for("Display Name", timeout=15)
    time.sleep(1)
    # Scroll down until "Export Data" button (or "Data Export" section header) is visible. Settings
    # keeps growing (region, release notes, ...), so allow plenty of swipes — and look once more
    # after the last one: checking only before a swipe missed a section that the final swipe
    # had just brought on screen (CI run 37793498183).
    for _ in range(8):
        d = get_ui_dump()
        if "Export Data" in d or "Data Export" in d:
            break
        swipe(540, 1800, 540, 400, 600)
        time.sleep(0.8)
    else:
        d = get_ui_dump()
        if "Export Data" not in d and "Data Export" not in d:
            raise TimeoutError("Could not find Export Data section after scrolling")
    time.sleep(0.5)
    screenshot("android-data-export")
    keyevent("KEYCODE_BACK")


def capture_inspection_form():
    print("Capturing: android-inspection-form", flush=True)
    for _ in range(3):
        if "Inspections" in get_ui_dump():
            break
        keyevent("KEYCODE_BACK")
    else:
        wait_for("Inspections", timeout=15)
    dump = get_ui_dump()
    tap_node(dump, content_desc="New Inspection")
    wait_for("Date", timeout=15)
    time.sleep(0.5)
    screenshot("android-inspection-form")
    keyevent("KEYCODE_BACK")

def capture_inspection_frames():
    """The frame pickers sit below the fold — scroll to them so the help page can show
    the glove-friendly number buttons."""
    print("Capturing: android-inspection-frames", flush=True)
    dump = get_ui_dump()
    if "Date" not in dump:
        tap_node(dump, content_desc="New Inspection")
        wait_for("Date", timeout=15)
    wait_for("Brood Frames", timeout=15)
    for _ in range(3):
        if "Honey Frames" in get_ui_dump():
            break
        swipe(540, 1800, 540, 900)
        time.sleep(0.6)
    time.sleep(0.8)
    screenshot("android-inspection-frames")
    keyevent("KEYCODE_BACK")
    time.sleep(0.5)


def capture_inspection_form_bottom():
    """The foot of the form: weight, notes, your own fields and the Save button.

    The help page showed a picture taken by hand on 12 June 2026 (#419) with the old three-tab
    bar and a Save action in the app bar. Neither exists any more -- Save is a button at the
    foot of the form, which is precisely why the foot is worth a picture of its own.
    """
    print("Capturing: android-inspection-form-bottom", flush=True)
    dump = get_ui_dump()
    if "Date" not in dump:
        tap_node(dump, content_desc="New Inspection")
        wait_for("Date", timeout=15)
    for _ in range(10):
        dump = get_ui_dump()
        if "Notes" in dump and "Save" in dump:
            break
        swipe(540, 1800, 540, 700)
        time.sleep(0.5)
    else:
        raise RuntimeError("never reached the foot of the inspection form")
    time.sleep(0.8)
    screenshot("android-inspection-form-bottom")
    keyevent("KEYCODE_BACK")
    time.sleep(0.5)


def capture_qr_scan():
    """The scan screen: the viewfinder and the line that says what to aim at.

    This was the other half of #419 and was written off as "wants a camera". It does not: the
    picture worth showing is the viewfinder and the instruction, both drawn over whatever the
    camera sees, and the emulator's virtual scene is a camera. Before #424 there was nothing
    to photograph -- the overlay was a Surface with alpha 0 and an empty body.
    """
    print("Capturing: android-qr-scan", flush=True)
    for _ in range(3):
        if "My Apiaries" in get_ui_dump():
            break
        keyevent("KEYCODE_BACK")
        time.sleep(0.8)
    # The tab carries the short label; older builds exposed the long one as a description.
    dump = get_ui_dump()
    for attempt in ({"content_desc": "Scan QR code"}, {"text": "Scan"},
                    {"text": "Scan QR code"}):
        try:
            tap_node(dump, **attempt)
            break
        except RuntimeError:
            continue
    else:
        raise RuntimeError("could not find the Scan tab")
    # The permission dialog is the system's, not ours, and it only appears on a cold install.
    time.sleep(1.5)
    dump = get_ui_dump()
    for allow in ("While using the app", "Allow", "ALLOW"):
        if allow in dump:
            tap_node(dump, text=allow)
            time.sleep(1.5)
            break
    wait_for("Scan QR Code", timeout=20)
    # CameraX fades the preview in rather than cutting to it, so a picture taken too early gets
    # a half-faded frame -- washed out, and it looks like a rendering fault rather than a camera.
    time.sleep(5)
    screenshot("android-qr-scan")
    keyevent("KEYCODE_BACK")
    time.sleep(0.5)


def capture_hive_edit():
    """Hive detail → pencil: name, type, acquisition date and notes."""
    print("Capturing: android-hive-edit", flush=True)
    if "Inspections" not in get_ui_dump():
        navigate_to_hive_detail()
    dump = get_ui_dump()
    tap_node(dump, content_desc="Edit hive")
    wait_for("Hive name", timeout=15)
    time.sleep(0.6)
    screenshot("android-hive-edit")
    try:
        tap_node(get_ui_dump(), text="Cancel")
    except RuntimeError:
        keyevent("KEYCODE_BACK")
    time.sleep(0.5)


def capture_apiary_edit():
    """Apiary detail → pencil: this is where an apiary is put on the public map."""
    print("Capturing: android-apiary-edit", flush=True)
    if "Inspections" in get_ui_dump():
        keyevent("KEYCODE_BACK")
        time.sleep(1)
    if "My Apiaries" in get_ui_dump():
        tap_first_content_item()
        time.sleep(1.5)
    dump = get_ui_dump()
    tap_node(dump, content_desc="Edit Apiary")
    wait_for("Show on public map", timeout=15)
    time.sleep(0.6)
    screenshot("android-apiary-edit")
    try:
        tap_node(get_ui_dump(), text="Cancel")
    except RuntimeError:
        keyevent("KEYCODE_BACK")
    time.sleep(0.5)


# ── Failure diagnostics ───────────────────────────────────────────────────────

def summarize_ui_dump(dump, max_nodes=60):
    """Compact, information-dense summary of a uiautomator dump: one line per
    node that actually carries content (text or content-desc) or is
    interactive, with its enabled/clickable/focused state. A raw dump is
    mostly ~10 layers of empty FrameLayout/ComposeView wrapper nodes before
    reaching anything meaningful, so a naive dump[:4000] truncation can burn
    its whole budget on structure and never reach the interesting nodes
    (exactly what happened investigating this)."""
    root = ET.fromstring(dump)
    lines = []
    for node in root.iter("node"):
        text = node.get("text", "")
        cd = node.get("content-desc", "")
        clickable = node.get("clickable") == "true"
        if not text and not cd and not clickable:
            continue
        cls = node.get("class", "").rsplit(".", 1)[-1]
        lines.append(
            f"    {cls} text={text!r} content-desc={cd!r} "
            f"enabled={node.get('enabled')} clickable={clickable} "
            f"focused={node.get('focused')} bounds={node.get('bounds')}"
        )
        if len(lines) >= max_nodes:
            lines.append("    …(truncated)")
            break
    return "\n".join(lines) if lines else "    (no nodes with text/content-desc/clickable found)"


def dump_failure_diagnostics(tag):
    """Best-effort evidence on failure — without this, a CI failure gives no visibility into what
    was actually on screen (login error toast? unexpected dialog? blank/crashed screen?). The
    screenshot and the log go to DEBUG_DIR, which is gitignored and uploaded as its own artifact —
    they must never reach public/docs/screenshots, which the workflow commits wholesale; the UI
    summary and the top activity go to stdout so they are visible directly in the CI log.

    Logcat and the top activity are here because of #543. A Play-screenshot job waited 275
    seconds for the login screen, gave up, and left nothing behind at all — no way to tell a slow
    cold-booted emulator from an app that crashed on launch and was restarted into the same
    crash, or from one that came up behind a system dialog the UI dump does not match. Those are
    three different repairs, and the log distinguished none of them.
    """
    try:
        screenshot(f"android-DEBUG-{tag}", out_dir=DEBUG_DIR)
    except Exception as e:
        print(f"  [diagnostics] screenshot failed: {e}", flush=True)
    try:
        dump = get_ui_dump(retries=1)
        print(f"  [diagnostics] UI summary at failure ({tag}):\n{summarize_ui_dump(dump)}", flush=True)
    except Exception as e:
        print(f"  [diagnostics] UI dump failed: {e}", flush=True)
    try:
        # What is actually in front. One line answers "did the app even start", which is the
        # first question every one of these failures raises.
        activities = adb("shell", "dumpsys", "activity", "activities", capture=True) or ""
        on_top = [line.strip() for line in activities.splitlines()
                  if "ResumedActivity" in line or "mFocusedWindow" in line]
        print(f"  [diagnostics] on top: {'; '.join(on_top) or '(nothing resumed)'}", flush=True)
    except Exception as e:
        print(f"  [diagnostics] dumpsys failed: {e}", flush=True)
    try:
        # The tail only: a full buffer is tens of megabytes of emulator noise, and a crash or an
        # ANR is always in the last few thousand lines. Saved rather than printed, because it is
        # too long to read in the job log and the artifact is where somebody will look.
        os.makedirs(DEBUG_DIR, exist_ok=True)
        log = adb("logcat", "-d", "-t", "3000", capture=True) or ""
        path = os.path.join(DEBUG_DIR, f"logcat-{tag.replace(' ', '_')}.txt")
        with open(path, "w", encoding="utf-8", errors="replace") as f:
            f.write(log)
        fatal = [line for line in log.splitlines()
                 if "FATAL EXCEPTION" in line or "ANR in " in line or "Force finishing" in line]
        print(f"  [diagnostics] logcat saved to {path}"
              + (f" — {len(fatal)} fatal line(s): {fatal[0]}" if fatal else " — no fatal lines"),
              flush=True)
    except Exception as e:
        print(f"  [diagnostics] logcat failed: {e}", flush=True)

# ── Extra screens (best effort) ───────────────────────────────────────────────

def tap_desc(description, timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        dump = get_ui_dump()
        if f'content-desc="{description}"' in dump:
            tap_node(dump, content_desc=description)
            return
        time.sleep(1)
    raise TimeoutError(f"No element described as {description!r}")


def open_first_apiary():
    back_to_apiaries()
    tap_first_apiary()
    deadline = time.time() + 25
    while time.time() < deadline:
        if "My Apiaries" not in get_ui_dump():
            break
        time.sleep(1)
    time.sleep(1.5)


def capture_home_and_apiary_list():
    print("Capturing: android-home-summary, android-apiary-list", flush=True)
    back_to_apiaries()
    time.sleep(2.5)  # the summary loads after the list
    screenshot("android-home-summary")
    screenshot("android-apiary-list")


def capture_apiary_screens():
    print("Capturing: android-hive-list and the apiary tools", flush=True)
    open_first_apiary()
    screenshot("android-hive-list")
    for description, name in (
        ("Move hives", "android-moves"),
        ("Work together", "android-sharing"),
        ("Treatments", "android-treatments"),
    ):
        try:
            tap_desc(description, timeout=8)
            time.sleep(2.5)
            screenshot(name)
            keyevent("KEYCODE_BACK")
            time.sleep(1.0)
        except Exception as e:  # an owner-only or empty-apiary tool may be missing; the others still count
            print(f"  [skip] {name}: {e}", flush=True)
            for _ in range(2):
                if "My Apiaries" in get_ui_dump() or "Inspections" in get_ui_dump():
                    break
                keyevent("KEYCODE_BACK")
    back_to_apiaries()


def capture_moves_overview():
    print("Capturing: android-moves-overview", flush=True)
    back_to_apiaries()
    tap_desc("Map of moves")
    time.sleep(4.0)  # the map tiles
    screenshot("android-moves-overview")
    keyevent("KEYCODE_BACK")


def capture_beekeeping_year():
    print("Capturing: android-beekeeping-year", flush=True)
    back_to_apiaries()
    tap_desc("Beekeeping year")
    # The list loads, lays itself out and scrolls itself to today a moment after it opens.
    time.sleep(4.0)
    screenshot("android-beekeeping-year")
    keyevent("KEYCODE_BACK")


def capture_settings_screens():
    print("Capturing: android-settings-account, android-settings-reminders", flush=True)
    back_to_apiaries()
    tap_node(get_ui_dump(), text="Settings")
    wait_for("Display Name", timeout=15)
    time.sleep(1)
    screenshot("android-settings-account")
    for _ in range(4):
        if "Send inspection reminders" in get_ui_dump():
            break
        swipe(540, 1800, 540, 700, 600)
        time.sleep(0.8)
    time.sleep(0.5)
    screenshot("android-settings-reminders")


def capture_hornets_and_members():
    print("Capturing: android-hornet-*, android-community-stats", flush=True)
    tap_node(get_ui_dump(), text="Hornets")
    wait_for("Report", timeout=15)
    time.sleep(2.0)
    screenshot("android-hornet-home")
    for label, name in (("Report", "android-hornet-report"), ("Community", "android-hornet-community"), ("Traps", "android-hornet-traps")):
        try:
            tap_node(get_ui_dump(), text=label)
            time.sleep(2.5)
            screenshot(name)
        except Exception as e:
            print(f"  [skip] {name}: {e}", flush=True)
    tap_node(get_ui_dump(), text="Members")
    time.sleep(3.0)
    screenshot("android-community-stats")


def best_effort(function):
    try:
        function()
    except Exception as e:
        print(f"  [skipped] {function.__name__}: {e}", flush=True)
        dump_failure_diagnostics(function.__name__)
        try:
            tap_node(get_ui_dump(), text="Apiaries")
        except Exception:
            pass


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    install_and_launch()
    login()

    capture_hive_detail()
    capture_hive_stats()
    capture_qr_batches()
    capture_data_export()

    # Re-navigate to hive detail for inspection form capture
    navigate_to_hive_detail()
    capture_inspection_form()
    capture_inspection_frames()
    capture_inspection_form_bottom()
    capture_hive_edit()
    capture_apiary_edit()

    # The rest is best effort: a screen that cannot be reached is reported in the log and the
    # diagnostics artifact, and the screenshots above are still delivered.
    for extra in (
        capture_home_and_apiary_list,
        capture_apiary_screens,
        capture_moves_overview,
        capture_beekeeping_year,
        capture_settings_screens,
        capture_hornets_and_members,
        capture_qr_scan,
    ):
        best_effort(extra)

    print("\nAll Android screenshots captured.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}", file=sys.stderr, flush=True)
        dump_failure_diagnostics("failure")
        sys.exit(1)
