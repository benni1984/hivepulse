# HivePulse features

The full list of what HivePulse does today, where to find it, and which document describes it.
The same list is shown to users at `/release-notes` on the website (source: `lib/releaseNotes.ts`), and
the apps open that page from **Settings → Release notes**. Keep the three in step: when a feature ships,
add it to `lib/releaseNotes.ts` (a line in `RELEASES`, and in `FEATURES` if it is new), write or extend its
help page in `app/[locale]/help/[slug]/content/`, publish a News entry in the editor (Dashboard → Admin → News), and update this file.

Platforms: **W** website, **I** iPhone app, **A** Android app. The iPhone app installs on an
iPad as well (#581) and shows the same screens there, so an **I** means both.

## Apiaries and hives

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Apiaries with name, address or GPS position, description, optional public map entry | Apiary list, apiary page | ✔ | ✔ | ✔ | Apiaries |
| Hives with type (Langstroth, Dadant, Top Bar, Warré, other), acquisition date, notes; made by hand with the amber New Hive button, no sticker needed | Apiary page, hive page | ✔ | ✔ | ✔ | Hives |
| Custom fields for hives and inspections, for the account or one apiary | Settings → custom fields; apiary toolbar | ✔ | ✔ | ✔ | Field definitions |

## QR codes

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Generate batches in advance, print as PDF | QR batches | ✔ | ✔ | ✔ | QR Batches |
| Scan a sticker to open the hive; first scan of a new code sets the hive up | Scan tab | | ✔ | ✔ | QR Batches |
| Delete a batch no hive uses (`409 QR_BATCH_IN_USE` otherwise) | QR batches | ✔ | ✔ | ✔ | QR Batches |

## Inspections

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Record varroa, temper, queen, brood and honey frames, weight, treatments applied, notes | Hive page → new inspection | ✔ | ✔ | ✔ | Inspections |
| Glove-friendly input: large buttons, words instead of numbers | Inspection form | | ✔ | ✔ | |
| Last visit card on the hive page; swipe or tap between the form and an "Earlier visits" page while recording (state kept) | Hive page; new inspection | | ✔ | ✔ | Inspections, tour "Look back while you record" |
| Works without a connection; uploaded later (`client_id` makes a repeat harmless) | Both apps | | ✔ | ✔ | Inspections |
| Read without a connection: apiaries, hives, inspections, treatments, move history, custom fields, QR scan and the home summary, from a local copy kept by `GET /sync/snapshot` (#882) | Both apps | | ✔ | ✔ | Offline Sync |
| Entries the server does not accept are listed as "Not uploaded": look at them, send again, discard (#898) | Both apps | | ✔ | ✔ | Offline Sync |
| Change and delete inspections without a connection; two edits of one inspection are merged, the same field is left to the user; also for inspections still waiting to be uploaded (#898) | Both apps | | ✔ | ✔ | Offline Sync |

## Home screen, treatments and reminders

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Home screen: next inspection, state of the hives, upcoming treatments, optional announcement card | Top of the apiary list / dashboard | ✔ | ✔ | ✔ | Home Summary |
| Planned treatments for a hive or an apiary: plan, mark done, reopen, delete | Hive page; apiary toolbar | ✔ | ✔ | ✔ | Planned Treatments |
| Inspection reminders with interval and season ("all year" or first to last month, spelled out) | Settings | ✔ | ✔ | ✔ | Reminders |

The announcement card is text the server sends (`announcement_*` settings); there is no advertising SDK.

## The beekeeping year

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Endless timeline of what to do when (feeding, inspections, swarm control, drone frames, moving and extracting per honey, varroa, winter), in five languages | Dashboard menu; calendar icon in the apiary list toolbar | ✔ | ✔ | ✔ | Beekeeping Year |
| Moved to the beekeeper's place by country and postal code (about 4 days per degree of latitude), adjustable by hand | Profile; Settings → Region | ✔ | ✔ | ✔ | Beekeeping Year |
| The same year as one picture: twelve months across, a row per subject, a bar per job, overlapping jobs stacked into lanes, a photograph of the thing itself; a forage is one bar from the move to the end of its harvest | Beekeeping year → Overview | ✔ | ✔ | ✔ | Beekeeping Year |
| On a phone the website replaces the picture with the year running down the screen, opened at today; the apps draw it wider than the screen and drag it sideways instead | Beekeeping year → Overview | ✔ | ✔ | ✔ | Beekeeping Year |
| A photograph of the job -- the plant in flower, a capped queen cell, the mite on a bee -- in both views, with its author and licence | Beekeeping year | ✔ | ✔ | ✔ | — |
| Questionnaire: rate all 38 entries for your own place, without an account -- it fits, later here, earlier here, not done here, with a size in days and a note. Unrated entries are not sent | `/year-feedback`; both apps link to it from the year screen | ✔ | | | Beekeeping Year |
| Ratings grouped per entry and region (150 km, at least 5 beekeepers, the median correction), offered to an admin with the spread, the verdict split and the notes; only an approval moves a date | Dashboard → Admin → Year proposals | ✔ | | | Admin |
| News in the apps: Settings → News in your language, unread count, and a dismissible banner on the apiary list for entries marked important (#736) | Settings → News | | ✔ | ✔ | News |
| News editor: write an entry in all five languages, save a draft, publish without a deployment (#614) | Dashboard → Admin → News | ✔ | | | News |

The content is `backend/app/beekeeping_year.py` (dates for central Germany), the arithmetic `backend/app/season.py`.
The ribbon's arithmetic is `lib/yearRibbon.ts`, ported to `YearRibbon.kt` and `YearRibbon.swift`; the three
test suites mirror each other case for case, because the same year has to come out the same shape on all
three. The photographs and their credits are `lib/yearPhotos.ts`, `YearPhotos.kt` and `YearPhotos.swift`,
all four files generated by `scripts/fetch_year_photos.py` and listed in `docs/photo-credits.md` -- most
are CC BY or CC BY-SA, so a credit that drifted between clients would be a licence breach. The apps carry
the pictures inside the app (1.2 MB), because at the apiary there is usually no signal. Five jobs still
have no usable photograph: issue 412.

The questionnaire is a web page on purpose and the apps only link to it: it needs no account, it is
filled in once, and it is 35 questions long, so a native copy on two platforms would be a large amount
of duplicated screen for something nobody does twice. What an app is good for is asking the question
where somebody is already looking at the dates and thinking "not here" -- so both year screens carry
the invitation, in the reader's language, and it opens the browser.

Nothing a beekeeper sends moves a date: `backend/app/year_feedback.py` groups the ratings and
`routers/admin.py` offers the groups. The direction of a correction is the verdict's, not the number's
-- `too_early` means the calendar is too early, so the entry belongs later -- and the server replaces
whatever sign it was sent (`YearRatingIn.clean`). The clients never ask anybody for a sign either
(`yearShiftDays`): a signed field whose direction another field already fixes is a field that gets
filled in backwards, and one backwards client would pull a median that otherwise agrees back towards
zero.
Guide values only; medicines subject to the approvals of the country.

## Moving hives

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Move hives between apiaries or to a new place, with day, forage and note | Apiary page / toolbar | ✔ | ✔ | ✔ | Moving Hives |
| History per hive, map of every journey | Hive page; map icon in the apiary list toolbar | ✔ | ✔ | ✔ | Moving Hives |
| "Back to where they came from" shortcut (client-side, from the moves overview) | Move form | ✔ | ✔ | ✔ | |

## Working together

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Invite another beekeeper by e-mail to an apiary or single hives | Apiary or hive → work together | ✔ | ✔ | ✔ | Sharing |
| Accept in the app, on the website, or through the e-mail link | Top of the apiary list; end of the list for a link (Apple/Google sign-in needs none) | ✔ | ✔ | ✔ | Sharing |
| Owner-only: delete, public map, move, invite (`403 OWNER_ONLY`) | | ✔ | ✔ | ✔ | Sharing |

## Statistics, data and community

Per-hive charts, overview of all apiaries, community statistics, JSON/CSV export; the hornet tracker with
reports, community photos, map and named traps. Supporters get a regional health map (varroa, mood, swarm, brood)
in the Members tab, drawn as soft round patches that blend into each other — the same on web, Android and iPhone.
See the help pages `hive-stats`, `community-stats`,
`data-export`, `hornet-tracker`, `hornet-traps`.

**A hornet photo can be reported** (#661): every photo in the community has a "Report photo" link on web, iPhone and
Android (`POST /hornets/sightings/{id}/report`). One report per client and photo; the third report hides it until
an admin decides, on the website under Dashboard → Admin → Hornet photos (web only, #833): say whether it is an
Asian hornet, which shows the photo again, or keep it hidden. Both stores require this for public user photos.

**The nest map opens where the beekeeper is** (#555), close enough to tell one village from the
next, and shows their own region even when nothing has been reported in it — that is an answer too.
It raises no permission prompt of its own: it asks only where permission is already granted
(`lib/deviceLocation.ts`, `OneTimeLocator.locateIfAlreadyAllowed`), because a prompt caused by opening
a map is one people refuse, and the refusal would also cost the report form, where the location is the
point. Without an answer it fits the reported nests, and only then falls back to a wide European view.
**Android drew a list under the same tab name** until #556 -- a card per nest, ever since the tracker was built -- and now draws the map too, by the same rules: the camera is `HornetMapCamera`, a pure function unit-tested without an emulator, and the location comes from `ACCESS_FINE_LOCATION` only where it is already granted.

### The treatment record

`GET /apiaries/{id}/treatment-record?year=YYYY` returns a PDF: every treatment carried out at that
apiary in that year, with the product, the amount, how many colonies, the planned and the actual
date and who recorded it, and the year's varroa readings beside them. Part of the subscription,
judged by the apiary's **owner**, so somebody invited onto an apiary can print the paperwork for
work they did.

Beekeepers in the EU must record the veterinary medicines they use, because bees are
food-producing animals (Art. 108(5) of Regulation (EU) 2019/6; in Germany §§ 1–2
Tierhalter-Arzneimittelanwendungs- und Nachweisverordnung and § 95a(3) TAMG). Five years, shown
on request.

Three things decide whether the document is any good:

* **The amount is free text, not a number with a unit.** A dose is written the way the product is
  applied — "2 × 15 ml per colony", "60 g", "one strip per 5 frames".
* **The number of colonies is frozen when a treatment is marked done.** Counting them when the
  record is printed would count the colonies that exist *then*: ten treated in August and three
  given away in October would read as seven, which is a false statement in a document an authority
  may ask to see.
* **It is a document to keep, not a claim of compliance.** The regulation allows an electronic
  record only where the data cannot be altered afterwards, which a document regenerated from
  editable rows is not — but it allows loose leaves. So HivePulse prints the sheet, dated, and the
  beekeeper keeps it. Nothing in the product says more, and nothing should start to.

A missing amount prints as a dash and the document says in its own line how many entries are
incomplete. A year with nothing treated still produces a PDF: "nothing was treated here in 2026"
is exactly what somebody may need to show.

The PDF is typeset with DM Sans, which lives in `backend/app/assets/fonts/` because ReportLab's
own fonts cannot draw `ą ę ż ś ń ź` — four languages would have looked perfect while Polish
quietly fell apart.

## Invoices (web only, #567)

A French invoicing area for beekeepers who sell to shops, markets, restaurants or a cooperative: **Dashboard →
Invoices**. The seller's details with logo and colours, customers, products (honey by container size, wax, swarms,
pollination), the invoice with a live preview, **credit notes**, and a PDF in **Factur-X** — the readable invoice
and the EN 16931 XML in one file. The reform makes this the format of an electronic invoice: since 1 September 2026
every French business must be able to *receive* one, and from 1 September 2027 the duty to *issue* them reaches small
businesses too.

- **Web only, on purpose.** An invoice is made at a desk, not in front of a hive. Like the admin area (#441) this is an
  explicit exception to "every change lands on all three clients"; the apps have no invoicing screen and nobody should
  add one without asking.
- **HivePulse produces the file; it does not send it.** It is not a *plateforme de dématérialisation partenaire*.
  The beekeeper uploads the PDF to their own approved platform or hands it to the accountant. The page says so.
- **Invoices are never changed or deleted** — a mistake is corrected by a credit note. One number sequence per
  seller, shared by invoices and credit notes (`FA-2026-0001`, credit notes `AV-…`). The seller chooses prefix,
  yearly or running count, digits and the first number; the format is fixed once the year has an invoice. The VAT
  rate is typed, limited to what BR-FR-16 accepts; a 0 % line needs a reason. Numbers follow the
  dates: nothing is dated before the last document of the count, or in the future. An invoice keeps the seller and
  the customer as they were on the day.
- **A ZIP backup** (every invoice and credit note as PDF and XML, plus the file the import reads) and an import of it.
  Deleting the account asks for a backup first, because the legal retention period (usually ten years in France) is
  the beekeeper's, not ours.
- **On for everybody** (`INVOICES_ENABLED`, default on). A legal review is not a condition for the public launch
  (decided on 2026-12-28, #567). The pages say that the issuer is responsible for the invoice; the terms and the privacy text already say that it is for France
  only, no tax or legal advice, no e-invoice delivery and no certified archive.
- Contract: "Invoicing" in `docs/api-contract.md`. Tests: `backend/tests/test_invoices.py` (including the schematron
  check of the XML) and `test_invoice_backup.py`. Help page: `invoicing`.

Decided on 2026-12-27 (#567): invoicing is free, not part of the supporter subscription.

## What the supporter subscription includes

Decided while the application had no users at all, because a quantity limit cannot be introduced
once people have crossed it (#478). €19.99 a year; the technical side is #17.

| Free, permanently | With a subscription |
|---|---|
| up to **10 colonies**, apiaries unlimited | unlimited |
| QR codes, scanning, offline inspections | the treatment record and yearly report (#477) |
| the beekeeping year, moves, reminders | **inviting** somebody to an apiary or a hive |
| the hornet tracker, in full | custom fields |
| statistics for the last 365 days | the whole history, and the regional health map |
| the raw data export | |

Where it is bought, and where it is managed:

| Feature | Where | W | I | A | Contract |
|---------|-------|:-:|:-:|:-:|----------|
| Buy the subscription | Website: Dashboard → Subscription. Apps: Settings → Supporter, and the Members gate | ✔ | ✔ | ✔ | Subscriptions |
| Restore a purchase made in a store | Bottom of the apps' paywall, in every state | — | ✔ | ✔ | Subscriptions |
| See the state, the period end and where to cancel | Same three places | ✔ | ✔ | ✔ | Subscriptions |
| Cancel | Whoever sold it: the website's link, the App Store, or Google Play | ✔ | ✔ | ✔ | Subscriptions |

Three rules hold the whole thing together, and they are enforced in `backend/app/limits.py`:

* **Reaching a limit never closes what already exists.** Not hidden, not read-only, not deleted —
  the only thing that stops is adding the eleventh colony. Somebody who was a supporter and is not
  any more keeps every colony they had. A paywall that locks away work already done is the one
  thing this kind of product does not survive, and it would be a poor thing to do to a record of
  living animals.
* **The person who invites pays; the guest does not.** A feature that needs two paying people
  sells to nobody. An apiary's custom fields go by its *owner's* subscription for the same reason.
* **Statistics are narrowed, not refused.** `preset=all` from a free account answers with a year.
  A page that says 403 teaches somebody the app is broken; one that shows less teaches them what
  the subscription is for.

**Collaborators are deliberately unlimited, and not priced per head.** A colony count measures how
serious *you* are; a collaborator count measures how many *other people* you bring in, and each of
those is a potential subscriber in their own right — charging per guest taxes exactly the thing that
grows the user base. There is no cost to recover either: a guest has no account of their own, they
sit on somebody else's apiary. Abuse is already closed from two sides: only a paying account can
invite at all, and `shares.py` allows 20 invitations an hour.

The second tier that does exist is **not "more collaborators" but the association or the commercial
operation** — a different customer who wants a shared holding, *one* invoice and an export for the
association's records. That is worth selling as its own product when the first one asks; a seat
counter would overcharge the hobbyist with a partner and undercharge the association. It can wait,
because unlike a quantity limit a *higher* tier takes nothing away from anyone and stays addable
later.

What is deliberately *not* behind it: the hornet tracker (reporting *Vespa velutina* helps
everybody, including people who will never pay), the beekeeping year (the content nobody else
has), QR codes and scanning (the moment the app makes sense), and the raw export of one's own
data (a position, not a feature — and in the EU a right). What is sold is the *document*, not the
data.

### Buying it

`/pricing` states the price publicly — what it costs, what each plan includes, what reaching the
free limit does *not* do, and where the terms, the refund policy and the privacy policy are. It is
linked from the top nav and the footer, which is what Paddle's domain review means by a pricing
page "clearly accessible via navigation". **Nothing on the website asks for a donation**, and that
is not a matter of taste: the page used to carry a "pay what you want" card with a Ko-fi and a
PayPal button, Paddle classified the domain as "Other/Donations" and refused the application to
take payments at all (#533). `__tests__/NoDonationRoutes.test.ts` fails if such a link returns.

`/dashboard/subscription` on the website shows the state, the renewal or expiry date, the colony
counter, what the subscription includes and where to cancel. **The Paddle checkout opens in that
page**, through `@revenuecat/purchases-js` (#541) — not on a hosted page at `pay.rev.cat`, which
Paddle can never approve, because it approves a checkout domain only if that domain carries the
seller's terms, privacy notice and refund policy, and that domain is not ours to put them on.
`hivepulse.multihead.de` carries all three on `/pricing`. The button quotes the price out of the
offering, in the customer's own currency, and the checkout speaks the account's language.

**It is sold on all three.** Both apps buy it through the RevenueCat SDK, which buys through
StoreKit 2 and Play Billing; the paywall is reached from **Settings → Supporter** and from the
Members gate, and `Restore purchase` sits on it in every state because Apple requires one and
because a new phone otherwise loses what somebody paid for. The backend needed no new endpoint for
any of it — the RevenueCat webhook already maps `APP_STORE` to `apple` and `PLAY_STORE` to
`google`, so `STORE_MANAGED` now describes rows that actually arrive. The five things both apps
must do are listed in `docs/api-contract.md` under "What the apps implement".

This closed the one real gap here: until #535 each app offered a "become a supporter" button that
opened `/contribute` in a browser. Apple's 3.1.3(b) allows unlocking content bought elsewhere only
where the same content is also an in-app purchase, 3.1.1 forbids steering out of the app, and since
that page stopped asking for money the button was a dead end as well.

**Neither app sells without a key.** The public SDK key is a build value from a secret
(`REVENUECAT_PUBLIC_KEY_IOS` / `REVENUECAT_PUBLIC_KEY_ANDROID`); without it the paywall says it
cannot be bought here, which is also what it says before the store products exist. Android stays on
`purchases:10.30.5`, the last release built against this project's Kotlin 2.0.21.

Whichever way it is bought, the entitlement is derived on the server and works on all three
clients — that part is built and is the reason the purchase route can change without touching
the clients.

A subscription sold by Apple or Google can only be cancelled there. The server says so
(`store_managed`), so the three clients do not each decide for themselves what they may offer.

Reaching the limit is answered with an amber notice and a way to the subscription page, never a red
error banner — it is an offer, not a fault. A client tells the two apart by the error **code**,
never by the sentence, which exists in five languages.

## Account

Sign in with e-mail, Apple or Google; English, German, French, Spanish and Polish; change password (not
for accounts made through Apple or Google); delete the account and all data (also revokes Apple access);
crash reports to an EU-region Sentry; guided tours.

**Send feedback** sits in Settings under Help on all three clients. On Android it opens the Play listing,
because feedback sent from there is what reaches the Play Console's testing feedback page; on the iPhone
and the website it opens a mail with the version and build already in the subject (`FeedbackMail.swift`).

**And the app asks, once (#546).** Three days after the first launch, a card on the apiary list — on the
empty screen as well as over a full list, because somebody who has named no colony in three days is the
most worth asking why — offers the same route and goes away for good on either button. The rule lives in
three places that must agree (`OnboardingStore.kt`, `OnboardingStore.swift`, `lib/feedbackPrompt.ts`) and
each holds it as a function of (first launch, now, already asked) so a test needs no device.

It exists because Google refused Play production access twice for "testers were not engaged" and no
gathered feedback, while every `closed-test` issue in the repository was from 7 or 8 October. Seven builds
went out inside the second window; what was missing was anybody saying anything, and the only way to say
it was the sixth of thirteen rows in Settings.

### Guided tours (#449)

**On the website a tour points at the real control and waits for the real click.** Nine of them:
`first-steps`, `qr-codes`, `offline`, `hornets`, `year`, `treatments`, `sharing`, `custom-fields`,
`moves`. They are data in `lib/tours.ts`, five languages each, and the whole coupling to the
interface is a `data-tour="<id>"` attribute on an actual element — which is also the first thing
that will rot, so `__tests__/Tours.test.ts` pins every anchor against the source.

The overlay (`components/GuidedTour.tsx`) draws **four dark rectangles around** the target rather
than one sheet with a hole: the control stays clickable, focusable and readable by a screen reader,
with no `pointer-events` trickery and no intercepting and replaying of the click. A step ends on
the real click, on a navigation (`advance: 'route'`), or on a small "next" for a step that only
explains something — and a tour made of nothing but those is the carousel again, which a test
forbids.

**Three things the engine owes the user:** never trap them (an anchor not found within 2.5 s says
so and offers to skip), always escapable (Escape, and a visible way out on every step), and
announce itself (`aria-live`, the target in the focus order).

**Every tour is reachable again**, which is the half the old carousel could not do: a small amber
`?` (`components/TourHint.tsx`) next to a feature's heading starts the one about it, and
**Settings → Guided tours** (`components/TourList.tsx`) lists all nine, marks what this browser has
seen without spending it, and takes you to the page a tour begins on before starting it. The
provider sits in the locale layout, not the dashboard's, because the hornet trap is a public page.

**The apps have the same nine**, with their own engines, because there is no DOM in Compose or
SwiftUI: the target reports its own position (`Modifier.tourAnchor` via `onGloballyPositioned` on
Android, `.tourAnchor` via an `anchorPreference` on the iPhone) and the overlay draws over the
rectangle it is handed. Android cuts the hole with one `Canvas` and `BlendMode.Clear`, the iPhone
with a `reverseMask`; neither needs the website's four rectangles, because a Compose node with no
pointer input and a SwiftUI view with `allowsHitTesting(false)` are not in the hit-test path at
all. `Tours.kt` and `Tours.swift` mirror `lib/tours.ts` line for line, and their strings are
generated from it, so the three cannot drift apart — ten steps are worded differently on a phone
because the phone has a different control there (a toolbar icon, the Scan tab), and that is the
only difference. `ToursTest` and `ToursTests` pin the anchors, the order and all five languages.

**The carousel is gone** from both: `GuidedTourScreen`, `GuidedTourView` and their tests. The
first sign-in now lands on the apiary list with `first-steps` running on top of it, pointing at
the button that ends "No apiaries yet". `OnboardingStore.finishedTours` holds the marks, which
are marks and not locks.

**On the phones the list is a screen of its own** (`TourListScreen.kt`, `TourListView.swift`),
reached by one row in Settings between help and diagnostics — the place `CLAUDE.md` gives the
tour in the settings order. It was a section inside Settings first, and nine rows with a sentence
each pushed reminders, region, export and the danger zone off the end of a phone. The website
keeps its list inline, because a desktop page has the room.

**A step that points at a row which opens another screen is `.navigates`**, and its anchor does
not watch for the tap: on a SwiftUI `NavigationLink` a `TapGesture` — simultaneous or not —
competes with the link's own and the navigation stops happening, which cost every test that opens
an apiary before CI caught it. Such a step ends when its control is gone, which is the same thing
the website's `advance: 'route'` does. Android clears an anchor when it leaves the composition,
so a vanished control cannot leave a lit rectangle behind.

## Navigation (the same on iPhone and Android)

Tabs: Apiaries, Scan, Hornets, Members, Settings. Apiary list toolbar: statistics, QR batches, map of
moves, beekeeping year. Every create action is the amber labelled button at the bottom right.
Settings: custom fields, profile, change password, reminders, region, export, admin, help and tour, release
notes, diagnostics, log out, danger zone. See `CLAUDE.md`.

**On an iPad it is the same navigation again** (#581): the same five tabs in the same order, the
amber create button at the bottom right, every screen where it is on the phone. iPadOS puts the
tabs along the top of the window rather than the bottom, which is Apple's placement and not a
layout of ours. The tabs stay on top; there is no sidebar there (`.sidebarAdaptable` was tried and
taken out: it pushed the centred group off by 56 pt and folded the toolbar icons into "More").

**Tablets and wide windows** (#659, #662, #672): the content of every screen is capped at 640 dp / pt
and centred (`ContentWidth.kt`, `ReadableWidth.swift`); the camera and the maps use the whole screen.
Android shows the five places in a rail on the left from 840 dp (`usesSideRail`), phones keep the
bottom bar. The apiary list shows the open apiary beside it (`ApiaryTwoPane` on Android from 840 dp,
`ApiarySplitView` on a wide iPad); an apiary deleted in the list leaves the pane (`paneSelectionGone`).
Tests: `ContentWidthTest`, `ApiaryTwoPaneTest`, `ApiaryTwoPaneScreenTest`, `ReadableWidthTests`,
`ApiarySplitViewTests`, `IPadLayoutUITests`.

## Wording

German: Bienenstand, Volk, Kontrolle, QR-Batch (Beutentyp for the type of hive). French: rucher, ruche,
visite. Spanish: colmenar, colmena, revisión. Use these in new strings on every surface.
