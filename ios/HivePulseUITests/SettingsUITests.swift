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

    func test_settings_showsUserEmail() {
        XCTAssertTrue(app.staticTexts["tester@example.com"].waitForExistence(timeout: 5))
    }

    func test_settings_showsLanguageOptions() {
        XCTAssertTrue(app.staticTexts["English"].waitForExistence(timeout: 5))
    }

    func test_settings_showsSaveProfileButton() {
        XCTAssertTrue(app.buttons["Save Profile"].waitForExistence(timeout: 5))
    }

    // MARK: - Lower-form elements (scroll required)

    /// A SwiftUI `Link` is a link in the element tree from iOS 27 on; up to iOS 26 it was
    /// reported as a button (#509).
    func test_settings_hasReleaseNotesLinkNextToHelp() {
        let link = app.links["releaseNotesLink"]
        XCTAssertTrue(scrollDownUntilVisible(link), diagnosis(for: link))
    }

    /// A closed test with no way of answering is what Google refused the app over; the
    /// iPhone carries the same entry so the two apps stay the same app.
    func test_settings_hasFeedbackLinkNextToHelp() {
        let link = app.links["feedbackLink"]
        XCTAssertTrue(scrollDownUntilVisible(link), diagnosis(for: link))
    }

    func test_settings_showsChangePasswordSection() {
        XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["Change Password"]))
    }

    func test_settings_showsChangePasswordButton() {
        app.swipeUp()
        XCTAssertTrue(app.buttons["Change Password"].waitForExistence(timeout: 5))
    }

    func test_settings_showsLogoutButton() {
        app.swipeUp()
        app.swipeUp()
        XCTAssertTrue(app.buttons["Log Out"].waitForExistence(timeout: 5))
    }

    func test_settings_showsDangerZoneSection() {
        app.swipeUp()
        app.swipeUp()
        XCTAssertTrue(app.staticTexts["Danger Zone"].waitForExistence(timeout: 5))
    }

    func test_settings_showsDeleteAccountButton() {
        app.swipeUp()
        app.swipeUp()
        XCTAssertTrue(app.buttons["Delete Account"].waitForExistence(timeout: 5))
    }

    // MARK: - Reminder settings (scroll required)

    func test_settings_showsRemindersSection() {
        app.swipeUp()
        XCTAssertTrue(app.staticTexts["Inspection Reminders"].waitForExistence(timeout: 5))
    }

    func test_settings_showsReminderEnabledToggle() {
        app.swipeUp()
        XCTAssertTrue(app.switches["reminderEnabledToggle"].waitForExistence(timeout: 5))
    }

    func test_settings_showsSaveReminderSettingsButton() {
        app.swipeUp()
        app.swipeUp()
        XCTAssertTrue(app.buttons["saveReminderButton"].waitForExistence(timeout: 5))
    }

    func test_settings_showsEmailReminderToggle() {
        // reminderEnabled defaults to true, so the email channel toggle is visible without interaction
        XCTAssertTrue(scrollDownUntilVisible(app.switches["reminderEmailToggle"]))
    }

    // MARK: - Helper

    private func navigateToSettings() {
        XCTAssertTrue(app.tabBars.buttons["Settings"].waitForExistence(timeout: 5))
        app.tabBars.buttons["Settings"].tap()
        XCTAssertTrue(app.navigationBars["Settings"].waitForExistence(timeout: 5))
    }

    // MARK: - Diagnostics

    func test_settings_showsDiagnosticsSection() {
        XCTAssertTrue(scrollDownUntilVisible(app.staticTexts["Diagnostics"]))
    }

    func test_settings_saysReportingIsOffWithoutADsn() {
        // The simulator build carries no DSN, so the section must say so rather than offer a
        // button that would silently do nothing.
        XCTAssertTrue(scrollDownUntilVisible(
            app.staticTexts["Crash reporting is switched off in this version."]
        ))
        XCTAssertFalse(app.buttons["sendTestReportButton"].exists)
    }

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

        if element.waitForExistence(timeout: 2), element.isHittable { return true }
        for _ in 0..<maxSteps {
            form.swipeUp(velocity: .slow)
            if isOnScreen() { return true }
        }
        stateAtBottom = describe(element)
        for _ in 0..<maxSteps {
            form.swipeDown(velocity: .slow)
            if isOnScreen() { return true }
        }
        return element.waitForExistence(timeout: 5) && element.isHittable
    }

    /// What the helper saw at the far end of its downward pass. By the time an assertion fails
    /// the form has been walked back up, so a tree taken only then would not show the rows the
    /// test was looking for.
    private var stateAtBottom = ""

    private func describe(_ element: XCUIElement) -> String {
        let found = element.exists
            ? "exists, hittable=\(element.isHittable), frame=\(element.frame)"
            : "does not exist"
        return "element \(found)\n\(app.debugDescription)"
    }

    private func diagnosis(for element: XCUIElement) -> String {
        """

        === after scrolling down ===
        \(stateAtBottom)
        === at the end ===
        \(describe(element))
        """
    }

    private func scrollContainer() -> XCUIElement {
        let collection = app.collectionViews.firstMatch
        if collection.waitForExistence(timeout: 2) { return collection }
        let table = app.tables.firstMatch
        return table.exists ? table : app
    }
}
