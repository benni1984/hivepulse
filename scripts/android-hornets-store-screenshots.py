#!/usr/bin/env python3 -u
"""Capture the Play store pictures of the Asian Hornet Tracker, for one language (#831).

The counterpart of HornetTrackerScreenshotUITests on the iPhone: the same four pictures in the same
order, from the same made-up data. A debug build is pointed at the little server below (the emulator
reaches the host as 10.0.2.2), so a picture shows nobody's report, name or position, and it looks the
same whenever it is taken.

Usage (inside the android-emulator-runner step):
    SCREENSHOT_LANG=de python3 -u scripts/android-hornets-store-screenshots.py
"""
import importlib.util
import io
import json
import os
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_distinct_pictures import identical_pictures  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
LANG = os.environ.get("SCREENSHOT_LANG", "en")
PACKAGE = "com.hivepulse.hornets"
APK_PATH = os.environ.get("APK_PATH", "android/hornets/build/outputs/apk/debug/hornets-debug.apk")
PORT = 8765
#: Near Freiburg, the position the iPhone pictures use; nobody lives at this point in particular.
HERE = (48.000, 7.850)

PICTURES = ["01-info", "02-report", "03-community", "04-traps"]
TABS = ["hornet_tab_info", "hornet_tab_map", "hornet_tab_report", "hornet_tab_community", "hornet_tab_traps"]

SIGHTING_TEXTS = {
    "en": ["On the ivy by the garden wall", "At the bird feeder, late morning", "Hovering at the hive entrance"],
    "de": ["Am Efeu an der Gartenmauer", "Am Vogelhaus, spät am Vormittag", "Schwebt vor dem Flugloch"],
    "fr": ["Sur le lierre du mur du jardin", "À la mangeoire, en fin de matinée", "En vol devant l'entrée de la ruche"],
    "es": ["En la hiedra del muro del jardín", "En el comedero de pájaros, a media mañana", "Vuela frente a la entrada de la colmena"],
    "pl": ["Na bluszczu przy murze ogrodu", "Przy karmniku, późnym rankiem", "Krąży przed wejściem do ula"],
}

TRAP_NAMES = {
    "en": ["Orchard", "Garden wall", "Vineyard edge"],
    "de": ["Obstgarten", "Gartenmauer", "Weinbergrand"],
    "fr": ["Verger", "Mur du jardin", "Bord de vigne"],
    "es": ["Huerto", "Muro del jardín", "Borde del viñedo"],
    "pl": ["Sad", "Mur ogrodu", "Skraj winnicy"],
}


# ── The made-up server ────────────────────────────────────────────────────────

def illustration(seed: str) -> bytes:
    """A drawn stand-in for a community photo: nobody's photograph goes into a store picture."""
    shade = sum(seed.encode()) % 3
    top, bottom = [(96, 158, 87), (78, 150, 110), (128, 158, 80)][shade], (210, 222, 170)
    size = (1000, 500)
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)
    for y in range(size[1]):
        t = y / (size[1] - 1)
        draw.line([(0, y), (size[0], y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    # The app's own icon, so the card shows the right animal.
    badge = Image.open(REPO / "distribution/icons-hornets/play-icon-512.png").convert("RGB").resize((240, 240))
    mask = Image.new("L", badge.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 239, 239), fill=255)
    image.paste(badge, ((size[0] - 240) // 2, (size[1] - 240) // 2), mask)
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def answer(path: str, language: str):
    """The JSON for a GET below /api/v1, or None."""
    path = path.split("?")[0].rstrip("/")
    if path.endswith("/hornets/stats"):
        return {"total_caught": 312, "total_nests": 9, "destroyed_nests": 6,
                "pending_sightings": 2, "confirmed_sightings": 14, "total_traps": 11}
    if path.endswith("/hornets/nests"):
        points = [(7.842, 47.996, "destroyed"), (7.871, 48.012, "destroyed"),
                  (7.815, 48.021, "destruction_ordered"), (7.889, 47.981, "reported"),
                  (7.853, 48.034, "reported")]
        return {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
             "properties": {"id": f"n{i}", "status": status, "reporter_name": None, "notes": None,
                            "photo_url": None, "created_at": "2026-09-14T08:30:00"}}
            for i, (lon, lat, status) in enumerate(points, 1)]}
    if path.endswith("/hornets/sightings"):
        texts = SIGHTING_TEXTS[language]
        rows = [("s1", "confirmed", 9, 0), ("s2", "pending", 2, 1), ("s3", "confirmed", 7, 1)]
        items = [{"id": sid, "photo_url": f"http://10.0.2.2:{PORT}/photos/{sid}.png",
                  "description": texts[i], "reporter_name": None, "status": status,
                  "yes_votes": yes, "no_votes": no, "created_at": "2026-12-01T09:30:00",
                  "latitude": None, "longitude": None}
                 for i, (sid, status, yes, no) in enumerate(rows)]
        return {"items": items, "total": 3, "page": 1, "per_page": 12, "pages": 1}
    if path.endswith("/hornets/traps/geojson"):
        return {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
             "properties": {"access_code": code, "name": name, "total_caught": caught}}
            for code, name, caught, lon, lat in [("AB12CD34", "Orchard", 41, 7.850, 48.000),
                                                 ("EF56GH78", "Apiary west", 23, 7.866, 48.018)]]}
    if path.endswith("/hornets/traps/nearby"):
        rows = [("AB12CD34", 48.000, 7.850, 180, 41), ("EF56GH78", 48.002, 7.853, 340, 27),
                ("JK90LM12", 47.997, 7.846, 520, 18)]
        return [{"access_code": code, "name": name, "latitude": lat, "longitude": lon,
                 "distance_m": distance, "total_caught": caught}
                for name, (code, lat, lon, distance, caught) in zip(TRAP_NAMES[language], rows)]
    return None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        if self.path.startswith("/photos/"):
            return self._send(200, "image/png", illustration(self.path))
        body = answer(self.path, LANG)
        if body is None:
            return self._send(404, "application/json", b'{"detail":{"code":"NOT_FOUND"}}')
        return self._send(200, "application/json", json.dumps(body).encode())

    def _send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):  # noqa: A002
        print(f"  [mock] {format % args}", flush=True)


# ── Driving the app ───────────────────────────────────────────────────────────

def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def strings(language: str) -> dict[str, str]:
    """The tracker's words, with the fall back to English the app has."""
    folders = ["values"] + ([] if language == "en" else [f"values-{language}"])
    words: dict[str, str] = {}
    for folder in folders:
        tree = ET.parse(REPO / "android/hornetkit/src/main/res" / folder / "strings.xml")
        for node in tree.getroot().findall("string"):
            words[node.get("name")] = "".join(node.itertext()).replace("\\'", "'").replace('\\"', '"')
    return words


def find(dump: str, text: str):
    """The bounds of the node that reads exactly `text`, or None."""
    for node in ET.fromstring(dump).iter("node"):
        if node.get("text") == text:
            left_top, right_bottom = node.get("bounds")[1:-1].split("][")
            return tuple(int(v) for v in left_top.split(",") + right_bottom.split(","))
    return None


def wait_for(A, text: str, timeout: int = 60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        dump = A.get_ui_dump()
        bounds = find(dump, text)
        if bounds:
            return bounds
        if A.dismiss_blocking_system_dialog(dump):
            deadline = max(deadline, time.time() + timeout)
        time.sleep(1)
    raise TimeoutError(f"{text!r} never appeared within {timeout}s")


def tap_text(A, text: str):
    left, top, right, bottom = wait_for(A, text)
    A.tap((left + right) // 2, (top + bottom) // 2)


def tap_tab(A, words: dict, key: str):
    """The tab row scrolls: with long labels the last tabs start off the screen."""
    # Any tab that is on the screen says where the row is: the one selected last may have pushed
    # "Info" off it.
    dump = A.get_ui_dump()
    row = next((b for k in TABS if (b := find(dump, words[k]))), None)
    if row is None:
        row = wait_for(A, words[key])
    y = (row[1] + row[3]) // 2
    for _ in range(5):
        if find(A.get_ui_dump(), words[key]):
            break
        A.swipe(900, y, 200, y)
    tap_text(A, words[key])


def keep_the_position_fixed():
    """The emulator's GPS alone leaves the app without a position: it asks for a balanced one, which
    comes from the network providers. So all three are stood in for, and fed again and again."""
    def shell(*args):
        done = subprocess.run(["adb", "shell", *args], capture_output=True, text=True)
        said = (done.stdout + done.stderr).strip()
        if said:
            print(f"  [position] {' '.join(args)}: {said.splitlines()[0]}", flush=True)

    providers = ("gps", "network", "fused")
    shell("appops", "set", "com.android.shell", "android:mock_location", "allow")
    shell("cmd", "location", "set-location-enabled", "true")
    for name in providers:
        shell("cmd", "location", "providers", "add-test-provider", name)
        shell("cmd", "location", "providers", "set-test-provider-enabled", name, "true")

    def send():
        while True:
            subprocess.run(["adb", "emu", "geo", "fix", str(HERE[1]), str(HERE[0])], capture_output=True)
            for name in providers:
                shell("cmd", "location", "providers", "set-test-provider-location", name,
                      "--location", f"{HERE[0]},{HERE[1]}")
            time.sleep(2)
    threading.Thread(target=send, daemon=True).start()


def install_in_language(A):
    A.quiet_system_dialogs()
    A.adb("install", "-r", APK_PATH)
    for permission in ("ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION"):
        A.adb("shell", "pm", "grant", PACKAGE, f"android.permission.{permission}")
    subprocess.run(["adb", "shell", "cmd", "locale", "set-app-locales", PACKAGE,
                    "--user", "current", "--locales", LANG], capture_output=True)
    said = subprocess.run(["adb", "shell", "cmd", "locale", "get-app-locales", PACKAGE],
                          capture_output=True, text=True).stdout
    if LANG != "en" and LANG not in said:
        raise RuntimeError(f"asked Android for {LANG} and it reports {said.strip() or 'no app locale'}")
    keep_the_position_fixed()
    A.adb("shell", "am", "start", "-n", f"{PACKAGE}/.MainActivity")


def open_nearby_traps(A, words: dict, attempts: int = 4):
    """The list asks for the position once, when it opens: without one it is opened again."""
    for attempt in range(1, attempts + 1):
        tap_tab(A, words, "hornet_tab_traps")
        tap_text(A, words["hornet_traps_nearby"])
        try:
            wait_for(A, TRAP_NAMES[LANG][0], timeout=20)
            return
        except TimeoutError:
            if attempt == attempts:
                raise
            print(f"  [traps] attempt {attempt}: no list yet, opening it again", flush=True)
            # Leaving the tab is what forgets the open list.
            tap_text(A, words["hornet_tab_community"])


def capture(A, shoot):
    words = strings(LANG)

    wait_for(A, words["hornet_tab_info"], timeout=90)
    wait_for(A, "312")
    shoot("01-info")

    tap_tab(A, words, "hornet_tab_report")
    tap_text(A, words["hornet_report_nest_tab"])
    tap_text(A, words["action_use_my_location"])
    time.sleep(3)
    shoot("02-report")

    tap_tab(A, words, "hornet_tab_community")
    wait_for(A, SIGHTING_TEXTS[LANG][0])
    time.sleep(3)  # the drawn photos
    shoot("03-community")

    open_nearby_traps(A, words)
    time.sleep(1)
    shoot("04-traps")


def main() -> int:
    A = _load("android_screenshots", "android-screenshots.py")
    store = _load("android_store_screenshots", "android-store-screenshots.py")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Capturing Hornet Tracker pictures in {LANG} → {store.OUT_DIR}", flush=True)
    try:
        install_in_language(A)
        capture(A, store.screenshot)
    except Exception as error:
        print(f"\nERROR: {error}", file=sys.stderr, flush=True)
        A.dump_failure_diagnostics(f"hornets-{LANG}")
        return 1
    taken = sorted(p.stem for p in store.OUT_DIR.glob("*.png"))
    if taken != PICTURES:
        print(f"Expected {PICTURES}, got {taken}", flush=True)
        return 1
    twins = identical_pictures(store.OUT_DIR)
    if twins:
        print(f"Identical pictures: {twins}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
