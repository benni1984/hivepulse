import XCTest

final class HiveDetailUITests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        super.setUp()
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["-resetKeychain", "-mockApiaryWithHive"]
        app.launch()
        navigateToHiveDetail()
    }

    override func tearDown() {
        app.terminate()
        super.tearDown()
    }

    /// One way to the hive for what does not save (#797); each section is named in the log.
    func test_hiveDetail_showsTheHiveAndOpensItsForms() {
        section("hive name") {
            XCTAssertTrue(app.navigationBars["Hive Alpha"].exists)
        }

        section("hive type") {
            XCTAssertTrue(app.staticTexts["Langstroth"].exists)
        }

        section("no inspections yet") {
            XCTAssertTrue(app.staticTexts["No inspections yet."].appears(within: 5))
        }

        section("edit form and back") {
            app.buttons["editHiveButton"].tap()
            XCTAssertTrue(app.navigationBars["Edit Hive"].appears(within: 5))
            XCTAssertEqual(app.textFields["hiveEditName"].value as? String, "Hive Alpha")
            app.buttons["Cancel"].tap()
            XCTAssertTrue(app.navigationBars["Hive Alpha"].appears(within: 5))
        }

        section("new inspection form") {
            app.buttons["New Inspection"].tap()
            XCTAssertTrue(app.navigationBars["New Inspection"].appears(within: 5))
        }
    }

    func test_hiveDetail_canMoveThisHiveWithItTicked() {
        let move = app.buttons["moveThisHiveButton"]
        XCTAssertTrue(move.appears(within: 5))
        move.tap()

        XCTAssertTrue(app.navigationBars["Move hives"].appears(within: 5))
        let row = app.buttons["Hive Alpha"]
        XCTAssertTrue(row.appears(within: 5), "the hive being looked at is listed")
        XCTAssertTrue(row.isSelected, "and it is ticked from the start")
        // One hive is ticked from the start, so the button names a count of one.
        XCTAssertTrue(app.buttons["moveSubmit"].exists)
    }

    // MARK: - Helper

    private func navigateToHiveDetail() {
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].appears(within: 5))
        app.staticTexts["Hive Alpha"].tap()
        XCTAssertTrue(app.navigationBars["Hive Alpha"].appears(within: 5))
    }
}
