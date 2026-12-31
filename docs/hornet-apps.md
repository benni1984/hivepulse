# The Asian Hornet Tracker apps (standalone)

Two small apps, one per store, for people who keep no bees and want no account: the hornet tab of
HivePulse as an app of its own. **Not a second code base**: each is built from the same code HivePulse
shows in its Hornets tab (#661).

| | iPhone / iPad | Android |
|---|---|---|
| Shared code | `ios/Packages/HornetKit` (Swift package) | `android/hornetkit` (Gradle library) |
| App | target `HornetTracker`, `com.hivepulse.hornets` | module `:hornets`, `com.hivepulse.hornets` |
| Server | `APIBaseURL` (Debug: localhost, Release: `hivepulse.multihead.de`) | `BASE_URL` (Release: `hivepulse.multihead.de`) |
| Account / token | none | none |
| Tests | `ios/Packages/HornetKit/Tests`, `HornetTrackerUITests` | `android/hornetkit/src/test` |
| CI job | `iOS Hornet Tracker build & test` | `Android Hornet Tracker unit tests` |

Edit the screens once, in the shared code; both HivePulse and the standalone app change. What exists
twice because a library cannot see the app (endpoints on Android, amber, tour anchors, the backend date
parser) is pinned by `backend/tests/test_hornet_kit.py`.

## Names

The launcher name is the short label of the bottom tab, per language (CLAUDE.md, "The hornet tracker's
name"): Hornets, Hornissen, Frelons, Avispones, Szerszenie. The store title is the full name; Apple and
Google allow 30 characters:

| | Store title | Characters |
|---|---|---|
| en | Asian Hornet Tracker | 20 |
| de | Hornissen-Tracker | 17 |
| fr | Suivi du frelon asiatique | 25 |
| es | Rastreador de avispa asiática | 29 |
| pl | Tropiciel szerszenia | 20 (the full name is 33; this is a proposal, decide before submitting) |

## Reviewer notes (Apple guideline 4.3, "spam / duplicate apps")

HivePulse contains the same tracker, so Apple may read the second app as a duplicate. The honest
difference is the audience, and the notes say so:

> HivePulse is a tool for beekeepers (account, inspections, QR codes, subscription). The Asian Hornet
> Tracker is for everybody: farmers, gardeners, walkers. It needs no account, shows how to tell the
> Asian hornet from the protected European hornet, and lets anyone report a nest or a photo for
> authorities and beekeepers. It shares the backend and the code, not the audience or the purpose.

A photo report can be reported as objectionable (#661), which Apple requires for user-generated content.

## What is left for a person

Nothing here is done by a workflow yet.

1. **Apple:** register the App ID `com.hivepulse.hornets`, create the app in App Store Connect, answer
   the privacy questions (location while in use, linked to no account, photos the user uploads), age
   rating, review notes above. Signing: a profile for the new bundle id with the existing distribution
   certificate.
2. **Google:** create the app in Play Console with `com.hivepulse.hornets` (fixed for good), Data safety
   (approximate and precise location, photos, no account), content rating. A personal developer account
   needs the closed test again: 12 testers for 14 days **per app**.
3. **Pipelines (built, never run):** both are started by hand and publish nothing on a push. Before
   an upload both check that CI passed on the commit for that app (#766). There is no R8 smoke test
   for the tracker.
   - **iPhone:** Actions → "Hornet Tracker TestFlight" → version. Same six Apple secrets as
     `testflight.yml` (one account, one certificate, one API key); `fastlane sigh` creates the profile
     for `com.hivepulse.hornets`, so the App ID must exist first. Tags the commit `hornets-ios-v<version>`.
   - **Android:** Actions → "Hornet Tracker Android Release Bundle" → version, track. Reuses the upload
     keystore secrets of `android-release.yml`; the service account of `PLAY_SERVICE_ACCOUNT_JSON` has
     to be allowed to release this app (Play Console → Users and permissions). For the store listing
     ("Play Metadata") it needs, on this app: *view app information*, *release to testing tracks*,
     *manage store presence* and, while the app is a draft, *edit and delete draft apps* — without the
     last one the upload ends in `403 The caller does not have permission` (#873). **The first bundle of a
     new app has to be uploaded in the console by hand**: the API cannot create a first release. Notes
     come from `distribution/whatsnew-hornets/`, whose first line must read `Hornet Tracker <version>`.
     Tags `hornets-android-v<version>`.
   - Not exercised: no run of either has happened, because the apps do not exist in the stores yet.
     The tests (`test_hornets_release.py`) pin the names, triggers and tags; the first real run is
     the test of the rest. Start with track `none` on Android, which only builds.
4. **Texts and pictures:** store listing for five languages, screenshots (the tracker's tabs, per
   language, iPhone and iPad), What's New. The texts are in `docs/store-listing-hornets.md` (five languages, limits pinned by a test). Actions → "Play Metadata" or "App Store Metadata" with app `hornets` sends them with the pictures.
5. **Privacy page:** name the new apps and what they send (a catch, a nest or a photo with the position
   the person chose, nothing that identifies them).
