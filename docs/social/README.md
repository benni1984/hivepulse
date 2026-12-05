# docs/social

Pictures and texts for recruiting testers — not part of the app, and nothing here is
deployed. The scripts are versioned, their output is not (see `.gitignore`): a render is
tens of megabytes, changes on every run, and this repository is public.

## The French flyer

A5, one page, built from one text with three pictures to choose between. It is what gets
handed to beekeepers in France, so it says what the test asks of them — fourteen days —
and why.

```bash
node docs/social/_shot-map.mjs community     # hornets | community | moves
python docs/social/_flyer.py community
node docs/social/_flyer.mjs community
```

That writes `flyer-testphase-fr-community.{html,pdf,png}`. The variant is only the picture
inside the phone mockup; `hornets` is the default and drops the suffix.

Append `-a4` to the last two steps to get two of the same flyer side by side on one A4
landscape sheet with a cut line down the middle — one sheet, one cut, two flyers:

```bash
python docs/social/_flyer.py community-a4
node docs/social/_flyer.mjs community-a4
```

The QR code points at `/fr/beta` and is drawn into the HTML, so the PDF needs no network.
The map screenshots come from **staging**, not production: production's public map holds
almost nothing, and an empty map sells nothing.

`_shot-map.mjs moves` signs in and wants `HP_USER` / `HP_PASS` (the `screenshots-fr`
account). The other two maps are public.

## The rest

- `gruppenbeitrag-testeurs.md` — the welcome post in the Google Group, five languages.
- `testprotokoll.md` — what a tester is asked to do.
- `offline.html`, `registre.html` + their `fb-*.png` renders — single-message cards,
  rendered with `_render.mjs`.
- `_shot-invoice.mjs` fills the French invoice form on staging and screenshots it. It
  never submits.
