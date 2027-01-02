import XCTest

final class SettingsUITests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        super.setUp()
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["-resetKeychain", "-mockAuthenticated"]
        app.launch()
        navigateToSettings()
    }

    override func tearDown() {
        app.terminate()
        super.tearDown()
    }

    // MARK: - Top-of-form elements (no scroll needed)

    /// One launch for what only looks at the page (#797); each section is named in the log.
    func test_settings_accountAndReminders() {
        section("user email") {
            XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["tester@example.com"]) || app.staticTexts["tester@example.com"].exists)
        }

        section("language options") {
            XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["English"]) || app.staticTexts["English"].exists)
        }

        section("save profile button") {
            XCTAssertTrue(scrollDownUntilVisible(app.buttons["Save Profile"]) || app.buttons["Save Profile"].exists)
        }

        section("change password section") {
            XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["Change Password"]))
        }

        section("change password button") {
            XCTAssertTrue(scrollDownUntilVisible(app.buttons["Change Password"]) || app.buttons["Change Password"].exists)
        }

        section("reminders section") {
            XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["Inspection Reminders"]) || app.staticTexts["Inspection Reminders"].exists)
        }

        section("reminder toggle") {
            XCTAssertTrue(scrollDownUntilVisible(app.switches["reminderEnabledToggle"]) || app.switches["reminderEnabledToggle"].exists)
        }

        section("all-year toggle") {
            XCTAssertTrue(scrollDownUntilVisible(app.switches["reminderAllYearToggle"]), app.debugDescription)
        }

        section("save reminder button") {
            XCTAssertTrue(scrollDownUntilVisible(app.buttons["saveReminderButton"]) || app.buttons["saveReminderButton"].exists)
        }

        section("email reminder toggle") {
            // reminderEnabled defaults to true, so the email channel toggle is visible without interaction
            XCTAssertTrue(scrollDownUntilVisible(app.switches["reminderEmailToggle"]))
        }
    }

    // MARK: - Lower-form elements (scroll required)

    func test_settings_helpDiagnosticsAndAccountEnd() {
        // A SwiftUI `Link` is a link in the element tree from iOS 27 on; up to 26 a button (#509).
        section("release notes link") {
            XCTAssertTrue(scrollDownUntilVisible(app.links["releaseNotesLink"]))
        }

        section("feedback link") {
        /// A closed test with no way of answering is what Google refused the app over; the
        /// iPhone carries the same entry so the two apps stay the same app.
            XCTAssertTrue(scrollDownUntilVisible(app.links["feedbackLink"]))
        }

        section("diagnostics section") {
            XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["Diagnostics"]))
        }

        section("reporting off without a DSN") {
            // The simulator build carries no DSN, so the section must say so rather than offer a
            // button that would silently do nothing.
            XCTAssertTrue(scrollDownUntilVisible(
                app.staticTexts["Crash reporting is switched off in this version."]
            ))
            XCTAssertFalse(app.buttons["sendTestReportButton"].exists)
        }

        section("log out button") {
            XCTAssertTrue(scrollDownUntilVisible(app.buttons["Log Out"]) || app.buttons["Log Out"].exists)
        }

        section("danger zone") {
            XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["Danger Zone"]) || app.staticTexts["Danger Zone"].exists)
        }

        section("delete account button") {
            XCTAssertTrue(scrollDownUntilVisible(app.buttons["Delete Account"]) || app.buttons["Delete Account"].exists)
        }
    }

    // MARK: - Reminder settings (scroll required)

    // MARK: - Helper

    private func navigateToSettings() {
        XCTAssertTrue(app.tabBars.buttons["Settings"].appears(within: 5))
        app.tabBars.buttons["Settings"].tap()
        XCTAssertTrue(app.navigationBars["Settings"].appears(within: 5))
    }

    // MARK: - Diagnostics

    /// A full-velocity `swipeUp()` can scroll past a target that only needs a small nudge into
    /// view — how far varies by simulator screen size. `.slow` velocity produces a shorter,
    /// gentler scroll per call (less inertial coasting). The Settings `Form` is a lazy
    /// collection view: rows scrolled far off-screen are unloaded, so an overshoot makes the
    /// target stop existing. Swipe the form itself (not the app centre, which can land on the
    /// tab bar during transitions), require the target to be on screen (`isHittable`, not just
    /// `exists`), and if the downward pass misses it, walk back up so an overshoot recovers.
    private func scrollDownUntilVisible(_ element: XCUIElement, maxSteps: Int = 6) -> Bool {
        let form = scrollContainer()
        func isOnScreen() -> Bool { element.exists && element.isHittable }

        if element.appears(within: 2), element.isHittable { return true }
        for _ in 0..<maxSteps {
            form.swipeUp(velocity: .slow)
            if isOnScreen() { return true }
        }
        for _ in 0..<maxSteps {
            form.swipeDown(velocity: .slow)
            if isOnScreen() { return true }
        }
        return element.appears(within: 5) && element.isHittable
    }

    private func scrollContainer() -> XCUIElement {
        let collection = app.collectionViews.firstMatch
        if collection.appears(within: 2) { return collection }
        let table = app.tables.firstMatch
        return table.exists ? table : app
    }
}
