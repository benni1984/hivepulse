#!/usr/bin/env python3
"""Does the Play listing still say what docs/store-listing.md says? (#774)

Reads only: the Play API shows the listing through an "edit", which is discarded, never committed.
Writes a report to $REPORT. Exit 0 = the same, 1 = different, 2 = could not find out.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_play_metadata import LISTING, read_listing  # noqa: E402
from upload_play_metadata import PACKAGE, _client, service_account  # noqa: E402

#: name in the document's metadata -> name in the Play API
FIELDS = {"title": "title", "short_description": "shortDescription",
          "full_description": "fullDescription"}


def _plain(text):
    return "\n".join(line.rstrip() for line in (text or "").replace("\r\n", "\n").split("\n")).strip()


def live_listings(service):
    edits = service.edits()
    edit_id = edits.insert(packageName=PACKAGE, body={}).execute()["id"]
    try:
        found = edits.listings().list(packageName=PACKAGE, editId=edit_id).execute()
    finally:
        edits.delete(packageName=PACKAGE, editId=edit_id).execute()
    return {entry["language"]: entry for entry in found.get("listings", [])}


def differences(wanted, live):
    """['de-DE: short_description', ...]"""
    found = []
    for locale, values in wanted.items():
        if locale not in live:
            found.append(f"{locale}: not in Play at all")
            continue
        found += [f"{locale}: {name}" for name, api in FIELDS.items()
                  if _plain(values[name]) != _plain(live[locale].get(api))]
    return found


def report(found):
    if not found:
        return "The Play listing matches docs/store-listing.md.\n"
    return ("The texts in the Play Console differ from `docs/store-listing.md`:\n\n"
            + "".join(f"- {line}\n" for line in found)
            + "\nTo send the document: Actions → **Play Metadata**, untick `dry_run` "
              "(\"keep\" leaves the pictures alone). If the console is right, change the document.\n")


def main():
    try:
        wanted = read_listing(LISTING.read_text(encoding="utf-8"))
        info = service_account(os.environ.get("PLAY_SERVICE_ACCOUNT_JSON", ""))
        found = differences(wanted, live_listings(_client(info)))
    except Exception as problem:  # not knowing must not look like "the same" or "different"
        print(f"::error::the listing could not be compared: {type(problem).__name__}: {problem}")
        return 2
    text = report(found)
    print(text, end="")
    if os.environ.get("REPORT"):
        Path(os.environ["REPORT"]).write_text(text, encoding="utf-8")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
