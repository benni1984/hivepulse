import XCTest

final class HornetUITests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        super.setUp()
        continueAfterFailure = false
        app = XCUIApplication()
        // No auth needed — Hornets tab is public
        app.launchArguments = ["-resetKeychain"]
        app.launch()
    }

    override func tearDown() {
        app.terminate()
        super.tearDown()
    }

    // MARK: - Tab visibility

    /// The tab without signing in, one launch (#797); each section is named in the log.
    func test_hornetTab_opensOnInfoWithItsFourParts() {
        section("tab visible signed out") {
            // Unauthenticated state shows a TabView with HivePulse + Hornets tabs
            XCTAssertTrue(app.tabBars.firstMatch.buttons["Hornets"].appears(within: 5))
        }

        section("tab opens the tracker") {
            let tab = app.tabBars.firstMatch.buttons["Hornets"]
            XCTAssertTrue(tab.appears(within: 5))
            tab.tap()
            // The navigation title, word for word out of en.lproj/Localizable.strings ("hornets.title").
            // XCUITest matches it exactly, so renaming the screen breaks this line and nothing says so
            // until the Mac job has run for forty minutes (#444). test_ios_ui_test_wording.py now pins
            // every navigationBars[...] literal in this folder against that file.
            XCTAssertTrue(app.navigationBars["Asian Hornet Tracker"].appears(within: 5))
        }

        section("four parts") {
            XCTAssertTrue(app.segmentedControls.firstMatch.appears(within: 5))
            let picker = app.segmentedControls.firstMatch
            XCTAssertTrue(picker.buttons["Info"].exists)
            XCTAssertTrue(picker.buttons["Map"].exists)
            XCTAssertTrue(picker.buttons["Report"].exists)
            XCTAssertTrue(picker.buttons["Community"].exists)
        }

        section("info is the default") {
            XCTAssertTrue(app.segmentedControls.firstMatch.appears(within: 5))
            // Info tab is selected by default — info content should be visible
            XCTAssertTrue(app.staticTexts["The Asian Hornet"].appears(within: 5))
        }
    }

    // MARK: - Sub-tabs

    // MARK: - Info tab

    // MARK: - Report tab

    func test_hornetTab_reportMapAndCommunity() {
        app.tabBars.firstMatch.buttons["Hornets"].tap()

        section("report: catch and nest") {
            app.segmentedControls.firstMatch.appears(within: 5)
            app.segmentedControls.firstMatch.buttons["Report"].tap()

            // Inner picker for Catch / Nest
            let innerPicker = app.segmentedControls.element(boundBy: 1)
            XCTAssertTrue(innerPicker.appears(within: 5))
            XCTAssertTrue(innerPicker.buttons["Catch"].exists)
            XCTAssertTrue(innerPicker.buttons["Nest"].exists)
        }

        section("report: submit button") {
            app.segmentedControls.firstMatch.appears(within: 5)
            app.segmentedControls.firstMatch.buttons["Report"].tap()
            XCTAssertTrue(app.buttons["Submit Report"].appears(within: 5))
        }

        section("community") {
            app.segmentedControls.firstMatch.appears(within: 5)
            app.segmentedControls.firstMatch.buttons["Community"].tap()
            // Should show either content or empty state
            let emptyState = app.staticTexts["No Sightings Yet"]
            let progressView = app.activityIndicators.firstMatch
            XCTAssertTrue(
                emptyState.appears(within: 8) || progressView.exists,
                "Community tab should show either empty state or loading"
            )
        }

        section("map") {
            app.segmentedControls.firstMatch.appears(within: 5)
            app.segmentedControls.firstMatch.buttons["Map"].tap()
            // Should show a map or empty state
            let noNestsText = app.staticTexts["No Nests Reported"]
            let mapView = app.maps.firstMatch
            XCTAssertTrue(
                mapView.appears(within: 8) || noNestsText.exists,
                "Map tab should show map or empty state"
            )
        }
    }

    // MARK: - Community tab

    // MARK: - Map tab
}
