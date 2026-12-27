# News drafts

A pull request with something worth telling beekeepers adds one JSON file here. When it is
merged, `.github/workflows/news-draft.yml` files it as an **unpublished draft**; a person reads
and publishes it under Dashboard → Admin → News. Nothing here ever publishes by itself.

Name the file after the date and the change, e.g. `2026-12-18-offline-message.json`:

```json
{
  "date": "2026-12-18",
  "tag": "feature",
  "text": {
    "en": {"title": "...", "body": "..."},
    "de": {"title": "...", "body": "..."},
    "fr": {"title": "...", "body": "..."},
    "es": {"title": "...", "body": "..."},
    "pl": {"title": "...", "body": "..."}
  }
}
```

`tag` is `feature`, `fix`, `design`, `release` or `privacy`. All five languages, no `published`.

Only **added** files are filed, so editing a file later does not file it again: correct the draft
in the editor instead. The repository is public, so a draft is readable here before it is
published.
