# CI/CD: what runs when

Everything the pipeline does, in one place. The workflows are in `.github/workflows/`, the steps they share in
`.github/actions/`, the decisions in `scripts/`. Rules for people and sessions who merge are in `CLAUDE.md`.
`backend/tests/test_ci_documentation.py` fails when a workflow is missing from this page.

## The whole picture

```mermaid
flowchart TD
    PR[Pull request] --> CI_PR[CI: tests of what changed]
    PR --> CHECK[PR checklist]
    PR -->|release-build files| SMOKE[Android release smoke test]
    CI_PR -->|merge| MAIN[CI on main]

    MAIN --> STAGE[Deploy staging]
    STAGE --> E2E[E2E tests against staging]
    E2E --> PROD[Deploy production]
    MAIN -->|news draft file| NEWS[News draft]
    MAIN -->|interface changed| SHOTS[Screenshots: web and Android]
    SHOTS --> IMGPR[Pull request with new pictures]

    NIGHT([01:17 UTC every night]) -->|app changed| NIGHTLY[Nightly upload]
    NIGHTLY --> PLAY[Android Release Bundle: closed test]
    NIGHTLY --> TF[TestFlight]

    HAND([By hand]) --> REL[Release]
    REL --> ALL[All pictures, iPhone and iPad included]
    ALL --> ASM[App Store Metadata]
    ALL --> PLM[Play Metadata]
    ALL --> IMGPR
    REL -->|rehearsal| TEXTS[Agent: draft the texts] --> TXTPR[Pull request with texts]
    REL -->|failed| WHY[Agent: say why] --> ISSUE

    MONTH([1st of the month]) --> FULL[CI: every test job]
    FULL -->|red| ISSUE[Issue]
```

## A pull request

`CI` runs the tests of the parts the pull request touches. A newer push cancels the older run of the same pull
request. Nothing is deployed.

```mermaid
flowchart LR
    C[Detect changed paths] --> B[Backend pytest]
    C --> W[Web build and test]
    C --> AU[Android unit]
    C --> AI[Android emulator]
    C --> AH[Android Hornet unit]
    C --> I1[iOS tests: iPhone 1]
    C --> I2[iOS tests: iPhone 2]
    C --> I3[iOS tests: iPad]
    I1 & I2 & I3 --> IOS[iOS build and test]
    C --> IH[iOS Hornet]
    T[Translations]
    S[Screenshot freshness: reports only]
```

- A part that did not change reports a skip notice and counts as passed. A green check therefore does not always
  mean something was tested.
- The macOS jobs start only for their own folders, the shared package, the project file and the actions they
  call. `scripts/ci_mac_section_changed.py` decides whether an edit of `ci.yml` concerns them.
- `iOS build & test` sums up the three parts; branch protection and the release gates wait for that name.
- The screenshot UI tests run in a pull request only when they are what changed.
- `ios-runner-retry.yml` starts a macOS job again when GitHub never gave it a machine (cancelled, no steps, no
  runner). A job that ran and failed stays red.

## A merge to main

1. `CI` runs again for what changed. A Mac job the pull request already proved on identical files is not repeated
   (`scripts/proven_in_pr.py`); a job that went red on main and has not passed since runs again
   (`scripts/owed_jobs.py`).
2. **Deploy staging → E2E against staging → deploy production**, when backend and web passed and something
   deployable changed. A red Android or iOS job does not block the website.
3. `news-draft.yml` files a new `docs/news-drafts/*.json` as an unpublished draft. A person publishes it.
4. **Screenshots** (`update-help-screenshots.yml`) retake what went stale: web and Android, plus the Play store set.
   New pictures arrive as one pull request. **A merge never photographs the iPhone**: that takes ten Mac runners.

A merge uploads no app.

## Every night: the testers

`nightly-upload.yml` looks, for each app, whether what ships changed since the last upload
(`scripts/upload_due.py`, which reads the tags the uploads leave).

| | Android | iPhone |
|---|---|---|
| Workflow | `android-release.yml` | `testflight.yml` |
| Goes to | Play closed test | TestFlight |
| Before the upload | CI green on the commit, R8 smoke test | version still open, CI green on the commit |
| Tags | `play-alpha-<code>`, `v<version>` | `ios-v<version>-<build>` |
| A failed night | opens an issue | opens an issue |

Both can also be started by hand. The workflow file names must not change: the run number is the build number,
and the stores refuse a number they have seen.

The **Asian Hornet Tracker** is uploaded by hand on both platforms: `android-hornets-release.yml` and
`hornets-testflight.yml`.

## A release

Actions → **Release** (`release.yml`), by hand, `dry_run` on by default.

1. Refuses a version Apple has closed or a commit CI has not passed.
2. Takes every picture of that commit: help pages (web, Android, iPhone, one pull request) and both store sets.
3. Sends texts and pictures of **this run** to the App Store and to Play.

It uploads no app and submits nothing for review: that stays a click in App Store Connect and the Play Console.

**Preparing the next release** is the same button with `new_version` filled in (e.g. `1.2.0`): it raises the version
in `Info.plist`, the Play release notes and the store listing, drafts the texts and opens them as one pull request.
No picture is taken and nothing is sent.

### The three agents

They run in this workflow and nowhere else, on the Claude token `CLAUDE_CODE_OAUTH_TOKEN`.

| Job | When | What it does |
|---|---|---|
| `texts`, then `texts-pr` | rehearsal (`dry_run`) | drafts release note, What's New and news in five languages as the pull request `chore/release-texts` |
| `review` | rehearsal (`dry_run`) | looks at the English pictures; a broken one goes into the issue "Pictures to check before the release" |
| `analysis` | a release failed | writes the cause into the issue "A release failed" |

None has a shell, network tools or a GitHub token, and all are confined to the checkout. The writing agent
runs on a runner that holds no other secret; only the four text paths leave it. The real release sends the
texts that are on main, so merge the drafts first. Prompts: `.github/agents/`.

Store texts on their own: **Play Metadata** and **App Store Metadata**, with `app` = `hivepulse` or `hornets`.
Texts come from `docs/store-listing.md` and `docs/store-listing-hornets.md`.

## On a schedule

| When (UTC) | Workflow | What it does |
|---|---|---|
| every night 01:17 | `nightly-upload.yml` | builds for the testers |
| 1st of the month 01:23 | `ci.yml` | every test job; an issue while one is red |
| Monday 06:23 | `expiry-watch.yml` | certificates, keys and tokens about to run out |
| Monday 07:41 | `play-listing-drift.yml` | Play Console against the listing in the repository |

Inspection reminders are sent by Vercel Cron (`vercel.json`); `send-reminders.yml` is the run by hand.

## Every workflow

| File | Started by | Purpose |
|---|---|---|
| `ci.yml` | pull request, push to main, monthly, hand | tests and website deploy |
| `pr-checklist.yml` | pull request | what the change still needs besides code |
| `android-release-smoke.yml` | pull request (release-build files), release, hand | the shrunk release build on an emulator |
| `android-release.yml` | night, hand | HivePulse bundle to Play |
| `android-hornets-release.yml` | hand | Hornet Tracker bundle to Play |
| `android-preview.yml` | hand | APK for sideloading |
| `testflight.yml` | night, hand | HivePulse to TestFlight |
| `hornets-testflight.yml` | hand | Hornet Tracker to TestFlight |
| `nightly-upload.yml` | night, hand | starts the two HivePulse uploads |
| `release.yml` | hand | pictures and store texts of a release |
| `update-help-screenshots.yml` | after CI on main, release, hand | help pictures, one pull request |
| `android-store-screenshots.yml` | screenshots run, hand | Play store pictures |
| `ios-store-screenshots.yml` | screenshots run, hand | App Store pictures, iPhone and iPad |
| `hornets-ios-store-screenshots.yml` | hand | App Store pictures of the Hornet Tracker |
| `hornets-android-store-screenshots.yml` | hand | Play pictures of the Hornet Tracker |
| `app-store-metadata.yml` | release, hand | App Store texts and pictures |
| `play-metadata.yml` | release, hand | Play texts, pictures, icon |
| `play-listing-drift.yml` | weekly, hand | reports differences, changes nothing |
| `play-credentials-check.yml` | hand | does the Play service account still work |
| `news-draft.yml` | push to main (drafts), hand | files a news draft |
| `ios-runner-retry.yml` | after the Mac workflows | restarts stranded macOS jobs |
| `expiry-watch.yml` | weekly, hand | expiring credentials |
| `generate-xcodeproj.yml` | hand | regenerates the Xcode project |
| `seed-staging.yml` | a merge that changes the seed script, hand | demo data on staging |
| `migrate-staging.yml` | hand | database migration on staging |
| `send-reminders.yml` | hand | inspection reminders now |
| `move-database.yml` | hand | move the production database to Frankfurt, or rehearse it (#849) |
| `backup-database.yml` | nightly, hand | encrypted backup of the production database; see `database-backup.md` (#889) |

## Shared steps

| Action | Used for |
|---|---|
| `setup-xcode-project` | Xcode, SDK check, Swift package cache, XcodeGen |
| `resolve-simulator`, `capture-store-screenshots`, `check-screenshot-sizes` | both iOS screenshot workflows |
| `ios-signing`, `ios-upload` | both TestFlight uploads |
| `setup-android-build`, `enable-kvm`, `android-system-image`, `run-android-emulator` | Android builds and emulators |
| `android-upload-key`, `publish-to-play` | both Android releases |
| `migrate-from-vercel-env` | database migration before a deploy |
