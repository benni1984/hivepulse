# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

**HivePulse** — a beekeeping inspection + community app for iOS, Android, and web.
Beekeepers scan a QR code on a hive, log inspection data, and view stats over time.
The public site includes a live hornet tracker, community map, and news feed.

> **Note:** The repo was renamed from `apiscan` → `hivepulse`. Any old references to
> "ApiScan" in comments or strings are stale and should be updated to "HivePulse".

## Claude Code Plugins (project scope)

Plugins installed at project scope (`claude plugin list`). Install missing ones with `claude plugin install <name>@claude-plugins-official --scope project`.

| Plugin | Purpose |
|--------|---------|
| `vercel@claude-plugins-official` | Next.js / Vercel guidance — App Router, Turbopack, deploys, env, shadcn |
| `kotlin-lsp@claude-plugins-official` | Kotlin LSP for `android/` — completions, diagnostics |
| `swift-lsp@claude-plugins-official` | Swift LSP for `ios/` — completions, diagnostics |
| `frontend-design@claude-plugins-official` *(user)* | Design-quality UI guidance |
| `code-review@claude-plugins-official` *(user)* | `/code-review:code-review` skill |
| `code-simplifier@claude-plugins-official` *(user)* | Code simplification subagent |

## Repository Structure

```
hivepulse/
  backend/              Python (FastAPI) REST API — @backend/CLAUDE.md
  ios/                  Swift / SwiftUI iPhone app — @ios/CLAUDE.md
  android/              Kotlin / Jetpack Compose Android app — @android/CLAUDE.md
  app/                  Next.js 16 App Router — @app/CLAUDE.md
  web/                  style.css, landing.css — global styles for the Next.js app
  components/           Shared React components (Nav, Footer, DashboardShell, …)
  lib/                  API client (lib/api.ts), hooks, utilities
  messages/             next-intl locale files (en, de, fr, es, pl)
  e2e/staging/          Playwright end-to-end tests against staging
  hivepulse-redesign/   Design ground truth — bundle.html (self-contained Tailwind prototype)
  docs/                 API contract and architecture notes
  .github/workflows/    CI/CD: ci.yml, seed-staging.yml, generate-xcodeproj.yml
```

## Design System

Design ground truth: **`hivepulse-redesign/bundle.html`** — open in a browser to see the full spec across all six tabs (Brand & Icons, Dashboard, Nav, Landing, Auth, Hornets).

| Token | Value | Usage |
|-------|-------|-------|
| Amber | `#f59e0b` | Primary CTA, active states, "Pulse" wordmark |
| Amber dark | `#d97706` | Hover state for amber buttons |
| Forest green | `#0f2d1c` | Dashboard sidebar background |
| Stone 50 | `#fafaf9` | Page backgrounds |
| Font | DM Sans | All UI text |

**CSS namespaces:** `.dash-*` dashboard, `.hornets-*` hornet tracker, `.site-*` / `.nav-*` public nav, `auth-*` auth pages, `.survey-*` the beekeeping-year questionnaire.

**Logo:** Amber hex SVG (inline — no `<use>`). Top nav: icon + "Hive**Pulse**" wordmark. Sidebar: text-only "Hive**Pulse**" + "Hive Inspection Platform" tagline.

**Brand name:** Always **HivePulse** — one word, capital H and capital P. Never "Hive Pulse" (two words).

**Stat pills:** always use two-row layout — `.dash-stat-pill-header` (label + `.dash-stat-icon`) then big number.

**Before any new UI work** — open `hivepulse-redesign/bundle.html` in a browser and verify colours, spacing, and component patterns. Do not use ad-hoc colours; always use the palette tokens above. Component-specific rules are in `@app/CLAUDE.md` (web) and `@android/CLAUDE.md` (Android).

## Same navigation on Android and iOS — IMPORTANT

The two apps must look and behave alike: same places, same order, same wording. When one changes, change
the other in the same PR.

- **Bottom tabs, in this order:** Apiaries, Scan, Hornets, Members, Settings.
- **Apiary list toolbar, in this order:** statistics, QR batches, moves map, beekeeping year. Creating an apiary
  is the amber button at the bottom right, not a toolbar icon.
- **Apiary page toolbar:** move, share, treatments, custom fields, edit. **Hive page toolbar:** share, edit,
  QR code, statistics; move history and treatments are rows of the page.
- **The Scan tab opens the camera straight away** on both, with the viewfinder and the instruction
  drawn over the preview. No entry page and no button in between (#425).
- **Every "create" action is an amber button with a label at the bottom right** (Android
  `ExtendedFloatingActionButton`, iOS `.hpFloatingButton(...)`): new apiary, new hive, new inspection, new QR
  batch, new custom field. Never a plus in a toolbar.
- **Redeeming an invitation link sits opposite it, at the bottom left of the apiary list**, on the
  same line and floating over the content. It was the last row of the list on both until #553,
  which meant scrolling past every apiary to reach a rare recovery action and arriving in the few
  points between the create button and the bottom bar. Both ways of getting an apiary into the
  list belong on one line.
- **Settings order:** custom fields, **supporter**, **news** (Settings → News, with the unread count; #736), profile (email, name, language), change password, reminders, region, export, admin,
  help, feedback and tour, diagnostics, log out, danger zone. **Feedback** goes to the Play Store page on
  Android (the only route whose answers reach the Play Console's testing feedback page) and to a mail with
  the build in the subject on iPhone and web. **Supporter** sits that high on purpose: a store
  reviewer who cannot find the purchase rejects the build, and it is where somebody looks for what
  they pay for.

### The iPad is the same app, not a second one (#581)

**The iPhone app runs on the iPad, and runs the iPhone layout there.** `TARGETED_DEVICE_FAMILY`
is `1,2`, and that one number is the whole of it: the same five tabs in the same order, the amber
create button at the bottom right, every screen where it is on the phone, the same words. Nothing in the
app branches on size class, measures a `UIScreen` or fixes a width in points, which is why this was
a day's work and not a rebuild — keep it that way.

**A bigger screen is not a different navigation, so the rule above is not broken by it.** Same
places, same order, same wording on both apps, whatever the screen measures. What *would* break it
is a sidebar, a list and detail side by side, or a column that appears when the iPad is turned:
that is a layout of its own, and nobody has decided to have one. Do not add it without asking.

**iPadOS puts the tabs along the top, and that is not ours to move.** From iPadOS 18 a `TabView`'s
tabs float at the top of the window; Apple offers no supported way to ask for the bottom, and the
undocumented ways are not worth a release. Two things follow, and the iPad CI leg cost a round to
learn both: XCUITest reports **no `TabBar` element** on an iPad, so `app.tabBars` is empty and a
tab is `app.buttons["Apiaries"]` (the iPhone suite keeps its `tabBars` queries, because there the
bar is real); and `TabBarLocator` finds no `UITabBar` either, so the tour's spotlight falls back to
recognising the row by its shape — `looksLikeATabRow`, which is a pure function so it can be
tested against the simulator's real measurements without a window. Any text that says the tabs
are along the bottom is about the phone only.

**The centred tab row takes the navigation bar's middle, so toolbar icons go on both sides.**
What does not fit beside it, iPadOS folds behind a "More" button — and the menu it opens **is not
in the app's element tree**: a test taps it and then finds nothing, by identifier or by label,
with no menu in a snapshot ten seconds later. That is not only a test's problem: four of the eight
store screenshots are taken through buttons that were ending up there, so a 13" listing would have
been half a listing. `ToolbarSplit.splits(idiom:horizontalSizeClass:)` says when a screen puts its
first icons on `.topBarLeading` — a wide iPad only, never an iPhone in landscape, which reports a
regular width and keeps its bar at the bottom. Left to right the order is the one the house rule
fixes. Three screens do it (apiary list, apiary, hive), and
`test_the_toolbars_the_store_pictures_go_through_split_on_an_ipad` keeps a fourth from being added
without it.

**Android tablets and the iPad share one rule: the phone layout, centred (decided 2026-12-12).**
On a wide window the content of every screen is capped at 640 dp / 640 pt and centred
(`contentMaxWidth` in `ContentWidth.kt`, `.readableWidth()` in `ReadableWidth.swift`), so forms and lists
do not stretch. The same five places, in the same order, sit in a **rail on the left on Android from 840 dp
(`usesSideRail`); the iPad keeps its tab row along the top, centred**, and phones keep the bottom bar. A sidebar on the iPad (`.tabViewStyle(.sidebarAdaptable)`) was tried and taken out again: its toggle button sits at the start of the tab row, which pushed the centred group 56 pt off (`test_theFiveTabsAreACentredGroupAtTheTopOfTheWindow`) and folded the toolbar icons of the apiary list, apiary and hive into "More" (three `…ToolbarIsNotFoldedAway` tests), run `48996975668`.
**The apiary list shows the open apiary beside it** (`ApiaryTwoPane` on Android from 840 dp, `ApiarySplitView` on a wide iPad, same 360-wide list
column and the same "Choose an apiary" placeholder); a hive opens in the pane, everything past that full window as on a phone. No other screen
has a second column. The camera and the maps
(scan, hornets, admin map, moves overview) use the whole window. Keep the two numbers equal.

**What the iPad costs in the pipeline:** Apple keeps one screenshot set per device family and
refuses a version whose 13" slot is empty, so `ios-store-screenshots.yml` runs ten legs — five
languages times iPhone and iPad — and `app-store-metadata.yml` uploads both sets. `IPadLayoutUITests`
is the only class that runs on an iPad simulator in CI, and it checks the two things a device family
change actually breaks: the app coming up at all, and anything that was measured against a phone's
geometry (`TabBarLocator`, whose even split pointed at empty chrome on an iPad).

### Buying the subscription — in both apps, and nowhere else in them

Both apps sell the supporter subscription through the RevenueCat SDK, which buys through StoreKit 2
and Play Billing. The paywall is reached from **Settings → Supporter** and from the Members gate,
and those are the only two ways in; the gate used to open `/contribute` in a browser, which is both
the fastest store rejection there is and, since that page stopped asking for money, a dead end
(#535).

- **The server decides, always.** RevenueCat verifies the receipt and tells the backend by webhook;
  `is_supporter` is derived from the `subscriptions` table. The apps take money and then call
  `POST /subscriptions/sync` so the unlock does not wait for the webhook. No client ever verifies a
  purchase, and no new endpoint was needed for any of this.
- **The five things both apps must do** are listed in `docs/api-contract.md` under "What the apps
  implement": bind `logIn(user.id)` before offering anything, one entitlement and one offering,
  restore reachable without buying, sync after a purchase and a restore, and managing the
  subscription leaves the app. A difference here is a difference a reviewer sees.
- **Two things have to be true before a price appears:** `STORE_CHECKOUT_ENABLED` on the server,
  which reaches the apps on `GET /subscriptions/me`, and a public SDK key in the build
  (`REVENUECAT_PUBLIC_KEY_IOS` / `REVENUECAT_PUBLIC_KEY_ANDROID`, a build value from a secret the
  way the Sentry DSN is — this repository is public, so it is not written down in it). Both default
  to off, and **a server that cannot be reached counts as off**: silence reads as "unknown", and
  unknown is closed (#530). The switch is on the server and not in the build because changing a
  build value means shipping a new app through review, and the morning Apple approves the products
  is not a morning to start a release.
- **Android stays on `purchases:10.30.5`**, the last release built against Kotlin 2.0.21. 11.x is
  built against 2.2.21 and would not link, the same way `googleid` 1.2.x does not; moving to it is a
  Kotlin upgrade first.
- Nothing outside `PurchaseService.swift` / `PurchaseGateway.kt` imports RevenueCat, so the screens
  and their tests see our own `SupporterOffer` and `PurchaseOutcome` and run without a store.

### Offline is for the apps — decided, not a gap (#882)

**The website stays online on purpose** (decided 2026-12-31): at the hive it is the phone that
counts. The local database, the upload queue and everything else of offline support are Android
and iOS work, and "every change lands on all three clients" does not extend to them. Do not add a
service worker or a browser cache of the data without asking.

### The admin area is a desktop place — decided, not a gap

**Administration is web-only on purpose.** The review of regional year proposals
(`/dashboard/admin/year-proposals`) exists on the website and nowhere else, and that is the
decision (#441), not an oversight: it wants a map and a table side by side, and the apps are
complex enough without it. Both apps still *collect* the proposals through the questionnaire they
link to — only the approving happens at a desk.

So the "same navigation on Android and iOS" rule and the "every change lands on all three clients"
rule **do not** extend to admin screens. A new admin capability is web work, and the answer to
"why is this not in the apps" is this paragraph. The existing asymmetries stay as they are: the
apps have an admin statistics section the web does not, the web has a user list the iPhone does
not. Do not level them out without asking.

### Invoicing is a desk place too — decided, not a gap (#567)

**The invoicing area (`/dashboard/invoices`, `/invoicing/*`) is web-only on purpose**, for the same
reason as the admin area: an invoice is made at a desk, not with gloves on in front of a hive. The
apps have no invoicing screen, and "every change lands on all three clients" does not extend to it.
Do not add one without asking.

Two things about it that are easy to get wrong. **HivePulse is not a *plateforme de dématérialisation
partenaire*:** it produces the Factur-X file (PDF with the EN 16931 XML), it does not send it, and
that was said in the public announcement of 2026-11-27, so it has to stay true. And **it is on for
everybody** (`INVOICES_ENABLED`, default on), public launch included: the owner decided on 2026-12-28
that no legal review is a condition. The banner on the invoicing pages says that there is no tax or
legal advice and that the issuer is responsible; keep it.
Invoices are never changed or deleted; a mistake is a credit note.

## API Contract

Source of truth for all endpoints, shapes, and enums: `docs/api-contract.md`. Update it first before adding any endpoint.

## Domain Vocabulary

- **Hive** — single beehive, UUID, has QR code
- **Inspection** — one visit with logged data
- **Queen color** — SICAMM year cycle (see api-contract.md)
- **Brood frames** — 0–10
- **Varroa count** — mite count from sugar roll or alcohol wash
- **Hornet trap** — named physical trap, GPS location, 8-char access code
- **Trap catch** — daily hornet count (one per trap per day — upsert)

### The hornet tracker's name — decided, and checked (#435, #440)

The feature tracks *Vespa velutina*. The name it is given has to say so, because *Vespa
crabro* — the European hornet — is protected and must not be trapped, and a label reading
only "hornets" does not tell a beekeeper which one belongs in the trap.

Two registers, and only two:

| | Full name — page title, meta title, nav, help index, store listing | Short label — the app's bottom tab |
|---|---|---|
| en | Asian Hornet Tracker | Hornets |
| de | Hornissen-Tracker | Hornissen |
| fr | Suivi du frelon asiatique | Frelons |
| es | Rastreador de avispa asiática | Avispones |
| pl | Tropiciel szerszenia azjatyckiego | Szerszenie |

**Spanish, in particular:** the species is the **avispa asiática**, its genus for short
labels is **avispón**, and *Vespa crabro* is the **avispón europeo**. A bare `avispa` is a
common wasp and belongs only in the one help sentence that teaches the three apart. German
is the one full name that does not carry the species; it is at least consistent across all
three clients and the store, and changing it would move the German listing texts too.

`scripts/check_i18n.py` enforces all of this: `check_feature_name` (one name per language,
across web, Android and iPhone), `check_tab_labels` (the five bottom tabs read alike on both
apps — `check_app_wording` cannot see them, it skips anything under 12 characters) and the
Spanish `avispa` rule in `check_grammar`.

## Staging

- Staging URL: `apiscan-staging.vercel.app` (not `apiscan-two.vercel.app` — that domain is a stale alias still pointing at the *production* Vercel project, see #242)
- Production: `hivepulse.multihead.de` (CNAME → Vercel)
- Demo: `demo@apiscan.app` / `demo1234` (supporter)
- Admin: `admin@apiscan.app` / `admin1234` (admin + supporter)
- Store screenshots: `screenshots-{de,en,fr,es,pl}@apiscan.app` / `demo1234` — curated,
  non-public data in each listing language. Do not point tests at them; the E2E suite
  uses the demo account and leaves apiaries behind, which is why these exist.
- Seed: GitHub → Actions → "Seed Staging" → Run workflow

## Store review account — IMPORTANT

`review@multihead.de` on **production** is the account the store reviewers sign in with. Its
password is in the Play Console under App access, and nowhere in this repository — this repo
is public.

It is not created by any seed script and exists only because somebody made it by hand. If
the production database is ever rebuilt, it has to be recreated, or the next review is
rejected with "we could not sign in", which costs a full review round.

Google's reviewer asked for a password reset through it during the 1.0.0 (3) review, so if a
reviewer ever completed one, the password stored in the console is stale. Signing in with the
stored credentials is the only way to tell.

## Git & PR Workflow

Push branch → open PR immediately → merge once all CI checks are green **and the user has said so** (see "Merging to main and the Mac runners": one session's or one earlier "yes" is never the approval for another merge). **Never push directly to main** — branch protection is enforced; bypassing it skips required CI checks.

### Parallel sessions — one worktree each — IMPORTANT

Several Claude sessions (and the user) work in this repository at the same time, all started in
the same folder. They share **one checkout, one index and one stash list**, so what one session
does to the folder happens to all the others. On 2026-12-12 that cost an afternoon: two sessions
switched branches in the shared folder, a third's `git checkout -b` silently did nothing and its
files went onto somebody else's branch, and a `git stash pop` applied an entry that belonged to a
fourth piece of work. Nothing was lost, only because each of them looked before it acted.

- **The main folder (`C:\Users\bmuel\repos\hivepulse`) is not a place to work.** Do not
  `git checkout`/`git switch` there, do not commit there, do not leave edits there. Every session
  that changes files does it in its **own worktree**:
  `git worktree add <path> -b <branch> origin/main`, committing and pushing from there. Put it
  somewhere short (the scratchpad or `..\hivepulse-wt-<name>`): Windows refuses to delete a deep
  one with "Filename too long", and the leftovers are noise for the next session.
- **Never touch what you did not make.** Another session's uncommitted files, branches and stash
  entries are theirs. `git stash` is shared by every worktree, so read `git stash list` before a
  `pop`, give every stash you make a message (`git stash push -m "<session>: <what>"`), and never
  pop or drop one that is not yours. After any `checkout -b` or `worktree add`, read
  `git branch --show-current` before the first commit — a command that fails quietly leaves you
  on whatever branch was there.
- **One pull request, one purpose, and two sessions never write the same file.** Before starting,
  say (to the user, or by message to the live session) which files you will touch. Where two pull
  requests must touch one file, say so, and the one that merges second runs
  `gh pr update-branch` and reads the CI again.
- **Merge order follows dependency, then size.** A pull request built on another one merges after
  it. Merging needs the user's word every time; one session's merge is not another's approval.
- **Do not wait on CI in a blocking command.** The iOS job takes about 45 minutes and the shell
  gives up long before that, which cost one session two hours of silence. Check once, report what
  is there, and say how long is left. Auto-fix wakes the session on a red check.
- **Cost of a push.** Every push to a pull request starts the whole pipeline, and iOS is the
  expensive part (see "CI/CD Pipeline"). Gather the work, run what can run locally, and push
  once rather than after every edit.

### Session titles — IMPORTANT

Every session title starts with two brackets, **issues first, pull requests second**, then a short
topic, so the user can tell the sessions apart at a glance:

`[#786][#791] CI shared actions`

- The order never changes and neither bracket is left out. A missing number is `#---`:
  `[#786][#---]`, `[#---][#---]`.
- Several numbers are separated by commas: `[#786][#791,#794]`. Name the ones being worked on now,
  not every merged one, because the sidebar cuts long titles off.
- A session renames itself (`set_session_title` with `"self"`) when its work is known, and again when
  an issue or pull request is opened or the work moves to another one.

### Merging to main and the Mac runners — one lane — IMPORTANT

A merge to main starts the whole pipeline, and every iOS job, every screenshot, TestFlight, store and
Hornet workflow takes a macOS runner from the **same** pool, which is small and sometimes gives a job
none (see "CI/CD Pipeline"). Two sessions that each start something there at the same time double the
queue and strand each other's jobs; a merge in the middle of somebody's run changes what that run is
about. On 2026-12-15 a merge freeze had to be agreed by hand between sessions for exactly this. So the
rule is written down, and it is about **state, not about promises**:

- **GitHub is the lock, not a message.** Before a merge to main, before starting a macOS workflow by
  hand, and before re-running an iOS job, look:
  `gh run list --status in_progress --json workflowName,headBranch,databaseId` and the same with
  `--status queued`. A run of *Release*, of *Update help page screenshots*, of the iOS or Hornet store screenshots or
  of either TestFlight workflow, queued or in progress, means **wait**. The main `CI` run is not on
  that list: it follows the merge rules below (what it starts, and what the next merge waits for), so
  it does not block every merge for the 45 minutes its iOS jobs take. Another pull request's CI run
  does not block a merge either.
- **A CI run on main starts a Mac-runner run by itself.** *Update help page screenshots* is
  triggered by `workflow_run` when the whole `CI` workflow on main, iOS jobs included, has completed,
  and does its work after a success. Its concurrency group `screenshots` does **not** cancel: a
  merge during a capture queues the next run behind it. GitHub keeps one pending run per group, the
  newest, so a manual run that is still waiting can be replaced; start it again then. A merge is
  still the start of a Mac-runner run roughly an iOS job later. The run takes over what the open
  `chore/auto-screenshots` pull request already holds, so only what changed since is retaken.
- **One merge at a time, and a merge waits for the run it starts.** Merges go in the order they became
  ready. The next one goes in when the previous main run's `backend` and `web` jobs have passed — the
  two the deploy jobs wait for — or together with it in one combined merge (the Vercel limit says the
  same, see the batching rule). The iOS jobs do not hold the next merge, but the screenshot run that
  follows a green CI counts as a Mac-runner workflow under the first bullet.
- **Mac-runner workflows run one at a time.** Start a manual one only when nothing else is queued or
  running there, and put the run id in the report. A stranded iOS job (cancelled, 0 steps, empty
  runner) is restarted by `ios-runner-retry.yml` up to three times (`MAX_RETRIES`), and since #693
  all stranded jobs of one run together. While that workflow is queued or in progress for the run (it
  pauses ten minutes from the second retry on), nobody restarts by hand: the two would collide. A job
  that really failed may be restarted by whoever owns the run. Any further manual restart happens
  when the user says so, and then for the whole run at once —
  `gh run rerun <id> --failed`, never job by job: two single-job restarts in a row get a 403.
  Note that `--failed` also restarts jobs that really failed (a red Play job, say). That is intended
  here, and nobody should be surprised by it.
- **A freeze is called and lifted by the same session, in writing.** It names the run id that ends it
  and the pull request it protects, and goes to every live session. It is lifted when that run id has
  **no attempt queued or in progress** — a red attempt with a restart already under way is not the end
  — and the session says so. A freeze with no run id has no end, so it is not valid. Nobody merges
  while one is in force. The user can lift a freeze at any time; the session then says which run the
  merge would cancel or disturb, and does what the user decides.
- **The freeze is visible on GitHub, not only in messages.** Whoever calls it puts the label
  `merge-freeze` on the protected pull request and writes the run id that ends it into that pull
  request's description; lifting it is taking the label off. A session that never got the message,
  or started later, learns of it there.
- **A command that collides is answered before it is run.** When the user orders a merge, a restart or
  a workflow start that would collide with a running run, a freeze or the Mac queue, the session
  first says what the consequence is and makes a better proposal (wait for run N, merge together with
  PR M, restart the whole run). The decision stays with the user.
- **The queue is a label, the checker is an agent.** A session that considers its pull request ready
  puts the label `ready-to-merge` on it, with the evidence and the files it touches in the
  description, and takes the label off when it pushes again; `gh pr list --label ready-to-merge`
  is the queue and it is worked in the order the labels were set. Before any merge, manual macOS
  workflow start or restart, a session asks the `merge-gate` agent (`.claude/agents/merge-gate.md`).
  It is told to read GitHub with a short list of `gh` commands and to answer "go", "wait for run N"
  or "this cancels run N, better: ...". Its answer is a check, not a permission: the user's word is
  still needed, and the agent is told never to merge, restart or start anything. That is an
  instruction, not a restriction: it has the Bash tool, so nothing but its definition keeps it to
  those commands. A standing "master session" is not part of this; if collisions
  continue with the label and the agent in place, that is the next step.
- **Workflow files have one writer.** Whoever edits `.github/workflows/*` or a script a workflow calls
  says which file before starting (rule above), and that change merges only when no run of that
  workflow is queued or in progress. Path filters are not widened to make a job run more often.
- **The user's word is still needed for every merge** — this section orders merges and says what to
  check first; it neither grants a merge nor takes the decision away from the user.

**Bug reports.** A bug reported on one platform is checked on web, Android **and** iOS before it is fixed, and the fix says what was found on each. Every reported bug gets a GitHub issue in English with the label `closed-test` (the list can be shown to Google as the closed-test feedback), plus `bug` and `ios` / `android` / `web` / `backend`; the fix closes it (`Fixes #n`).

### A "fertig" names its evidence — IMPORTANT

**The expensive mistake in this project is not a bug. It is a false "done".** A wrong claim that
sounds right gets merged, and the cost is a CI round (40 minutes for iOS), two Vercel
deployments against the daily cap, or a store review round. Finding the mistake afterwards costs
more than the work did.

So every claim that something works carries the observation that proves it, in the PR and in the
report:

- **A fix:** the test that fails without it, and the words "I saw it fail". A test that passes
  either way proves nothing. `git stash push <the file>`, run, `git stash pop` takes a minute.
- **A pipeline change:** the run id or job name that went green *with the change on it* — not
  the one before, and not "it should work now".
- **Anything deployed:** the URL read back, or the endpoint's actual answer.
- **Anything in a console** (Paddle, Play, App Store, Vercel, RevenueCat): "done in the console"
  and "wirksam im Deployment" are two different claims. Say which one you checked.

Three claims from other sessions have been wrong in exactly this way, each plausible, each one
merge away from costing a round: #512 said it fixed the Playwright failure (the run on its own
commit was identically red), #513 said `Web build & test` already installed from the lockfile
(the deletion was in four places), and a session reported the screenshot workflow repaired while
all five iPad legs were still failing. **Read the log, not the summary of the log.** A green
check can also mean a path-gated job reported success without running anything.

## CI/CD Pipeline

**What runs when, with diagrams: `docs/ci.md`.** Change it with the workflow.

**Pull request:** tests only. There is no preview deployment — it cost a Vercel deployment
on every push, nobody ever opened it, and staging does the same job better with a stable
URL and its own database.

**A newer push cancels the older run of the same pull request** (`concurrency` in `ci.yml`). Before
that, every push left the previous run going, and the iOS job (about 45 minutes on a macOS runner)
was the one that piled up: three or four at once on 2026-12-12, reporting on code already
replaced. Only a `pull_request` run can be cancelled, and only by the same pull request; a push to
`main` and a manual dispatch each have a group of their own, so a deploy is never stopped half
way and no pending run is dropped. `ios-runner-retry.yml` skips a run whose commit is no longer
the branch head, because a superseded job that never got a runner looks exactly like the GitHub
failure below. `backend/tests/test_ci_superseded_runs.py` holds all of it. What it does not do is
make a push cheap: gather the work and push once.

**A red job on main stays owed.** The path filters see only the last push, so `scripts/owed_jobs.py`
also runs every component whose job went red on main and has not really passed since (a skip notice
does not count), and deploys again after a failed deploy. A job that stays red therefore runs on
every merge until it is fixed, iOS included. One gap remains: a job still running when the next
merge starts is not yet owed.

**Push to main**, in order:
1. **Quality gates** — TypeScript (through `next build`), ESLint, `npm test`, `pytest`, the
   app suites. The lint step is new as of #466: before it there was none, and the `lint`
   script had been a command Next 16 removed. It fails on errors only; its remaining
   warnings are a named backlog (#472), and `eslint.config.mjs` says of each rule why it
   is where it is.
2. **deploy-staging** — the separate `hivepulse-staging` project, which exists because the
   E2E suite registers accounts and writes data, and that must not touch production
3. **e2e-staging** — Playwright against `apiscan-staging.vercel.app`
4. **deploy-production** — only after the E2E gate passes

The deploy jobs wait on `backend` and `web` only; a red Android or iOS job no longer blocks
a website deploy, because it says nothing about the artifact being deployed. Read those
failures rather than relying on them to stop something.

**A cancelled iOS job with no recorded steps is a runner problem, not a test result.** `iOS build &
test` sometimes never gets a macOS runner: zero steps, no log (`BlobNotFound`), cancelled after
about 15 minutes. **Eight times** across the last hundred CI runs, on `main` and on branches.

**It is GitHub's, and it is now retried automatically (#603).** The signature is exact and ours
matches it every time: `cancelled`, **zero steps**, **empty `runner_name`**. In run `48332873157`
one of the two iOS jobs got a runner (`GitHub Actions 1000012573`, 12 steps) and the other got
none, in the same run and the same minute — so nothing in `ci.yml` explains it, and
`timeout-minutes: 75` and the concurrency groups never did. GitHub's hosted macOS pool terminates
a queued request that finds no machine after about fifteen minutes; its documentation names no
such limit, so that is observed behaviour and not a promise.

`ios-runner-retry.yml` starts exactly those jobs again, up to three times (`MAX_RETRIES`), with a
ten-minute pause (`RETRY_PAUSE_SECONDS`) from the second retry on. It demands all three marks
together, because a job that *ran* must stay red — run `46994530588` was cancelled **with** 16
steps after 28 minutes, and restarting that one would have hidden it. Only a fourth stranded attempt
is left red for a person, so a red `iOS build & test` before that is not the end: look for a running
*iOS runner retry* first. `backend/tests/test_ci_ios_runner_retry.py` holds both properties.

Do not read such a job as a red suite, and do not read the green checks around it as proof that
iOS was tested: the last time the real suite ran on `main` for `ios/` code is the one to quote
(`48035384272`, commit `00a7f57`, 2796 s).

**The testers get builds at night, the same way for both apps.** `nightly-upload.yml` starts
`android-release.yml` (Play closed test) and `testflight.yml` (TestFlight) only for an app that changed
since its last upload (`scripts/upload_due.py`, which reads the `play-alpha-*` and `ios-v*` tags). No
merge uploads a build by itself; either workflow can still be started by hand. The Hornet Tracker is
uploaded by hand on both.

**A merge does not repeat a Mac job its pull request already ran.** On a push to main, `changes`
runs `scripts/proven_in_pr.py`: when the squashed pull request's own CI run had `iOS build & test`
(or the Hornet job) really pass, and every path that job's filter looks at is byte-for-byte the
same in the pull request's head commit and in the merge, the job reports its skip notice. A pull
request that was behind main when it merged usually differs in `ios/` and is run again, which is
the safe side. An owed job (see above) and a manual run are never skipped by a proof, and anything
that cannot be established means "run". `backend/tests/test_ci_proven_in_pr.py` holds it.

**The two macOS jobs start only for what they are made of.** `ios` (HivePulse) names its own folders
(`HivePulse`, `HivePulseTests`, `HivePulseUITests`, `Packages`, the project) and not
`ios/HornetTracker/**`, so a change that touches only the Hornet Tracker runs the Hornet job alone. Neither
filter names `ci.yml` any more: `scripts/ci_mac_section_changed.py` compares the top of the file and the two
jobs with the base commit, so editing a Gradle step or a deploy no longer costs two hours of macOS. When it
cannot tell, the jobs run. A new folder under `ios/` has to be named in the `ios` filter or in `HORNET_ONLY`
of `backend/tests/test_ci_mac_filter.py`, which fails otherwise.

**Actions → CI → Run workflow** deploys whatever main currently is — needed because the
deploy jobs are gated on changed paths, so a fix that unblocks a deploy does not itself
trigger one.

## Build Order for New Features

1. Update `docs/api-contract.md`
2. Implement + test backend endpoint
3. Implement web consumer (Next.js)
4. Implement iOS consumer
5. Implement Android consumer
6. Commit each step separately

## Session Discipline

Work in one component per session. Do not mix backend, iOS, and Android in the same context window. State which component you're working on at the start.

## Testing Rules

- Backend: test in `backend/tests/`; run `pytest` from `backend/` before done
- Web: test in `__tests__/`; run `npm test` before done
- iOS: unit + UI tests for every new ViewModel method and significant flow
- Android: unit test every ViewModel + Repository; instrumented test for significant UI flows
- No PR is complete without tests for all new code. If impossible (e.g. pure CSS), state why.

## Translations — IMPORTANT

Five languages everywhere: **en, de, fr, es, pl** — web (`messages/*.json`), iOS
(`ios/HivePulse/Resources/*.lproj/Localizable.strings`), Android
(`android/app/src/main/res/values{,-de,-fr,-es,-pl}/strings.xml`) and backend error messages
(`backend/app/i18n.py`).

A missing translation never fails at runtime — it silently falls back to English. Before
finishing any user-facing change run:

```bash
python scripts/check_i18n.py
```

It checks key parity, empty values, placeholder mismatches ({name}, %1$s, %@), the
per-language help URL, hardcoded English in iOS/Android UI files, and backend messages.
CI runs it in the always-on **Translations** job; `TranslationCompletenessTest` (Android),
`MessagesCompleteness.test.ts` (web) and `test_i18n_completeness.py` (backend) cover the
same ground in the component suites.

Page titles and descriptions come from the `meta` namespace via `generateMetadata` — never
add a static English `metadata` export.

## Screenshots — they update themselves

Help-page screenshots (web, Android, iPhone) and the store sets (Play, App Store; four languages each)
are retaken **automatically** when the interface changes. Nobody has to remember.

- `scripts/check_screenshot_freshness.py` hashes the views, strings and styles each platform's pictures show
  and compares against `docs/screenshot-manifest.json`. The always-on **Screenshot freshness** CI job only
  reports; it never blocks a merge.
- **No merge starts an iPhone capture** (#819): it takes ten Mac runners. Actions → **Release** takes all
  pictures of the commit it releases and puts texts and pictures into both stores (`dry_run` first). Web and
  Android help images still follow every merge; iPhone help images follow a release.
- After every green CI on `main`, **Update help page screenshots** (`update-help-screenshots.yml`) asks
  `--list-stale` which of web, Android and iPhone went stale and retakes only those: Playwright against
  staging (`scripts/web-screenshots.mjs`), the emulator (`scripts/android-screenshots.py`), the simulator
  (`ScreenshotUITests`, via the App Store workflow; `scripts/pick_ios_help_screenshots.py` cuts the
  iPhone help images from the English set). It opens one PR (`chore/auto-screenshots`) with the new images
  and the updated manifest. Merge it; that is what clears the notice.
- The store sets are artifacts of that run (Actions → the run → `play-screenshots-*`,
  `app-store-screenshots-*`). **Both listings upload themselves:** Actions → "Play Metadata" or
  "App Store Metadata", "Which pictures to send" on `latest`, untick `dry_run`. Texts come from
  `docs/store-listing.md`, pictures from the screenshot run; nothing is typed into a console.
- Run it on demand: Actions → Update help page screenshots → platform `all` (or one platform).
- A help page references `android-<name>.png` and `<web name>.png`; the iPhone tab appears by itself when
  `ios-<name>.png` exists, and a picture that does not exist yet is left out, so a new screenshot can be
  referenced before the workflow has produced it.
- The scripts drive the real UI by its wording. Changing a label, an icon description or the order of the
  first screen can break a capture: `backend/tests/test_screenshot_scripts.py` and
  `test_screenshot_workflow.py` guard the wording and the wiring. New screens are captured best effort in
  the Android and web scripts, so one that cannot be reached does not cost the others.

## Shipping a feature — IMPORTANT

Besides the code and its tests, every user-visible feature gets: a line in `lib/releaseNotes.ts`
(`RELEASES`, and `FEATURES` when it is new — the page `/release-notes` and the apps' Settings → Release
notes show it), a help page or a new section in `app/[locale]/help/[slug]/content/` (5 languages), a News
entry (written in the editor under Dashboard → Admin → News, which needs no deployment, #614 —
an assistant brings it in the pull request as `docs/news-drafts/<date>-<change>.json` (format in the
README there), which is filed as an unpublished **draft** after the merge; `scripts/news_draft.py`
with `NEWS_DRAFT_TOKEN` still files one by hand. A person publishes it in the editor;
`lib/news.ts` only holds the older ones), and a row in `docs/features.md`. German is Bienenstand / Volk / Kontrolle /
QR-Batch, French rucher / ruche / visite, Spanish colmenar / colmena / revisión, Polish pasieka / rodzina pszczela / przegląd
(hive type: typ ula).

## Release readiness — IMPORTANT

A change is not done when the code works. It is done when a release could go out with it, on
**every platform at once** (web, Android, iOS, backend), so everything a release needs is made in
the same piece of work, not promised for later:

- **Texts, in all five languages (en, de, fr, es, pl):** the release-notes entry and News entry
  (see "Shipping a feature"), the help page, and the store texts that change with it —
  `docs/store-listing.md` for both stores (name, short description, description, subtitle,
  keywords, promotional text, What's New) and `distribution/whatsnew/whatsnew-<locale>` for Play
  (max 500 characters each).
- **Pictures:** the store screenshots of both stores are one set of eight screens, the same on
  Android and iPhone (`scripts/android-store-screenshots.py`, `ScreenshotUITests` and the pick in
  `ios-store-screenshots.yml`). The App Store takes that set twice, once for the 6.9" iPhone slot
  and once for the 13" iPad slot, in all five languages; both are required and both are taken by
  the same workflow. A new feature that belongs in the listing replaces the weakest
  of the eight; a screen that needs data gets it in the seed (`backend/scripts/seed_staging.py`,
  the `screenshots-<lang>` accounts) and, on iPhone, in the mock (`-mockStoreData`). Help-page
  screenshots follow automatically (see "Screenshots").
- **Documentation:** `docs/api-contract.md`, `docs/features.md`, and the setup docs when a
  workflow, secret or console step changes.
- **A new language** is all of the above at once: strings on all platforms, backend messages,
  help pages, store texts for both stores, release notes for Play, screenshot accounts and
  matrices of both screenshot workflows. The tests pin the lists (workflow matrices, seed
  accounts, parser locales), so a language added in one place fails in the other.
- **Both apps together:** whatever changes in Android changes in iOS in the same PR, and the
  other way round — features, wording, screens, tests, pipelines. If one of them cannot be done
  (no macOS, no emulator in the session), say so and leave it for CI, but still write it.
- **Say what is left for a person:** a console step (adding a language in Play Console / App
  Store Connect, uploading screenshots, editing a draft release) is named in the PR with the
  place to click, because no workflow does it.

## Implementation Status

All components complete across web, Android, and iOS. No open feature gaps.
