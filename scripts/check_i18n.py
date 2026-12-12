#!/usr/bin/env python3
"""Plausibility check for translations across the whole project.

Run from the repository root:

    python scripts/check_i18n.py            # report and exit non-zero on findings
    python scripts/check_i18n.py --list     # also print every finding, not just the first few

It checks, for web (next-intl), iOS (.strings), Android (strings.xml) and the backend:

  * every locale defines every key the reference locale defines, and no stale extras
  * no empty translations
  * placeholders ({name}, %1$s, %@, %d) match the reference string
  * the help URL points at the matching language
  * user-visible screens do not hardcode English text
  * backend error messages and notification templates exist in all five languages

Android also has this as a unit test (TranslationCompletenessTest); this script is the
cross-platform version that CI runs for every component at once.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCALES = ("en", "de", "fr", "es", "pl")
# &amp; &lt; &gt; &quot; &#39; and friends: right in XML and JSX text, wrong in a .strings file or a JSON message.
ENTITY = re.compile(r"&(?:amp|lt|gt|quot|apos|#\d+);")

findings: list[tuple[str, str]] = []


def fail(area: str, message: str) -> None:
    findings.append((area, message))


# ── helpers ───────────────────────────────────────────────────────────────────

def flatten(data: dict, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in data.items():
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(flatten(value, full))
        else:
            out[full] = value
    return out


def compare(area: str, reference: dict[str, str], other: dict[str, str], locale: str,
            placeholder: re.Pattern[str]) -> None:
    for key in sorted(set(reference) - set(other)):
        fail(area, f"{locale}: missing key {key!r} (en: {reference[key]!r})")
    for key in sorted(set(other) - set(reference)):
        fail(area, f"{locale}: stale key {key!r} — not in the reference locale")
    for key in sorted(set(reference) & set(other)):
        value = other[key]
        if isinstance(value, str) and not value.strip():
            fail(area, f"{locale}: empty translation for {key!r}")
        if isinstance(value, str) and isinstance(reference[key], str):
            want = sorted(placeholder.findall(reference[key]))
            got = sorted(placeholder.findall(value))
            if want != got:
                fail(area, f"{locale}: {key!r} has placeholders {got} but English has {want}")


# ── Grammar rules that are mechanical ────────────────────────────────────────
#
# Most wording cannot be checked by a machine. Two rules can, and both were broken in ways no
# parity check could see -- the keys existed, the values were non-empty, and the text was
# genuinely in the right language. It was simply wrong (#433, #434).
#
# Spanish: `y` becomes `e` before an i- or hi- sound, and only there. The repository had
# "colmenas e revisiones" nine times and "nombre y idioma" twice -- both halves of the same rule
# broken in opposite directions, from replacing the word after the conjunction and leaving the
# conjunction alone.
#
# French: `de` elides to `d'` before a vowel or a mute h, and only there. The repository had
# "rappels d'visite" twice, in the reminder settings.

# A word beginning with an i sound: i, í, hi. `hie-`/`hia-` keep `y` ("agua y hielo"), because
# there the i is a semivowel.
ES_I_SOUND = re.compile(r"^(?:[ií]|hi(?![ae]))", re.IGNORECASE)
ES_CONJ = re.compile(r"(?<![\w])([ye])\s+([^\s<>{}\[\]]+)")

# The insect this app tracks is the avispa asiática (Vespa velutina). A bare "avispa" is a
# common wasp, and "avispón europeo" (Vespa crabro) is the protected species a beekeeper must
# NOT trap -- so naming the wrong one is not a style question. Spanish therefore uses the
# species name where the name is given and the genus "avispón" in the short slots, and a bare
# "avispa" only in the deliberate contrasts ("avispa común") that tell the three apart (#435).
ES_BARE_WASP = re.compile(
    r"\bavispas?\b(?!\s+(?:asi[aá]tic|com[uú]n|comunes|velutina))", re.IGNORECASE
)

FR_VOWEL = re.compile(r"^(?:[aeiouyàâäéèêëîïôöùûüAEIOUY]|h)", re.IGNORECASE)
FR_ELISION = re.compile(r"(?<![\w])d['\u2019]\s*([a-zA-Zà-ÿ]+)")


def check_grammar(area: str, locale: str, strings: dict[str, str]) -> None:
    """The rules above, over one platform's strings for one language."""
    for key, value in strings.items():
        if not isinstance(value, str):
            continue
        if locale == "es":
            for conj, following in ES_CONJ.findall(value):
                i_sound = bool(ES_I_SOUND.match(following))
                if conj.lower() == "e" and not i_sound:
                    fail(area, f"es: {key!r} has 'e {following}' — Spanish uses 'y' unless the "
                               f"next word starts with an i or hi sound")
                if conj.lower() == "y" and i_sound:
                    fail(area, f"es: {key!r} has 'y {following}' — becomes 'e' before an "
                               f"i or hi sound")
            wasp = ES_BARE_WASP.search(value)
            if wasp:
                fail(area, f"es: {key!r} says {wasp.group(0)!r} — a bare 'avispa' is a common "
                           f"wasp. The tracked species is the 'avispa asiática'; its genus, "
                           f"for the short labels, is 'avispón'")
        elif locale == "fr":
            for following in FR_ELISION.findall(value):
                if not FR_VOWEL.match(following):
                    fail(area, f"fr: {key!r} has \"d'{following}\" — 'de' only elides before a "
                               f"vowel or a mute h")


# ── Visible text typed straight into a page ────────────────────────
#
# iOS and Android have been scanned for hardcoded English since early on. The web never was,
# which is how an English back-link came to sit at the foot of the trap page in all five
# languages (#439).
#
# A pattern looking for `>text<` on one line finds nothing, because a JSX child stands on a line
# of its own:
#
#     <Link href="/hornets">
#       ← Hornets Tracker
#     </Link>
#
# What marks it as prose is the shape: a line holding only text, between a line that ends a tag
# and a line that opens one.

_TEXT_ONLY = re.compile(r"^\s*(?![/<{}])([^<>{}]+?)\s*$")
_HAS_WORDS = re.compile(r"[A-Za-z]{3}")
_NOT_PROSE = re.compile(r"^(import|export|const|let|var|return|function|type|interface|if|"
                        r"else|for|while|case|default|await|async|new |class |\*|//|/\*|\}|"
                        r"\)|;|,|:|=)")
# A ternary inside JSX braces wraps onto its own line and reads as text until you see the
# operators: `deleteConfirmId === fd.id ? (`. No sentence shown to a reader carries these.
_CODE_SMELL = re.compile(r"===|!==|=>|&&|\|\||\($")
# Language names are written in their own language on purpose.
_ENDONYMS = {"English", "Deutsch", "Polski", "Español", "Français",
             "HivePulse", "Hive", "Pulse"}


def hardcoded_jsx_text(source: str) -> list[tuple[int, str]]:
    """Lines of one .tsx file that show text to a reader without going through a translation."""
    lines = source.splitlines()
    out: list[tuple[int, str]] = []
    for number, line in enumerate(lines, 1):
        match = _TEXT_ONLY.match(line)
        if not match:
            continue
        text = match.group(1).strip()
        if (not _HAS_WORDS.search(text) or _NOT_PROSE.match(text)
                or _CODE_SMELL.search(text) or text in _ENDONYMS or text.isupper()):
            continue
        before = next((lines[i] for i in range(number - 2, -1, -1) if lines[i].strip()), "")
        after = next((lines[i] for i in range(number, len(lines)) if lines[i].strip()), "")
        if not before.rstrip().endswith(">") or not after.lstrip().startswith("<"):
            continue
        out.append((number, text))
    return out


# ── web ───────────────────────────────────────────────────────────────────────

def check_web() -> None:
    area = "web"
    messages = {}
    for locale in LOCALES:
        path = ROOT / "messages" / f"{locale}.json"
        if not path.exists():
            fail(area, f"messages/{locale}.json is missing")
            continue
        messages[locale] = flatten(json.loads(path.read_text(encoding="utf-8")))
        for key, value in messages[locale].items():
            if ENTITY.search(value):
                fail(area, f"{locale}: {key} contains an HTML entity, write the character itself")
    if "en" not in messages:
        return
    placeholder = re.compile(r"\{[a-zA-Z0-9_]+\}")
    for locale in LOCALES[1:]:
        if locale in messages:
            compare(area, messages["en"], messages[locale], locale, placeholder)
            check_grammar(area, locale, messages[locale])

    for folder in ("app", "components"):
        for page in sorted((ROOT / folder).rglob("*.tsx")):
            if "/content/" in page.as_posix():
                continue  # help pages are one file per language by design
            rel = page.relative_to(ROOT).as_posix()
            for number, text in hardcoded_jsx_text(page.read_text(encoding="utf-8")):
                fail(area, f"hardcoded text {text!r} in {rel}:{number}")

    # Page metadata must be localized, not a single English string for every locale
    layout = (ROOT / "app/[locale]/layout.tsx")
    if layout.exists() and "generateMetadata" not in layout.read_text(encoding="utf-8"):
        fail(area, "app/[locale]/layout.tsx has no generateMetadata — titles stay English in every locale")


# ── iOS ───────────────────────────────────────────────────────────────────────

STRINGS_LINE = re.compile(r'^\s*"([^"]+)"\s*=\s*"(.*)";\s*$')


def load_strings(path: pathlib.Path) -> dict[str, str]:
    table: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = STRINGS_LINE.match(line)
        if match:
            table[match.group(1)] = match.group(2)
    return table


def check_ios() -> None:
    area = "ios"
    base = ROOT / "ios/HivePulse/Resources"
    tables = {}
    for locale in LOCALES:
        path = base / f"{locale}.lproj/Localizable.strings"
        if not path.exists():
            fail(area, f"{locale}.lproj/Localizable.strings is missing")
            continue
        tables[locale] = load_strings(path)
        # A .strings file is plain text: "&amp;" shows up on screen as "&amp;" (it did, in Settings).
        for key, value in tables[locale].items():
            if ENTITY.search(value):
                fail(area, f"{locale}: {key} contains an HTML entity, write the character itself")
    if "en" not in tables:
        return
    placeholder = re.compile(r"%(?:\d+\$)?[@dfs]")
    for locale in LOCALES[1:]:
        if locale in tables:
            compare(area, tables["en"], tables[locale], locale, placeholder)
            check_grammar(area, locale, tables[locale])

    literal = re.compile(r'(?:Text|Button|Label)\(\s*"([A-Z][A-Za-z ]{3,})"')
    for swift in sorted((ROOT / "ios/HivePulse").rglob("*.swift")):
        if "/Testing/" in swift.as_posix():
            continue
        for number, line in enumerate(swift.read_text(encoding="utf-8").splitlines(), 1):
            if "NSLocalizedString" in line or line.strip().startswith("//"):
                continue
            for match in literal.finditer(line):
                text = match.group(1)
                if text not in {"HivePulse", "Hive", "Pulse"} and not text.isupper():
                    fail(area, f"hardcoded English {text!r} in {swift.name}:{number}")

    check_runtime_labels(area, sorted((ROOT / "ios/HivePulse/Views").rglob("*.swift")))


# ── Labels assembled at runtime ───────────────────────────────────────────────
#
# The checks above read the source for English that was typed in. They cannot see a label that
# is *computed*: the backend sends `top_bar`, the screen swaps the underscore for a space and
# upper-cases the first letter, and "Top Bar" appears in every language. Nothing English is ever
# written down, so nothing is ever flagged -- and in English the result is indistinguishable from
# the real label, so nobody notices either. Four screens did this for months (#428).

# The shape of the mistake, per platform.
RUNTIME_LABEL = {
    "ios": re.compile(r"\.capitalized\b|replacingOccurrences\(of:\s*\"_\""),
    "android": re.compile(r"replaceFirstChar|\.replace\(\"_\",\s*\" \"\)"),
}

# A locale in the same breath means a date or a month being formatted for the reader, which is
# the one legitimate use: `getDisplayName(TextStyle.FULL_STANDALONE, locale)`,
# `capitalized(with: formatter.locale)`.
LOCALE_AWARE = re.compile(r"locale|Locale|formatter|Formatter|DisplayName")


def check_runtime_labels(area: str, files: list[pathlib.Path]) -> None:
    pattern = RUNTIME_LABEL[area]
    for path in files:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith(("//", "*", "/*")):
                continue
            if not pattern.search(line) or LOCALE_AWARE.search(line):
                continue
            fail(area, f"label built from a raw value in {path.name}:{number} — "
                       f"look the translation up instead")


# ── Android ───────────────────────────────────────────────────────────────────

def load_xml(path: pathlib.Path) -> dict[str, str]:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    return {node.get("name"): (node.text or "") for node in root.iter("string")}


# The hornet tracker is a library (:hornetkit) shared by the HivePulse app and the standalone
# Hornet Tracker app (:hornets). Its strings count as the app's own: every check below that reads
# "the Android strings" has to see them, or it passes by not looking.
ANDROID_STRING_MODULES = ("android/app", "android/hornetkit")
ANDROID_FOLDERS = {"en": "values", "de": "values-de", "fr": "values-fr", "es": "values-es", "pl": "values-pl"}


def load_android_table(area: str, locale: str) -> dict[str, str] | None:
    """One locale's strings from every module that ships in the HivePulse app, merged."""
    table: dict[str, str] = {}
    for module in ANDROID_STRING_MODULES:
        path = ROOT / module / "src/main/res" / ANDROID_FOLDERS[locale] / "strings.xml"
        if not path.exists():
            fail(area, f"{module}/{ANDROID_FOLDERS[locale]}/strings.xml is missing — {locale} falls back to English")
            return None
        table.update(load_xml(path))
    return table


def check_standalone_android_name(area: str, tables: dict) -> None:
    """The Hornet Tracker app's launcher name is the short label of the bottom tab, per language."""
    for locale, folder in ANDROID_FOLDERS.items():
        path = ROOT / "android/hornets/src/main/res" / folder / "strings.xml"
        if not path.exists():
            fail(area, f"hornets/{folder}/strings.xml is missing — {locale} would show the English name")
            continue
        name = load_xml(path).get("app_name")
        expected = tables.get(locale, {}).get("tab_hornets")
        if name != expected:
            fail(area, f"hornets app_name {name!r} ({locale}) is not the tab label {expected!r}")


def check_android() -> None:
    area = "android"
    tables = {}
    for locale in ANDROID_FOLDERS:
        table = load_android_table(area, locale)
        if table is not None:
            tables[locale] = table
    check_standalone_android_name(area, tables)
    if "en" not in tables:
        return
    placeholder = re.compile(r"%\d+\$[sd]")
    for locale in LOCALES[1:]:
        if locale in tables:
            compare(area, tables["en"], tables[locale], locale, placeholder)
            help_url = tables[locale].get("url_help", "")
            if help_url and f"/{locale}/help" not in help_url:
                fail(area, f"{locale}: url_help points at {help_url!r}")
            check_grammar(area, locale, tables[locale])

    literal = re.compile(r'(?:contentDescription\s*=\s*|Text\(\s*)"([A-Z][A-Za-z ]{3,})"')
    ui_sources = sorted(
        list((ROOT / "android/app/src/main/java/com/hivepulse/app/ui").rglob("*.kt"))
        + list((ROOT / "android/hornetkit/src/main/java").rglob("*.kt"))
    )
    for kotlin in ui_sources:
        for number, line in enumerate(kotlin.read_text(encoding="utf-8").splitlines(), 1):
            if "stringResource" in line:
                continue
            for match in literal.finditer(line):
                text = match.group(1)
                if text != "HivePulse" and not text.isupper():
                    fail(area, f"hardcoded English {text!r} in {kotlin.name}:{number}")

    check_runtime_labels(area, ui_sources)


# ── The two apps must read alike ─────────────────────────────
#
# The rule in CLAUDE.md is that Android and the iPhone use the same wording. It lived in that
# file and in nobody's test, so 103 strings had drifted apart (#436): German said both
# "Durchsicht" and "Kontrolle", each app used "Bruträhmchen" on one screen and "Brutwaben" on
# another -- and the other way round from each other -- and the iPhone's Spanish called a hornet
# a wasp.
#
# No key-based check can see this: the key names differ by platform (`hornet_title` against
# `hornets.title`). Matching on the English value needs no mapping at all. If both apps show the
# identical English sentence, it is the same thing in the same place, and the other four
# languages should agree too.
#
# Polish had zero differences while Spanish had 52, which is what made it worth fixing rather
# than excusing: one language had been done consistently, so it was possible.

# A platform genuinely needing different words goes here, with the reason. Empty is the goal:
# every entry is wording a reader sees differently on their phone than on someone else's.
APP_WORDING_EXCEPTIONS: dict[tuple[str, str], str] = {}

# One English word is not a sentence. "Save" labels twenty different buttons, and two platforms
# putting it in different places proves nothing, so only phrases are compared.
MIN_COMPARABLE = 12


def check_app_wording(android_tables: dict, ios_tables: dict) -> None:
    def unique_by_value(table: dict[str, str]) -> dict[str, str]:
        seen: dict[str, list[str]] = {}
        for key, value in table.items():
            seen.setdefault(value.strip(), []).append(key)
        return {value: keys[0] for value, keys in seen.items() if len(keys) == 1}

    if "en" not in android_tables or "en" not in ios_tables:
        return
    by_android = unique_by_value(android_tables["en"])
    by_ios = unique_by_value(ios_tables["en"])
    shared = [v for v in sorted(set(by_android) & set(by_ios)) if len(v) >= MIN_COMPARABLE]

    for english in shared:
        android_key, ios_key = by_android[english], by_ios[english]
        for locale in LOCALES[1:]:
            if locale not in android_tables or locale not in ios_tables:
                continue
            a = android_tables[locale].get(android_key, "").strip()
            i = ios_tables[locale].get(ios_key, "").strip()
            if not a or not i or a == i:
                continue
            if (locale, android_key) in APP_WORDING_EXCEPTIONS:
                continue
            fail("android", f"{locale}: {android_key!r} and the iPhone's {ios_key!r} show the "
                            f"same English but differ — Android {a!r}, iPhone {i!r}")


# The five bottom tabs are the app's own navigation, and CLAUDE.md fixes them by name and by
# order. check_app_wording cannot see them: MIN_COMPARABLE skips anything under 12 characters
# and every tab label is one word. That is the gap #435 came through — Android's tab said
# "Avispones", the iPhone's said "Avispas", and a reader on one of the two phones was told the
# app tracks common wasps. Short is exactly why it needs its own check: there is no sentence
# around a tab label to make the mistake obvious.
#
# Android draws the tab from tab_scan_short, not tab_scan — tab_scan is the screen's own title.
TAB_LABELS = (
    ("tab_apiaries", "tab.apiaries"),
    ("tab_scan_short", "tab.scan"),
    ("tab_hornets", "tab.hornets"),
    ("tab_members", "tab.members"),
    ("tab_settings", "tab.settings"),
)


def check_tab_labels(android_tables: dict, ios_tables: dict) -> None:
    both = [loc for loc in LOCALES if loc in android_tables and loc in ios_tables]
    for android_key, ios_key in TAB_LABELS:
        for locale in both:
            a = android_tables[locale].get(android_key, "").strip()
            i = ios_tables[locale].get(ios_key, "").strip()
            if not a:
                fail("android", f"{locale}: the bottom tab {android_key!r} has no text")
            if not i:
                fail("ios", f"{locale}: the bottom tab {ios_key!r} has no text")
            if a and i and a != i:
                fail("android", f"{locale}: the bottom tab reads {a!r} on Android and {i!r} on "
                                f"the iPhone ({android_key} / {ios_key}) — the two apps name "
                                f"the same place the same way")


# One feature, one name per language (#440). The hornet tracker had three per language: the
# website's navigation, its page title and its help index each said something different, and
# the apps a fourth thing. The name has to say which species, because the European hornet is
# protected and must not be trapped — "Hornet Tracker" does not tell a reader which insect the
# app is about. hornets.title on the website is the reference; everything else follows it.
FEATURE_NAME_WEB = ("nav.hornets", "meta.hornetsTitle",
                    "helpIndex.topics.hornet-tracker.title")


def check_feature_name(web_tables: dict, android_tables: dict, ios_tables: dict) -> None:
    for locale in [loc for loc in LOCALES if loc in web_tables]:
        web = web_tables[locale]
        reference = web.get("hornets.title", "").strip()
        if not reference:
            fail("web", f"{locale}: hornets.title is missing — the feature has no name to follow")
            continue
        for key in FEATURE_NAME_WEB:
            value = web.get(key, "").strip()
            if value and value != reference:
                fail("web", f"{locale}: {key!r} calls the hornet tracker {value!r}, hornets.title "
                            f"calls it {reference!r} — one name per language")
        for area, tables, key in (("android", android_tables, "hornet_title"),
                                  ("ios", ios_tables, "hornets.title")):
            value = tables.get(locale, {}).get(key, "").strip()
            if value and value != reference:
                fail(area, f"{locale}: {key!r} calls the hornet tracker {value!r}, the website "
                           f"calls it {reference!r} — one name per language, on all three clients")


# ── backend ───────────────────────────────────────────────────────────────────

def check_backend() -> None:
    area = "backend"
    path = ROOT / "backend/app/i18n.py"
    if not path.exists():
        fail(area, "backend/app/i18n.py is missing")
        return
    source = path.read_text(encoding="utf-8")
    blocks = re.findall(r'^\s{4}"([A-Z_]+)":\s*\{(.*?)\n\s{4}\}', source, re.S | re.M)
    if not blocks:
        fail(area, "no error-message blocks found in i18n.py — has the format changed?")
    for code, body in blocks:
        have = set(re.findall(r'"(en|de|fr|es|pl)":', body))
        for locale in sorted(set(LOCALES) - have):
            fail(area, f"error {code} has no {locale} message")

    if "SUPPORTED_LANGUAGES" in source:
        accepted = set(re.findall(r'"(en|de|fr|es|pl)"', source.split("SUPPORTED_LANGUAGES")[1][:80]))
        for locale in sorted(set(LOCALES) - accepted):
            fail(area, f"get_message never selects {locale!r} — that language is served in English")

    # Outgoing messages: reminder push, reminder email, password-reset email
    templates = ROOT / "backend/app/notifications_i18n.py"
    if not templates.exists():
        fail(area, "backend/app/notifications_i18n.py is missing")
        return
    source = templates.read_text(encoding="utf-8")
    entries = re.findall(r'^    "([a-z.]+)": \{\n(.*?)^    \},', source, re.S | re.M)
    if not entries:
        fail(area, "no notification templates found — has the format changed?")
    placeholder = re.compile(r"\{[a-z_]+\}")
    for key, body in entries:
        variants = dict(re.findall(r'"(en|de|fr|es|pl)":\s*"(.*)",', body))
        for locale in sorted(set(LOCALES) - set(variants)):
            fail(area, f"notification template {key} has no {locale} text")
        english = sorted(placeholder.findall(variants.get("en", "")))
        for locale, text in sorted(variants.items()):
            if sorted(placeholder.findall(text)) != english:
                fail(area, f"notification template {key}/{locale} has different placeholders")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true", help="print every finding")
    args = parser.parse_args()

    for check in (check_web, check_ios, check_android, check_backend):
        check()

    # These need more than one client at once, so they cannot live inside any one check.
    android_tables = {loc: load_android_table("android", loc) or {} for loc in LOCALES}
    ios_tables = {
        loc: load_strings(ROOT / "ios/HivePulse/Resources" / f"{loc}.lproj/Localizable.strings")
        for loc in LOCALES
    }
    web_tables = {
        loc: flatten(json.loads((ROOT / "messages" / f"{loc}.json").read_text(encoding="utf-8")))
        for loc in LOCALES
    }
    check_app_wording(android_tables, ios_tables)
    check_tab_labels(android_tables, ios_tables)
    check_feature_name(web_tables, android_tables, ios_tables)

    by_area: dict[str, list[str]] = {}
    for area, message in findings:
        by_area.setdefault(area, []).append(message)

    for area in ("web", "ios", "android", "backend"):
        items = by_area.get(area, [])
        status = "OK" if not items else f"{len(items)} finding(s)"
        print(f"{area:8} {status}")
        for message in (items if args.list else items[:10]):
            print(f"    - {message}")
        if not args.list and len(items) > 10:
            print(f"    … {len(items) - 10} more (use --list)")

    print()
    if findings:
        print(f"FAILED — {len(findings)} finding(s)")
        return 1
    print("All translation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
