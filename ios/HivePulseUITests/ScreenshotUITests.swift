import XCTest

/// Captures the main screens with mock data so the design can be reviewed from CI without a Mac.
/// Each screenshot is attached to the result bundle and, when `SCREENSHOT_DIR` is set (CI passes
/// `TEST_RUNNER_SCREENSHOT_DIR`), also written there as a PNG and uploaded as the `ios-screenshots` artifact.
final class ScreenshotUITests: XCTestCase {

    override func setUp() {
        super.setUp()
        continueAfterFailure = true
    }

    func test_capture_login_and_register() {
        let app = launch(["-resetKeychain"])
        XCTAssertTrue(app.buttons[label("action.login")].waitForExistence(timeout: 10))
        snap("01-login", app)

        app.buttons[label("action.register")].tap()
        XCTAssertTrue(app.textFields[label("field.name")].waitForExistence(timeout: 10))
        snap("02-register", app)
    }

    func test_capture_apiary_list_detail_and_hive() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive"])
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 10))
        snap("03-apiaries", app)

        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].waitForExistence(timeout: 10))
        snap("04-apiary-detail", app)
    }

    /// One hive, with the card for its last visit at the top (#656) — the second picture of the
    /// listing. It has its own launch because the visits come from `-mockStoreData`, which would
    /// put treatments and moves into the screens photographed above.
    func test_capture_hive_detail_with_the_last_visit() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive", "-mockStoreData"])
        XCTAssertTrue(app.staticTexts[store("Meadow")].waitForExistence(timeout: 10))
        app.staticTexts[store("Meadow")].tap()
        XCTAssertTrue(app.staticTexts[store("Hive Alpha")].waitForExistence(timeout: 10))
        app.staticTexts[store("Hive Alpha")].tap()
        XCTAssertTrue(app.navigationBars[store("Hive Alpha")].waitForExistence(timeout: 10))
        // The picture is of this card, so a hive page without it is not worth keeping.
        XCTAssertTrue(app.staticTexts[label("lastVisit.title")].waitForExistence(timeout: 10),
                      "the hive page shows no last visit: \(app.debugDescription)")
        snap("05-hive-detail", app)
    }

    func test_capture_empty_apiaries_settings_and_members_gate() {
        let app = launch(["-resetKeychain", "-mockAuthenticated"])
        XCTAssertTrue(app.navigationBars[label("tab.apiaries")].waitForExistence(timeout: 10))
        snap("06-apiaries-empty", app)

        // QR batches now live in the apiary list toolbar
        app.barButton("qrBatchesButton", label: label("screen.qrBatches")).tap()
        XCTAssertTrue(app.navigationBars[label("screen.qrBatches")].waitForExistence(timeout: 10))
        snap("08-qr-batches", app)
        // On an iPhone the bar has its back button. On a wide iPad the list is the sidebar of a
        // split view (#662) and XCUITest finds no button inside this bar (run 49161457426), so the
        // way out is the next tab, which is what the rest of the test does anyway.
        let qrBar = app.navigationBars[label("screen.qrBatches")]
        if qrBar.buttons.firstMatch.exists { qrBar.buttons.firstMatch.tap() }

        app.tabButton(label("tab.settings")).tap()
        XCTAssertTrue(app.buttons[label("action.saveProfile")].waitForExistence(timeout: 10))
        snap("07-settings", app)

        app.tabButton(label("tab.members")).tap()
        XCTAssertTrue(app.staticTexts[label("members.gate.title")].waitForExistence(timeout: 10))
        snap("09-members-gate", app)
    }

    func test_capture_members_supporter() {
        let app = launch(["-resetKeychain", "-mockAuthenticatedSupporter"])
        XCTAssertTrue(app.tabButton(label("tab.members")).waitForExistence(timeout: 10))
        app.tabButton(label("tab.members")).tap()
        sleep(2)
        snap("10-members-supporter", app)
    }

    func test_capture_qr_batch_pdf() {
        let app = launch(["-resetKeychain", "-mockQrBatch"])
        XCTAssertTrue(app.navigationBars[label("tab.apiaries")].waitForExistence(timeout: 10))
        app.barButton("qrBatchesButton", label: label("screen.qrBatches")).tap()
        XCTAssertTrue(app.navigationBars[label("screen.qrBatches")].waitForExistence(timeout: 10))
        let row = app.collectionViews.cells.firstMatch
        XCTAssertTrue(row.waitForExistence(timeout: 10))
        row.tap()
        XCTAssertTrue(app.buttons["downloadPdfButton"].waitForExistence(timeout: 10))
        snap("11-qr-batch-detail", app)

        app.buttons["downloadPdfButton"].tap()
        sleep(3)
        snap("12-qr-batch-pdf-preview", app)
    }

    /// The tour is no longer six pages of its own; it is an overlay on the real screen (#449).
    /// So the two pictures are the list of tours in Settings and one tour running on the apiary
    /// list, pointing at the amber button.
    func test_capture_guided_tour() {
        let app = launch(["-resetKeychain", "-mockAuthenticated", "-guidedTourSeen", "YES"])
        XCTAssertTrue(app.tabButton(label("tab.settings")).waitForExistence(timeout: 10))
        app.tabButton(label("tab.settings")).tap()
        let link = app.buttons["guidedToursLink"]
        for _ in 0..<8 where !link.exists { app.swipeUp(velocity: .slow) }
        XCTAssertTrue(link.waitForExistence(timeout: 10),
                      "no way into the tours from Settings\n\(app.debugDescription)")
        link.tap()

        let start = app.buttons["startTour-first-steps"]
        XCTAssertTrue(start.waitForExistence(timeout: 10),
                      "the tour list did not open\n\(app.debugDescription)")
        snap("13-guided-tour-welcome", app)

        start.tap()
        XCTAssertTrue(app.staticTexts["tourText"].waitForExistence(timeout: 10),
                      "the tour did not start\n\(app.debugDescription)")
        sleep(1)
        snap("14-guided-tour-qr", app)
    }

    func test_capture_home_screen_icon() {
        let app = launch(["-resetKeychain"])
        XCTAssertTrue(app.buttons[label("action.login")].waitForExistence(timeout: 10))
        XCUIDevice.shared.press(.home)
        sleep(2)
        snap("15-home-screen-icon", app)
    }

    /// The inspection form, the hive edit sheet and the apiary edit sheet were never captured,
    /// so the help pages had no picture of how an inspection is logged or how an apiary is
    /// put on the public map.
    func test_capture_inspection_form_and_edit_sheets() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive", "-mockStoreData"])
        XCTAssertTrue(app.staticTexts[store("Meadow")].waitForExistence(timeout: 10))

        app.staticTexts[store("Meadow")].tap()
        XCTAssertTrue(app.staticTexts[store("Hive Alpha")].waitForExistence(timeout: 10))

        // Apiary edit sheet — holds the public-map toggle
        app.barButton("editApiaryButton", label: label("action.editApiary")).tap()
        XCTAssertTrue(app.switches["apiaryPublicToggle"].waitForExistence(timeout: 10))
        snap("16-apiary-edit", app)
        app.buttons[label("action.cancel")].tap()

        app.staticTexts[store("Hive Alpha")].tap()
        XCTAssertTrue(app.navigationBars[store("Hive Alpha")].waitForExistence(timeout: 10))

        // Hive edit sheet
        app.barButton("editHiveButton", label: label("screen.editHive")).tap()
        XCTAssertTrue(app.textFields["hiveEditName"].waitForExistence(timeout: 10))
        snap("17-hive-edit", app)
        app.buttons[label("action.cancel")].tap()

        // Inspection form: top, then the frame buttons further down
        XCTAssertTrue(app.buttons[label("action.newInspection")].waitForExistence(timeout: 10))
        app.buttons[label("action.newInspection")].tap()
        XCTAssertTrue(app.navigationBars[label("action.newInspection")].waitForExistence(timeout: 10))
        snap("18-inspection-form", app)

        // Bring the frame grid to the top of the form. The buttons are on screen from the start,
        // so "scroll until visible" never scrolled and this picture was a copy of the one above.
        // The distance comes from the elements: a phone's form and an iPad's sheet differ.
        let zero = app.buttons["broodFrames0"]
        XCTAssertTrue(zero.waitForExistence(timeout: 10), "no frame buttons on the form")
        let before = zero.frame.minY
        let distance = before - app.navigationBars[label("action.newInspection")].frame.maxY - 40
        let start = zero.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        start.press(forDuration: 0.05,
                    thenDragTo: start.withOffset(CGVector(dx: 0, dy: -distance)),
                    withVelocity: .slow,
                    thenHoldForDuration: 0.5)
        XCTAssertLessThan(zero.frame.minY, before - 100,
                          "the form did not scroll\n\(app.debugDescription)")
        snap("19-inspection-frames", app)
    }

    // MARK: - Core functionality, for the store listing

    /// Recording a visit without a signal, and seeing it marked as waiting. The single
    /// strongest argument for the app, and it was missing from the captures.
    func test_capture_offline_pending() {
        let app = launch(["-resetKeychain", "-mockApiaryOffline"])
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 10))
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].waitForExistence(timeout: 10))
        app.staticTexts["Hive Alpha"].tap()

        XCTAssertTrue(app.buttons[label("action.newInspection")].waitForExistence(timeout: 10))
        app.buttons[label("action.newInspection")].tap()
        XCTAssertTrue(app.navigationBars[label("action.newInspection")].waitForExistence(timeout: 10))
        app.navigationBars.buttons[label("action.save")].tap()

        let badge = app.staticTexts[label("offline.pendingUpload")]
        XCTAssertTrue(badge.waitForExistence(timeout: 10), "the pending marker never appeared")
        snap("20-offline-pending", app)
    }

    /// What the logbook is for: the season of one colony as a curve.
    func test_capture_hive_statistics() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive"])
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 10))
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].waitForExistence(timeout: 10))
        app.staticTexts["Hive Alpha"].tap()

        let stats = app.barButton("hiveStatsButton", label: label("screen.hiveStats"))
        XCTAssertTrue(stats.waitForExistence(timeout: 10))
        stats.tap()
        // The sheet needs a moment to draw its chart before it is worth photographing.
        Thread.sleep(forTimeInterval: 1.5)
        snap("21-hive-stats", app)
    }

    /// The hornet tracker, which is the reason many beekeepers hear about this at all.
    func test_capture_hornet_tracker() {
        let app = launch(["-resetKeychain", "-mockAuthenticated"])
        let hornets = app.tabButton(label("tab.hornets"))
        XCTAssertTrue(hornets.waitForExistence(timeout: 10))
        hornets.tap()
        Thread.sleep(forTimeInterval: 1.5)
        snap("22-hornets", app)
    }

    /// What the apiary list shows first: the day at a glance.
    func test_capture_home_summary() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive", "-mockHomeSummary", "-mockStoreData"])
        XCTAssertTrue(app.staticTexts[label("home.nextInspection")].waitForExistence(timeout: 10))
        // Side by side, the right column is an empty "Choose an apiary" until one is picked, and
        // this is the first picture of the listing.
        if UIDevice.current.userInterfaceIdiom == .pad {
            let row = app.buttons.matching(NSPredicate(format: "label CONTAINS %@",
                                                       "1 \(label("label.hive"))")).firstMatch
            XCTAssertTrue(row.waitForExistence(timeout: 10), app.debugDescription)
            row.tap()
        }
        Thread.sleep(forTimeInterval: 1.0)
        snap("23-home-summary", app)
    }

    /// The pages behind the newer tools of a hive: planned treatments, where it has stood, working together.
    func test_capture_treatments_moves_and_sharing() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive", "-mockNewTools"])
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 10))
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].waitForExistence(timeout: 10))
        app.staticTexts["Hive Alpha"].tap()

        let treatments = app.buttons["hiveTreatmentsLink"]
        XCTAssertTrue(treatments.waitForExistence(timeout: 10))
        treatments.tap()
        Thread.sleep(forTimeInterval: 1.5)
        snap("24-treatments", app)
        app.navigationBars.buttons.element(boundBy: 0).tap()

        let moves = app.buttons["hiveMovesLink"]
        XCTAssertTrue(moves.waitForExistence(timeout: 10))
        moves.tap()
        Thread.sleep(forTimeInterval: 1.5)
        snap("25-moves", app)
        app.navigationBars.buttons.element(boundBy: 0).tap()

        let share = app.barButton("shareHiveButton", label: label("sharing.title"))
        XCTAssertTrue(share.waitForExistence(timeout: 10))
        share.tap()
        Thread.sleep(forTimeInterval: 1.5)
        snap("26-sharing", app)
    }

    /// The beekeeper's year: what to do when, moved to the beekeeper's place.
    func test_capture_beekeeping_year() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive", "-mockNewTools", "-mockStoreData"])
        let button = app.barButton("beekeepingYearButton", label: label("calendar.title"))
        XCTAssertTrue(button.waitForExistence(timeout: 10))
        button.tap()
        // The list loads, lays itself out and scrolls itself to today a moment after it opens.
        Thread.sleep(forTimeInterval: 3.0)
        snap("27-beekeeping-year", app)
    }

    /// The Scan tab, which since #425 is the camera with the viewfinder over it.
    ///
    /// `-mockCameraPreview` stands in for the live preview, which the simulator cannot give us.
    /// What the help page is showing is the frame and the sentence, and those are the real views.
    func test_capture_qr_scan() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive",
                          "-guidedTourSeen", "YES", "-mockCameraPreview"])
        XCTAssertTrue(app.navigationBars.element.waitForExistence(timeout: 10))
        app.tabButton(label("tab.scan")).tap()
        XCTAssertTrue(app.staticTexts["scanInstruction"].waitForExistence(timeout: 5))
        snap("28-qr-scan", app)
    }

    // MARK: - The listing's own pictures
    //
    // The store listing shows the tools that came with the home summary, with something in them: the
    // other captures above use the empty pages the help texts describe. These ride on -mockStoreData.

    /// Where the hives went: the map of moves with three journeys.
    func test_capture_store_moves_map() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive", "-mockNewTools", "-mockStoreData"])
        let button = app.barButton("movesOverviewButton", label: label("moves.overviewTitle"))
        XCTAssertTrue(button.waitForExistence(timeout: 10))
        button.tap()
        // The map tiles come from Apple's servers and draw after the screen does.
        Thread.sleep(forTimeInterval: mapTileWait)
        snap("28-moves-map", app)
    }

    /// What is planned for the hives: two treatments to do and one done.
    func test_capture_store_treatments() {
        let app = launch(["-resetKeychain", "-mockApiaryWithHive", "-mockNewTools", "-mockStoreData"])
        XCTAssertTrue(app.staticTexts[store("Meadow")].waitForExistence(timeout: 10))
        app.staticTexts[store("Meadow")].tap()
        XCTAssertTrue(app.staticTexts[store("Hive Alpha")].waitForExistence(timeout: 10))
        app.staticTexts[store("Hive Alpha")].tap()

        let treatments = app.buttons["hiveTreatmentsLink"]
        XCTAssertTrue(treatments.waitForExistence(timeout: 10))
        treatments.tap()
        Thread.sleep(forTimeInterval: 2.0)
        snap("29-treatments-planned", app)
    }

    /// How the region is doing: the health map with its soft patches, brought into view.
    func test_capture_store_health_map() {
        let app = launch(["-resetKeychain", "-mockAuthenticatedSupporter"])
        XCTAssertTrue(app.tabButton(label("tab.members")).waitForExistence(timeout: 10))
        app.tabButton(label("tab.members")).tap()
        let map = app.descendants(matching: .any)["communityHeatmapMap"]
        XCTAssertTrue(map.waitForExistence(timeout: 10))
        // The map sits under the community figures.
        for _ in 0..<5 where !map.isHittable { app.swipeUp() }
        // Tiles, and the patches drawn over them.
        Thread.sleep(forTimeInterval: mapTileWait)
        snap("30-health-map", app)
    }

    /// The paywall, which Apple wants a picture of for the subscription product itself.
    ///
    /// A missing one rejects the *product*, not the app, which is a confusing place to lose a
    /// day. It lived nowhere until #17: `test_capture_members_supporter` photographs the health
    /// map a supporter already has, not the screen where the subscription is bought.
    ///
    /// `-mockStoreOffers` stands in for the till, the way `-mockCameraPreview` stands in for the
    /// camera. A simulator has no store account, so the real service can only ever reach "cannot
    /// be bought here" — and a screenshot of *that* is worse than none, because a reviewer reads
    /// it as "the purchase does not work".
    func test_capture_supporter_paywall() {
        let app = launch(["-resetKeychain", "-mockAuthenticated", "-mockStoreOffers"])
        XCTAssertTrue(app.tabButton(label("tab.settings")).waitForExistence(timeout: 10),
                      app.debugDescription)
        app.tabButton(label("tab.settings")).tap()

        // Settings is a long screen and the supporter row sits high in it on purpose: a reviewer
        // who cannot find the purchase rejects the build.
        let row = app.buttons["settingsSupporter"]
        XCTAssertTrue(row.waitForExistence(timeout: 10), app.debugDescription)
        row.tap()

        // Wait for the price, not for the screen. The offer arrives from the store
        // asynchronously, and a shot taken before it shows a paywall with nothing to buy.
        let buy = app.buttons["supporterBuy_$rc_annual"]
        XCTAssertTrue(buy.waitForExistence(timeout: 15), app.debugDescription)
        snap("31-supporter-paywall", app)
    }

    // MARK: - Helpers

    /// The language this run captures, from SCREENSHOT_LANG; English when unset.
    private var language: String {
        // The workflow passes TEST_RUNNER_SCREENSHOT_LANG; xcodebuild strips that prefix
        // before handing it to this process, and anything without it never arrives at all.
        let value = ProcessInfo.processInfo.environment["SCREENSHOT_LANG"] ?? "en"
        guard ["en", "de", "fr", "es", "pl"].contains(value) else {
            XCTFail("SCREENSHOT_LANG=\(value) is not one of the five store languages")
            return "en"
        }
        return value
    }

    /// The app's own translation for `key`, in the language being captured.
    ///
    /// Looking elements up by their English label only works while the app is in English, so
    /// a German run found nothing. A UI test runs in its own process and cannot read the app
    /// bundle, so the same .lproj folders are built into the test bundle (see project.yml).
    private func label(_ key: String) -> String {
        guard let path = Bundle(for: Self.self).path(forResource: language, ofType: "lproj"),
              let bundle = Bundle(path: path) else {
            XCTFail("\(language).lproj is missing from the test bundle")
            return key
        }
        let value = bundle.localizedString(forKey: key, value: "@@missing@@", table: nil)
        XCTAssertNotEqual(value, "@@missing@@", "\(key) is not translated in \(language)")
        return value
    }

    private var mapTileWait: TimeInterval {
        UIDevice.current.userInterfaceIdiom == .pad ? 12.0 : 6.0
    }

    /// A name from the sample data as the app shows it under `-mockStoreData` (`MockStoreText`;
    /// a UI test cannot import the app).
    private func store(_ english: String) -> String {
        let names = ["Meadow": ["de": "Wiese", "fr": "Prairie", "es": "Prado", "pl": "Łąka"],
                     "Hive Alpha": ["de": "Volk 1", "fr": "Ruche 1", "es": "Colmena 1", "pl": "Rodzina 1"]]
        return names[english]?[String(language.prefix(2))] ?? english
    }

    private func launch(_ arguments: [String]) -> XCUIApplication {
        let app = XCUIApplication()
        // -AppleLanguages makes the app itself render in the captured language; xcodebuild's
        // -testLanguage covers the runner, not the app under test.
        app.launchArguments = arguments + ["-AppleLanguages", "(\(language))", "-AppleLocale", language]
        app.launch()
        return app
    }

    private func snap(_ name: String, _ app: XCUIApplication) {
        let screenshot = XCUIScreen.main.screenshot()

        let attachment = XCTAttachment(screenshot: screenshot)
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)

        guard let dir = ProcessInfo.processInfo.environment["SCREENSHOT_DIR"], !dir.isEmpty else { return }
        let url = URL(fileURLWithPath: dir)
            .appendingPathComponent(language)
            .appendingPathComponent("\(name).png")
        try? FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? screenshot.pngRepresentation.write(to: url)
    }
}
