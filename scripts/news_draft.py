#!/usr/bin/env python3
"""File a news entry as a DRAFT, from a JSON file, with the draft token.

    NEWS_API_URL=https://<backend>/api/v1 NEWS_DRAFT_TOKEN=... python scripts/news_draft.py entry.json

`entry.json` is `{"date": "2026-12-13", "tag": "feature", "text": {"en": {"title", "body"}, ...}}`
(see docs/api-contract.md, "News"). The entry lands on the editor's list under Dashboard ->
Admin -> News, unpublished; a person reads it and publishes it there. This script cannot
publish, and neither can the token (`POST /admin/news/draft`).

The token comes from the environment and is never printed, never a flag (a flag lands in the
shell history) and never a file in this repository, which is public.
"""
import json
import os
import sys
import urllib.error
import urllib.request

LOCALES = ("en", "de", "fr", "es", "pl")


def build_request(path: str, api_url: str, token: str) -> urllib.request.Request:
    with open(path, encoding="utf-8") as handle:
        entry = json.load(handle)
    if "published" in entry:
        raise SystemExit("entry.json must not say anything about 'published': this files a draft.")
    missing = [loc for loc in LOCALES if loc not in entry.get("text", {})]
    if missing:
        # The editor would accept it, but a draft with a language missing is a draft somebody
        # has to finish before publishing, and the point is to hand over a finished one.
        raise SystemExit("text is missing for: " + ", ".join(missing))
    return urllib.request.Request(
        api_url.rstrip("/") + "/admin/news/draft",
        data=json.dumps(entry).encode("utf-8"),
        headers={"Content-Type": "application/json", "X-News-Token": token},
        method="POST",
    )


def main(argv) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    api_url = os.environ.get("NEWS_API_URL", "")
    token = os.environ.get("NEWS_DRAFT_TOKEN", "")
    if not api_url or not token:
        print("Set NEWS_API_URL and NEWS_DRAFT_TOKEN in the environment.", file=sys.stderr)
        return 2
    request = build_request(argv[1], api_url, token)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.load(response)
    except urllib.error.HTTPError as error:
        print(f"refused: HTTP {error.code}", file=sys.stderr)
        return 1
    print(f"draft {body['id']} filed; publish it under Dashboard -> Admin -> News")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
