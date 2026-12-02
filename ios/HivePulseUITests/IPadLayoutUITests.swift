import XCTest
import UIKit

/// The iPad run (#581). Stage 1 is "the same app on a bigger screen", so what is worth minutes on
/// a second simulator is not the look of it — that is the same SwiftUI — but the two things a
/// device family change actually breaks: the app not coming up at all, and anything that was
/// measured against an iPhone's geometry.
///
/// Skipped on an iPhone, so the normal suite is unaffected and CI can point this class at an iPad
/// with `-only-testing:` without the rest of the run paying for it.
///
/// Queries go by identifier and by element class, never by guesswork, and `app.debugDescription`
/// goes into every failure message — a failure here arrives forty minutes after the push.
final class IPadLayoutUITests: XCTestCase {

    override func setUpWithError() throws {
        continueAfterFailure = false
        try XCTSkipUnless(UIDevice.current.userInterfaceIdiom == .pad,
                          "iPad-only: run this class on an iPad simulator")
    }

    private func launch(_ arguments: String...) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-resetKeychain"] + arguments
        app.launch()
        return app
    }

    // MARK: - It comes up

    func test_theAppLaunchesOnAnIPadAndLandsOnTheApiaryList() {
        let app = launch("-mockAuthenticated")

        XCTAssertTrue(app.navigationBars["Apiaries"].waitForExistence(timeout: 30),
                      "the app did not reach the apiary list on an iPad\n\(app.debugDescription)")
    }

    // MARK: - The five tabs, in the order the house rule fixes

    func test_allFiveTabsExistAndEachOpensItsOwnScreen() {
        let app = launch("-mockAuthenticated")
        let bar = app.tabBars.firstMatch
        XCTAssertTrue(bar.waitForExistence(timeout: 30),
                      "no tab bar on an iPad\n\(app.debugDescription)")

        // Same order as Android's bottom bar; CLAUDE.md pins it.
        XCTAssertEqual(bar.buttons.count, 5,
                       "the five tabs did not all arrive\n\(app.debugDescription)")

        // Scan opens the camera straight away and has no navigation bar of its own to wait for,
        // so it is checked by its tab staying selected rather than by a title.
        let screens: [(tab: String, navigationBar: String?)] = [
            ("Apiaries", "Apiaries"),
            ("Scan", nil),
            ("Hornets", nil),
            ("Members", "Members"),
            ("Settings", "Settings"),
        ]

        for screen in screens {
            let tab = bar.buttons[screen.tab]
            XCTAssertTrue(tab.waitForExistence(timeout: 10),
                          "no \(screen.tab) tab\n\(app.debugDescription)")
            tab.tap()

            if let title = screen.navigationBar {
                XCTAssertTrue(app.navigationBars[title].waitForExistence(timeout: 15),
                              "\(screen.tab) did not open its screen\n\(app.debugDescription)")
            } else {
                XCTAssertTrue(tab.isSelected,
                              "\(screen.tab) did not become the selected tab\n\(app.debugDescription)")
            }
        }
    }

    // MARK: - The geometry the tour was getting wrong

    func test_theTabButtonsAreAGroupInTheMiddleOfABarAsWideAsTheWindow() {
        // This is the premise `TabBarLocator` was rewritten for: on an iPhone the five buttons
        // fill the bar, so splitting its width by five lands on them; on an iPad they sit in the
        // middle of a screen-wide bar and every fifth of that width points at empty chrome.
        //
        // The locator copes either way — it reads the real button frames and only falls back to
        // the split. So if this fails, nothing is broken for the beekeeper; it means UIKit
        // changed the layout and the comment in `TourHost.swift` has stopped being true.
        let app = launch("-mockAuthenticated")
        let bar = app.tabBars.firstMatch
        XCTAssertTrue(bar.waitForExistence(timeout: 30),
                      "no tab bar on an iPad\n\(app.debugDescription)")

        let first = bar.buttons.element(boundBy: 0)
        XCTAssertTrue(first.waitForExistence(timeout: 10),
                      "no first tab button\n\(app.debugDescription)")

        XCTAssertGreaterThan(bar.frame.width, 700,
                             "an iPad tab bar should be as wide as the window\n\(app.debugDescription)")
        XCTAssertGreaterThan(first.frame.minX, bar.frame.minX + bar.frame.width / 5,
                             "the first tab no longer sits past the first fifth of the bar — "
                             + "check the fallback in TabBarLocator\n\(app.debugDescription)")
    }

    func test_aTourStepPointingAtATabFindsItOnAnIPad() {
        // The hornets tour opens on its own tab, so its first step is the one that goes through
        // `TabBarLocator`. With the old even split that step lit the left edge of the bar; where
        // no bar can be found at all it says "not on this screen" instead. Either way the
        // beekeeper is looking at nothing, and neither shows up in a screenshot as a failure.
        let app = launch("-mockApiaryWithHive", "-guidedTourSeen", "YES")

        let settings = app.tabBars.firstMatch.buttons.element(boundBy: 4)
        XCTAssertTrue(settings.waitForExistence(timeout: 30),
                      "no settings tab\n\(app.debugDescription)")
        settings.tap()

        let link = app.buttons["guidedToursLink"]
        for _ in 0..<8 where !link.exists { app.swipeUp(velocity: .slow) }
        XCTAssertTrue(link.waitForExistence(timeout: 15),
                      "no way into the tours from Settings\n\(app.debugDescription)")
        link.tap()

        let start = app.buttons["startTour-hornets"]
        for _ in 0..<8 where !start.exists { app.swipeUp(velocity: .slow) }
        XCTAssertTrue(start.waitForExistence(timeout: 15),
                      "the hornets tour is not startable\n\(app.debugDescription)")
        start.tap()

        let caption = app.staticTexts["tourText"]
        XCTAssertTrue(caption.waitForExistence(timeout: 15),
                      "the tour said nothing at all\n\(app.debugDescription)")

        let lost = Bundle(for: type(of: self))
            .localizedString(forKey: "tour.lost", value: nil, table: nil)
        XCTAssertNotEqual(caption.label, lost,
                          "the step could not find the hornets tab\n\(app.debugDescription)")
    }
}
