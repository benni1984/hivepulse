import XCTest
import UIKit

/// The iPad run (#581). Stage 1 is "the same app on a bigger screen", so what is worth minutes on
/// a second simulator is not the look of it — that is the same SwiftUI — but the two things a
/// device family change actually breaks: the app not coming up at all, and anything that was
/// measured against an iPhone's geometry.
///
/// **There is no tab bar on an iPad, and that is not a bug of ours.** From iPadOS 18 the system
/// draws a `TabView`'s tabs as a row of its own floating at the top of the window; it is not a
/// `UITabBar`, and XCUITest reports no `TabBar` element for it at all — `app.tabBars` is empty.
/// The first version of this class went through `app.tabBars`, which is why all of it failed at
/// once with "no tab bar on an iPad" while the five tabs were plainly on screen. Apple offers no
/// supported way to put them back at the bottom, so the tabs are asked for as what they are:
/// buttons carrying the five labels. The iPhone suite keeps its own `tabBars` queries, because
/// there the bar is real.
///
/// Queries go by identifier and by element class, never by guesswork, and `app.debugDescription`
/// goes into every failure message — a failure here arrives forty minutes after the push.
final class IPadLayoutUITests: XCTestCase {

    /// Same order as Android's bottom bar; CLAUDE.md pins it.
    private let tabLabels = ["Apiaries", "Scan", "Hornets", "Members", "Settings"]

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

    /// A tab, on either idiom — the shared query in `TabAndBarQueries`, which the screenshot
    /// suite needs too. `firstMatch` inside it matters here: the row nests each button inside
    /// another one of the same label, and it comes before the screen's own content.
    private func tab(_ label: String, of app: XCUIApplication) -> XCUIElement {
        app.tabButton(label)
    }

    // MARK: - It comes up

    func test_theAppLaunchesOnAnIPadAndLandsOnTheApiaryList() {
        let app = launch("-mockAuthenticated")

        XCTAssertTrue(app.navigationBars["Apiaries"].waitForExistence(timeout: 30),
                      "the app did not reach the apiary list on an iPad\n\(app.debugDescription)")
    }

    // MARK: - The five tabs, in the order the house rule fixes

    func test_allFiveTabsExistAndEachOpensItsOwnScreen() {
        // The camera is replaced, as everywhere else: `DataScannerViewController` is unsupported
        // in a simulator, and a tab that puts something unexpected on screen would take the taps
        // meant for the three tabs after it.
        let app = launch("-mockAuthenticated", "-mockCameraPreview")
        XCTAssertTrue(tab("Apiaries", of: app).waitForExistence(timeout: 30),
                      "no Apiaries tab on an iPad\n\(app.debugDescription)")

        // Scan opens the camera straight away and has no navigation bar of its own to wait for,
        // so it is checked by its tab staying selected rather than by a title. Hornets is one
        // screen without a stack of its own, so the same goes for it.
        let screens: [(tab: String, navigationBar: String?)] = [
            ("Apiaries", "Apiaries"),
            ("Scan", nil),
            ("Hornets", nil),
            ("Members", "Members"),
            ("Settings", "Settings"),
        ]

        for screen in screens {
            let button = tab(screen.tab, of: app)
            XCTAssertTrue(button.waitForExistence(timeout: 10),
                          "no \(screen.tab) tab\n\(app.debugDescription)")
            button.tap()

            if let title = screen.navigationBar {
                XCTAssertTrue(app.navigationBars[title].waitForExistence(timeout: 15),
                              "\(screen.tab) did not open its screen\n\(app.debugDescription)")
            } else {
                XCTAssertTrue(button.isSelected,
                              "\(screen.tab) did not become the selected tab\n\(app.debugDescription)")
            }
        }
    }

    // MARK: - The geometry the tour was getting wrong

    func test_theFiveTabsAreACentredGroupAtTheTopOfTheWindow() {
        // This is the premise `TabBarLocator` was rewritten for, and it is the reason the rewrite
        // was needed at all: the row is as wide as the window while the buttons are a group in
        // the middle of it, so a fifth of its width points at empty chrome. The locator reads the
        // real button frames and keeps the even split only as the answer of last resort, so if
        // this fails nothing is broken for the beekeeper — it means iPadOS changed the layout and
        // the comment in `TourHost.swift` has stopped being true.
        let app = launch("-mockAuthenticated")
        XCTAssertTrue(tab("Apiaries", of: app).waitForExistence(timeout: 30),
                      "no Apiaries tab on an iPad\n\(app.debugDescription)")

        let frames = tabLabels.map { tab($0, of: app).frame }
        for (label, frame) in zip(tabLabels, frames) {
            XCTAssertGreaterThan(frame.width, 0,
                                 "the \(label) tab has no width\n\(app.debugDescription)")
        }

        let window = app.windows.firstMatch.frame
        XCTAssertGreaterThan(window.width, 700,
                             "this is not an iPad-sized window\n\(app.debugDescription)")

        // At the top, where iPadOS puts them — not along the bottom as on a phone.
        XCTAssertLessThan(frames[0].minY, window.height / 5,
                          "the tabs are no longer at the top of an iPad window\n\(app.debugDescription)")

        // Left to right in the declared order.
        for (earlier, later) in zip(frames, frames.dropFirst()) {
            XCTAssertLessThan(earlier.minX, later.minX,
                              "the tabs are not left to right in the declared order\n\(app.debugDescription)")
        }

        // A group in the middle: the margins left and right of it are alike, and it is far from
        // filling the window. Both are what the even split got wrong.
        let span = frames[4].maxX - frames[0].minX
        let leftMargin = frames[0].minX - window.minX
        let rightMargin = window.maxX - frames[4].maxX
        XCTAssertLessThan(span, window.width * 0.75,
                          "the tabs now fill the window, so the even split would be right again — "
                          + "check the fallback in TabBarLocator\n\(app.debugDescription)")
        XCTAssertLessThan(abs(leftMargin - rightMargin), 40,
                          "the tab group is no longer centred (left \(leftMargin), "
                          + "right \(rightMargin))\n\(app.debugDescription)")
    }

    func test_aTourStepPointingAtATabFindsItOnAnIPad() {
        // The hornets tour opens on its own tab, so its first step is the one that goes through
        // `TabBarLocator`. With the even split that step lit the left edge of the row; where no
        // row can be found at all it says "not on this screen" instead. Either way the beekeeper
        // is looking at nothing, and neither shows up in a screenshot as a failure.
        let app = launch("-mockApiaryWithHive", "-guidedTourSeen", "YES")

        let settings = tab("Settings", of: app)
        XCTAssertTrue(settings.waitForExistence(timeout: 30),
                      "no Settings tab\n\(app.debugDescription)")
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

    // MARK: - The toolbars fit, because what does not fit is unreachable

    /// iPadOS folds a toolbar that does not fit beside the floating tab bar into a "More" menu —
    /// and that menu is **not in the app's element tree**: tapping it and then looking for the
    /// item finds nothing, by identifier or by label, with no menu in a snapshot taken ten
    /// seconds later. Four of the eight store screenshots are taken through buttons that were
    /// ending up there, which is how this was found.
    ///
    /// So the icons are split across both sides of the navigation bar on an iPad
    /// (`ToolbarSplit`), and this is the test that says they all stayed reachable.
    func test_theApiaryListToolbarIsNotFoldedAway() {
        let app = launch("-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 30),
                      "the apiary list did not come up" + "\n" + app.debugDescription)

        assertAllReachable(["qrBatchesButton", "movesOverviewButton", "beekeepingYearButton"],
                           in: app, on: "the apiary list")
    }

    /// The list column is narrow and its icons fill the bar: the title read "Api…" (#712).
    func test_theApiaryListTitleIsNotCutOff() {
        let app = launch("-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 30),
                      "the apiary list did not come up" + "\n" + app.debugDescription)

        let title = app.navigationBars.staticTexts["Apiaries"].firstMatch
        XCTAssertTrue(title.waitForExistence(timeout: 10), app.debugDescription)
        XCTAssertGreaterThan(title.frame.width, 100, app.debugDescription)
    }

    /// A wide iPad shows the apiary list and the open apiary side by side (#662): nothing chosen
    /// says so, a tap fills the right column, and the list stays where it was on the left.
    func test_theOpenApiaryStandsBesideTheList() {
        let app = launch("-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 30),
                      "the apiary list did not come up" + "\n" + app.debugDescription)
        XCTAssertTrue(app.staticTexts["paneNothingChosen"].exists,
                      "the right column should ask for an apiary before one is open" + "\n" + app.debugDescription)

        let row = app.staticTexts["Meadow"].firstMatch
        row.tap()
        let hive = app.staticTexts["Hive Alpha"]
        XCTAssertTrue(hive.waitForExistence(timeout: 20),
                      "the apiary did not open in the right column" + "\n" + app.debugDescription)
        XCTAssertFalse(app.staticTexts["paneNothingChosen"].exists,
                       "the placeholder is still there beside an open apiary" + "\n" + app.debugDescription)
        // "Meadow" now also heads the open apiary on the right, so the list's row is the leftmost
        // one: `firstMatch` picked the heading (maxX 523.5 against the hive's minX 410, run 49111519278).
        let rowEdges = app.staticTexts.matching(identifier: "Meadow").allElementsBoundByIndex
            .map { $0.frame }.min { $0.minX < $1.minX }
        XCTAssertNotNil(rowEdges, "no Meadow on screen" + "\n" + app.debugDescription)
        XCTAssertLessThanOrEqual(rowEdges?.maxX ?? .infinity, hive.frame.minX,
                                 "the list is not to the left of the open apiary" + "\n" + app.debugDescription)
    }

    /// The apiary list is the sidebar of a split view on a wide iPad (#662). The pages its toolbar
    /// opens (QR batches, the map of moves, statistics) do not go onto that column: they take the
    /// detail column, the list stays where it is, and their bar has no back button (run
    /// 49226833552). So the way out is the list itself: picking an apiary puts it in the
    /// detail column and the page is gone. A first version looked for a back button and tapped the
    /// "Apiaries" tab instead, which proves nothing.
    func test_aPageOpenedFromTheListToolbarIsLeftByPickingAnApiary() {
        let app = launch("-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 30),
                      "the apiary list did not come up" + "\n" + app.debugDescription)

        app.barButton("qrBatchesButton", label: "QR Batches").tap()
        let bar = app.navigationBars["QR Batches"]
        XCTAssertTrue(bar.waitForExistence(timeout: 10),
                      "QR Batches did not open" + "\n" + app.debugDescription)
        XCTAssertTrue(app.staticTexts["Meadow"].exists,
                      "the list is not beside QR Batches, so there would be nothing to pick" + "\n" + app.debugDescription)

        app.staticTexts["Meadow"].firstMatch.tap()

        XCTAssertTrue(app.staticTexts["Hive Alpha"].waitForExistence(timeout: 10),
                      "the apiary did not open beside the list" + "\n" + app.debugDescription)
        XCTAssertFalse(app.navigationBars["QR Batches"].exists,
                       "QR Batches is still open after picking an apiary" + "\n" + app.debugDescription)
    }

    func test_theApiaryToolbarIsNotFoldedAway() {
        let app = launch("-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 30),
                      "the apiary list did not come up" + "\n" + app.debugDescription)
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].waitForExistence(timeout: 20),
                      "the apiary did not open" + "\n" + app.debugDescription)

        assertAllReachable(["moveHivesButton", "shareApiaryButton", "apiaryTreatmentsButton",
                            "apiaryFieldsButton", "editApiaryButton"],
                           in: app, on: "the apiary page")
    }

    func test_theHiveToolbarIsNotFoldedAway() {
        let app = launch("-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].waitForExistence(timeout: 30),
                      "the apiary list did not come up" + "\n" + app.debugDescription)
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].waitForExistence(timeout: 20),
                      "the apiary did not open" + "\n" + app.debugDescription)
        app.staticTexts["Hive Alpha"].tap()

        assertAllReachable(["shareHiveButton", "editHiveButton", "hiveQRButton",
                            "hiveStatsButton"],
                           in: app, on: "the hive page")
    }

    /// Every icon is there by its own identifier, and there is no "More" button at all — the
    /// second half is the point: a fold leaves the first icons in place, so only the absence of
    /// the overflow proves that nothing was moved out of reach.
    private func assertAllReachable(_ identifiers: [String], in app: XCUIApplication,
                                    on screen: String) {
        for identifier in identifiers {
            XCTAssertTrue(app.buttons[identifier].waitForExistence(timeout: 10),
                          "\(identifier) is not on \(screen) — iPadOS folded it away" + "\n" + app.debugDescription)
        }
        XCTAssertFalse(app.buttons["OverflowBarButtonItem"].exists,
                       "\(screen) has a \"More\" button, so something was folded into a menu "
                       + "no test can open" + "\n" + app.debugDescription)
    }
}
