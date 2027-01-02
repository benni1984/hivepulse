# iOS (Swift / SwiftUI)

- Minimum deployment: iOS 17
- UI: SwiftUI
- QR scanning: `AVFoundation` / `DataScannerViewController`
- Networking: `URLSession` async/await
- Local persistence: auth tokens via `KeychainService`, plus the offline layer in `Storage/`:
  `OfflineStore` (SQLite via GRDB in Application Support, excluded from backups, readable after the
  first unlock) and `OfflineInspectionQueue` (an actor)

## Offline — IMPORTANT

At the apiary there is usually no signal, so the field path works without one:

- **Reads** (`ApiaryService`, `HiveService`, `InspectionService`, `TreatmentService`, `MoveService`)
  come from the local copy while it
  is current (`OfflineStore.isCurrent`: a sync filled it and this phone changed nothing since); the
  screens refresh it with `.reloadOnSync`. Otherwise they try the network first and fall back to
  `OfflineStore` **only** when `error.isOffline` — an HTTP 401/404/422 must keep surfacing, stale data
  must never hide a real answer.
- **The home summary** is the server's answer; without a connection `HomeFromCopy` works it out by the
  rules of `backend/app/routers/home.py`, held to the server by `home_cases.json`.
- **`InspectionService` is the offline-aware one**; `InspectionAPIService` talks to the API directly and
  is what the queue uses — routing the queue through `InspectionService` would put an entry back into it.
- **Recording an inspection** always goes through `OfflineInspectionQueue`: stored before the request,
  sent with the `client_id` the server deduplicates on (api-contract.md), removed only once confirmed.
  No error deletes a waiting entry (#868): a refusal (400/403/404/409/422) leaves it parked while the
  others go; only a refused *first* attempt is dropped, because the open form shows the reason. A queue
  file that cannot be read is never written over.
  The queue is flushed on launch and whenever the app becomes active (`scenePhase`); there is no
  background upload while the app is closed.
- Queued visits carry the id prefix `pending:` (`InspectionOut.isPending`), show "Waiting to upload" in
  the hive list, and cannot be opened or deleted.
- **One database per account** (`offline-<userId>.db`, #882), with the schema the Android app has.
  `OfflineStore.adopt`, called from `AuthViewModel.store(_:)` on every way in, switches to it:
  another account can read and upload nothing of this one's, and this one's queue is still there
  when it signs in again. The owner lives beside the databases, never in the keychain.
- **Sync** (`SyncService`, `GET /sync/snapshot`): after the upload on launch and on becoming active
  (not more than every five minutes), and on pull-to-refresh of the apiary list. It replaces every
  `cached_*` table in one transaction; the queue is not touched. A reading during which the app
  changed something (`WriteTracker`), or the account changed, is not applied. The cases in
  `HivePulseTests/Fixtures/sync_cases.json` are the Android app's `sync/cases.json`.
- The JSON files of earlier versions are imported when their owner's database is opened; the queue
  file goes only after its rows are stored. A database or queue file that cannot be decoded is moved
  aside, never deleted. Migrations only add.
- **Signing out** and deleting the account remove that account's database. With visits not uploaded
  yet, sign-out says how many and offers to upload them first. **A session that ends by itself
  removes nothing** (#467, #469): a queued inspection exists nowhere else. Nor does it sign anybody out
  of the app (#882): the tokens go, `KeychainService.sessionExpired` is set, requests that need a session
  fail as `.network(SessionExpiredError)` (offline to every cache and the queue), and the apiary list
  offers to sign in.
- A 401 from `/auth/refresh` means the session is over, not that a password was wrong. The call
  carries no `Authorization` header, so `decode` would read it as `invalidCredentials` and show the
  backend's sentence about tokens; `ensureTokenRefreshed` catches that, posts `.sessionExpired` and
  throws `.network(SessionExpiredError())`. Everything else — no connection, a 500 — leaves the session alone.
- Tests: `OfflineInspectionQueueTests`, `OfflineFallbackTests` (unit) and `OfflineInspectionUITests`
  (UI, launch argument `-mockApiaryOffline`: reads succeed, writes fail like a missing connection).
- Build: open `ios/HivePulse.xcodeproj` in Xcode (requires macOS)
- Run tests: Cmd+U in Xcode, or push to CI (see below)

## Design System

Same tokens as web/Android (`hivepulse-redesign/bundle.html`), defined in `HivePulse/Theme/`:

- `Theme.swift` — `Color.hpAmber` / `hpAmberDark` / `hpForest` / `hpStone50…900` / `hpGreen` / `hpRed`; `Font.dmSans(size, weight:, relativeTo:)`; `HivePulseAppearance.apply()` styles the navigation bar (stone-50, DM Sans titles) and tab bar (forest green, amber selection)
- `Components.swift` — `HivePulseLogo`, `HivePulseWordmark`, `HPPrimaryButtonStyle`, `HPStatPill`, `.hpCard()`, `.hpInputField()`, `.hpScreenBackground()`
- DM Sans lives in `Resources/Fonts` and is registered via `UIAppFonts` in `Info.plist` (`ThemeTests` checks this)
- Use the tokens instead of `.orange` / system greys; keep semantic status colours (mood, hornet status, linked) as they are
- Amber text/icons on light backgrounds use `hpAmberDark` for contrast; `hpAmber` is for fills and the wordmark

## TestFlight

`.github/workflows/testflight.yml` imports our own **Apple Distribution certificate** from secrets into a temporary keychain, fetches the App Store profile with `fastlane sigh`, archives the Release build with **manual** distribution signing and uploads it via `xcodebuild -exportArchive` (`destination: upload`, manual style).

- Do not switch the archive back to automatic signing: every fresh runner would create another "Created via API" development certificate (Apple caps the number per team) and it requires a registered device

- Why not cloud-managed distribution signing: the cloud signer writes the account holder name ("Benjamin Müller") into the designated requirement in a different Unicode form than the certificate, so the signature fails its own requirement and App Store Connect rejects it with **ITMS-90035**. The workflow now runs `codesign --verify --strict` on an exported IPA before uploading and fails early if the requirement is not satisfied
- Extra secrets: `IOS_DIST_CERT_P12_BASE64`, `IOS_DIST_CERT_P12_PASSWORD` (certificate valid for one year — renew by creating a new CSR/certificate and replacing both secrets)

- Do not archive unsigned (`CODE_SIGNING_ALLOWED=NO`) — the upload is then rejected as "Invalid Signature"
- App Store validation requires `UISupportedInterfaceOrientations` in `Info.plist` (checked by `AppBundleTests`) It runs on manual dispatch and on pushes to `main` that touch `ios/HivePulse/**` or `ios/project.yml`.

- Secrets: `APPLE_TEAM_ID`, `APP_STORE_CONNECT_KEY_ID`, `APP_STORE_CONNECT_ISSUER_ID`, `APP_STORE_CONNECT_API_KEY_P8` (full `.p8` contents; key role Admin). Without them the job logs a notice and succeeds without building
- Build number = `github.run_number` via `CURRENT_PROJECT_VERSION` (Info.plist `CFBundleVersion` is `$(CURRENT_PROJECT_VERSION)`); bump `CFBundleShortVersionString` for a new marketing version
- The App Store Connect app record (bundle ID `com.hivepulse.app`) must exist before the first upload

## Backend dates & appearance — IMPORTANT

- The backend sends naive UTC timestamps with microseconds (`"2026-09-13T13:18:13.734534"`, no `Z`). Always decode with `.hivePulseBackend` (`Network/BackendDateDecoding.swift`), never `.iso8601` — that broke login and all lists against production while mock-based tests passed. Mock JSON in `MockURLProtocol` uses the real backend shape; keep it that way (`BackendDateTests`)
- The app is light-only (`UIUserInterfaceStyle = Light`): the palette uses white cards/inputs, so Dark Mode system label colours made typed text invisible

## App icon & App Store metadata

- `Resources/Assets.xcassets/AppIcon.appiconset` holds a single opaque 1024×1024 PNG (HivePulse hex on stone-50, same as the Android launcher icon); `project.yml` sets `ASSETCATALOG_COMPILER_APPICON_NAME: AppIcon`. The PNG must not have an alpha channel or App Store Connect rejects the upload
- `Info.plist` declares `ITSAppUsesNonExemptEncryption = false` (HTTPS only) plus the camera/location usage texts — `AppBundleTests` guards all of these
- Custom glyphs without a fitting SF Symbol are drawn in code as template images (e.g. `Packages/HornetKit/Sources/HornetKit/HornetIcon.swift`, mirrored by Android's `ic_hornet.xml`)

## Design screenshots from CI

`ScreenshotUITests` is also what the **Update help page screenshots** workflow photographs for the App Store sets and the iPhone help images (`scripts/pick_ios_help_screenshots.py` maps the numbered names to `ios-<name>.png`). A screen added there must be added to that mapping, with the same name as its Android counterpart.

`HivePulseUITests/ScreenshotUITests` navigates the main screens with mock data and writes PNGs to `$SCREENSHOT_DIR`. The `ios` CI job sets it and uploads them as the **`ios-screenshots`** artifact — download with `gh run download <run-id> -n ios-screenshots` to review the UI without a Mac.

## CI

- Job: `ios` in `.github/workflows/ci.yml` — path-filtered, runs on `macos-latest`
- XcodeGen regenerates `.xcodeproj` from `ios/project.yml` on the runner
- `xcodebuild test` runs `HivePulseTests` + `HivePulseUITests` on an iPhone 16 simulator, falling back to the newest available plain iPhone simulator if iPhone 16 isn't on the runner image
- Results: `ios-test-results.xcresult` artifact

You can write test files on any OS and let CI run them — no local macOS needed.

## Mock Infrastructure for UI Tests

`ios/HivePulse/Testing/MockURLProtocol.swift` (`#if DEBUG` only):
- Intercepts all `URLSession` requests via `URLSessionConfiguration.protocolClasses`
- Handler sets: `authenticatedHandlers`, `apiaryWithHiveHandlers`, `unauthenticatedHandlers`

| Launch Arg | Effect |
|------------|--------|
| `-resetKeychain` | Clears tokens — app starts at Login |
| `-mockAuthenticated` | Clears keychain, sets fake token, empty-list mocks — starts at Apiaries |
| `-mockApiaryWithHive` | Same + returns one apiary with one hive |
| `-mockAuthenticatedSupporter` | Authenticated supporter; Members shows the community heatmap with two mock cells |
| `-mockQrBatch` | Authenticated + one QR batch (`b-1`) whose PDF can be downloaded |
| `-guidedTourSeen YES` / `NO` | Overrides the "guided tour already shown" flag for this launch (UserDefaults argument domain) |
| `-mockFeedbackDue` | Brings the feedback card forward (#546). Three days cannot be waited out in a simulator, and a date written into the UserDefaults argument domain never reached the app. It also clears the “already asked” flag at launch, because UserDefaults outlive a test and the order the class ran in would otherwise decide whether a card was there |
| `-mockSessionExpired` | Tokens the server has forgotten: every call 401s, including the refresh. The app must land on Login (`SessionExpiryUITests`) |
| `-mockServer` | Mock only, no token — starts at Login, auth calls return real-looking responses |
| `-mockCameraPreview` | Replaces the Scan tab's live camera with a flat colour, so the viewfinder and the instruction over it can be reached in the simulator (`DataScannerViewController` is unsupported there) |
| `-mockStoreOffers` | Replaces the store with `MockPurchaseService`, so the paywall shows a price. A simulator has no store account, so the real one can only ever reach "cannot be bought here" |
| `-mockStoreCancels` | With the above: the next purchase comes back cancelled — a dismissed sheet must show no error |
| `-mockStoreEmpty` | With the above: a configured store with no products, which is what a deployment looks like before the console work is finished |
| `-mockStoreHasPurchase` | With the above: a restore finds a subscription |

`-resetKeychain` can be combined with the mock arguments — the keychain is cleared first, then the mock token is set (most UI tests do this).

## Guided Tour

The tour points at the real control and waits for the real tap (#449). `TourHost` wraps
`MainTabView`, so a step can point at a tab as well as at anything inside a screen, and
`.tourAnchor(TourAnchors.x)` marks a target — it measures the view in window coordinates and
reports the rectangle to `TourController`, and observes the tap with a `simultaneousGesture`, so
the control underneath stays a control. The shade is drawn with `allowsHitTesting(false)` and a
`reverseMask`, which is why the lit button is still tappable.

**A measurement is reported to the controller, not published as a `PreferenceKey`.** The first
version used `anchorPreference`, and a preference only travels *up* the view it was set in: a
control in a sheet or in a navigation bar never reached the overlay, so the second step of the
first tour said “not on this screen” over a screen that plainly had it. Hence also
`.tourOverlay(inSheet: true)` on `ApiaryFormView` — a sheet is drawn above the root's overlay, so
it needs one of its own, which draws only what was measured inside it and never the “cannot find
it” card.

**The tab bar is UIKit's and cannot measure itself.** A `tabItem` label is not a live view, so the
slot of a tab is worked out from the real `UITabBar` in `TabBarLocator` — its width split evenly
by the five tabs. For the same reason a step pointing at a tab is `.tabSelected`: no gesture of
ours can see that tap, so `MainTabView` reports the selection.

**A tour started from Settings walks to the screen its step is on.** `TourAnchors.depth(of:)` says
how far down the apiaries tab a control lives (0 the list, 1 an apiary, 2 a hive); the three
screens say where they are with `.tourDepth(_:open:canOpen:busy:)`, and the one the beekeeper is
looking at either pops itself or pushes the first of what it holds. `busy` keeps it still while a
sheet of that screen is up, which would otherwise be pulled out from under it.

`Tours.swift` mirrors `lib/tours.ts` and Android's `Tours.kt`: same nine, same order, same words,
strings generated from the website's file. `ToursTests` pins the anchors, the order and all five
languages; `TourUITests` covers the overlay. The amber create button carries its anchor through
`hpFloatingButton(tourAnchor:)`, so all five call sites get it from one place.

**A step pointing at a row that pushes another screen is `.navigates`, and its anchor does not
watch for the tap.** A `TapGesture` on a `NavigationLink` — simultaneous or not — competes with
the link's own and the navigation stops happening; that cost every test which opens an apiary
before CI caught it. Such a step ends when the *next* step's control is measured on screen — the
link that was tapped pushed the screen that has it. Watching for the current control to disappear
was the earlier answer and the wrong one: a toolbar link's icon stays on screen after it has
pushed, so the step never ended.

**The caption card carries no identifier of its own.** One on the card's stack is not a container
element with that name: SwiftUI stamps it onto every child and overwrites `tourText` and
`tourStop`, so `app.otherElements["tourCard"]` finds nothing while the card is plainly on screen.
Tests ask for `tourText`, `tourNext` and `tourStop`. Same trap as an identifier on a stack hiding
its buttons.

After the first successful sign-in `AuthViewModel.showGuidedTour` now starts `first-steps` on the
apiary list instead of presenting a cover over it; `OnboardingStore.finishedTours` holds the marks
in the list in Settings (a mark, not a lock). That list is `TourListView`, pushed from one row
in Settings (`guidedToursLink`). **UI tests that sign in or register and expect the
apiary list must pass `-guidedTourSeen YES`** (see `RegisterUITests`).

## Pattern: Handler Order

Most-specific URL patterns must come first:
```swift
("hives/h-1/inspections", ...)  // before "hives/h-1"
("apiaries/a-1/hives",    ...)  // before "apiaries/a-1"
("apiaries/a-1",          ...)  // before "apiaries"
("apiaries",              ...)  // catch-all
```

## Unit Tests (HivePulseTests/)

AuthViewModelTests, YearRibbonTests, ApiaryViewModelTests, HiveViewModelTests, InspectionViewModelTests, AdminViewModelTests, HornetViewModelTests, HiveQRViewTests, QRBatchDetailViewModelTests, OverviewStatsViewModelTests, ForgotPasswordViewModelTests, ToursTests, CommunityHeatmapTests, FieldDefinitionsViewModelTests, SupporterViewModelTests, FeedbackPromptTests, HornetIconTests, AppBundleTests, ThemeTests, DTOTests, APIClientTests — all passing in CI.

## UI Tests (HivePulseUITests/)

LoginUITests, RegisterUITests, ApiaryListUITests, HiveDetailUITests, InspectionFormUITests, SettingsUITests, QRBatchListUITests, QRBatchDetailUITests, QRScanUITests, OverviewStatsUITests, ForgotPasswordUITests, TourUITests, FieldDefinitionsUITests, HornetUITests, MembersUITests, SupporterUITests, FeedbackPromptUITests, YearRibbonUITests, ScreenshotUITests — all passing in CI.

Screens: Login, Register, ApiaryList, ApiaryDetail, ApiaryForm, HiveDetail, HiveInitialize, HiveQR, InspectionForm, InspectionDetail, QRScanner, QRBatchList, QRBatchDetail, HiveStats, OverviewStats, ForgotPassword, GuidedTour, Members (community heatmap), FieldDefinitions (user scope from Settings, apiary scope from the apiary toolbar), Supporter (the paywall, from Settings and from the Members gate), Settings.

**The Scan tab opens the camera** — no entry page, no button, no sheet. It was all three until
#425; Android never had them, and at the hive the tab is itself the request to scan. What the page
used to say is drawn over the preview by `ScanViewfinder`, whose numbers are pinned against
Android's by `backend/tests/test_scan_screen_parity.py`.

**Entry points must match Android:** QR batches (`printer`, identifier `qrBatchesButton`) and the statistics overview (`chart.bar`) live in the **ApiaryList toolbar**, like Android's apiary list top bar — not in Settings. UI tests navigate via `app.buttons["qrBatchesButton"]`.

## The hornet tracker is a package (HornetKit)

The Hornets tab, its view model, service, wire types, `OneTimeLocator` and `HornetIcon` live in
`ios/Packages/HornetKit`, and two apps are built from it: HivePulse (its Hornets tab) and the
**Asian Hornet Tracker** (`com.hivepulse.hornets`, target `HornetTracker`, no account). Edit the
screens there, once. The package knows nothing of the app; the app hands in three things:

- `HornetEnvironment.client`, set in `HivePulseApp.init` to `HivePulseHornetClient`, so the tracker's
  requests keep going through the one `APIClient` (and the UI tests' mock session). The standalone app
  uses the package's own `HornetPublicClient`.
- `\.hornetAnchorApplier`, which points the guided tours at the trap controls.
- Strings: the package asks `NSLocalizedString` for the main bundle, and both apps ship the same
  `Localizable.strings` (the standalone target lists the HivePulse `.lproj` folders as resources).

A few values exist twice because a package cannot see the app (amber, tour anchor names, the backend
date parser); `backend/tests/test_hornet_kit.py` reads both sides and fails when they drift. The
package tests (`ios/Packages/HornetKit/Tests`) run in the `iOS Hornet Tracker build & test` job.
