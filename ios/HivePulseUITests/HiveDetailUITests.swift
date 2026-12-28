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

    func test_hiveDetail_showsHiveNameInNavBar() {
        XCTAssertTrue(app.navigationBars["Hive Alpha"].exists)
    }

    func test_hiveDetail_showsHiveType() {
        XCTAssertTrue(app.staticTexts["Langstroth"].exists)
    }

    func test_hiveDetail_showsEmptyInspectionsMessage() {
        XCTAssertTrue(app.staticTexts["No inspections yet."].appears(within: 5))
    }

    func test_hiveDetail_newInspectionButtonOpenForm() {
        app.buttons["New Inspection"].tap()
        XCTAssertTrue(app.navigationBars["New Inspection"].appears(within: 5))
    }

    func test_hiveDetail_editButtonOpensEditForm() {
        app.buttons["editHiveButton"].tap()
        XCTAssertTrue(app.navigationBars["Edit Hive"].appears(within: 5))
        XCTAssertEqual(app.textFields["hiveEditName"].value as? String, "Hive Alpha")
        app.buttons["Cancel"].tap()
        XCTAssertTrue(app.navigationBars["Hive Alpha"].appears(within: 5))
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
