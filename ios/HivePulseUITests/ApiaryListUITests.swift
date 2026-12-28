import XCTest

final class ApiaryListUITests: XCTestCase {

    private var app: XCUIApplication!

    override func tearDown() {
        app.terminate()
        super.tearDown()
    }

    // MARK: - Empty state

    func test_apiaryList_showsNavigationTitle() {
        launch(with: "-mockAuthenticated")
        XCTAssertTrue(app.navigationBars["Apiaries"].appears(within: 5))
    }

    func test_apiaryList_showsEmptyStateWhenNoApiaries() {
        launch(with: "-mockAuthenticated")
        XCTAssertTrue(app.navigationBars["Apiaries"].appears(within: 5))
        XCTAssertTrue(app.staticTexts["No Apiaries"].appears(within: 5))
    }

    func test_apiaryList_hasNewApiaryButtonAtTheBottomRight() {
        launch(with: "-mockAuthenticated")
        XCTAssertTrue(app.navigationBars["Apiaries"].appears(within: 5))
        XCTAssertTrue(app.buttons["newApiaryButton"].exists)
        XCTAssertFalse(app.navigationBars.buttons["Add"].exists, "no plus in the toolbar any more")
    }

    func test_apiaryList_redeemsAnInvitationLinkFromTheBottomLineNotTheToolbar() {
        launch(with: "-mockAuthenticated")
        XCTAssertTrue(app.navigationBars["Apiaries"].appears(within: 5))
        XCTAssertFalse(app.navigationBars.buttons["redeemInvitationButton"].exists, "no envelope in the toolbar any more")
        let button = app.buttons["redeemInvitationButton"]
        XCTAssertTrue(button.appears(within: 5))
        button.tap()
        XCTAssertTrue(app.alerts.firstMatch.appears(within: 5))
        XCTAssertTrue(app.alerts.textFields.firstMatch.exists)
    }

    func test_apiaryList_theTwoWaysInDoNotSitOnTopOfEachOther() {
        // #553: the link was the last row of the list and landed in the few points between the
        // floating button and the tab bar. They share the bottom line now, so their frames must
        // not meet — the assertion a screenshot would have made.
        launch(with: "-mockApiaryWithHive")
        XCTAssertTrue(app.navigationBars["Apiaries"].appears(within: 5))

        let redeem = app.buttons["redeemInvitationButton"]
        let create = app.buttons["newApiaryButton"]
        XCTAssertTrue(redeem.appears(within: 5))
        XCTAssertTrue(create.exists)

        XCTAssertFalse(redeem.frame.intersects(create.frame),
                       "redeem \(redeem.frame) overlaps create \(create.frame)")
        XCTAssertTrue(redeem.isHittable, "a control nobody can tap is not a control")
    }

    func test_apiaryList_theLinkIsThereWithoutScrollingThroughEveryApiary() {
        // The half of #553 that padding would not have fixed: it was the last row of the list.
        launch(with: "-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))

        XCTAssertTrue(app.buttons["redeemInvitationButton"].isHittable)
    }

    // MARK: - With data

    func test_apiaryList_showsApiaryNameWhenDataLoaded() {
        launch(with: "-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))
    }

    func test_apiaryList_canNavigateToApiary() {
        launch(with: "-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.navigationBars["Meadow"].appears(within: 5))
    }

    func test_apiaryList_swipeDeleteWithHivesShowsError() {
        // "-mockApiaryWithHive" returns an apiary with hiveCount = 1
        launch(with: "-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))
        app.staticTexts["Meadow"].swipeLeft()
        let deleteButton = app.buttons["Delete"]
        XCTAssertTrue(deleteButton.appears(within: 3))
        deleteButton.tap()
        // Should show error alert instead of deleting
        XCTAssertTrue(app.alerts["Error"].appears(within: 5))
    }

    // MARK: - New hive

    func test_apiaryDetail_hasANewHiveButtonThatOpensTheForm() {
        launch(with: "-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))
        app.staticTexts["Meadow"].tap()

        let newHive = app.buttons["newHiveButton"]
        XCTAssertTrue(newHive.appears(within: 5))
        newHive.tap()

        XCTAssertTrue(app.textFields["hiveEditName"].appears(within: 5))
        XCTAssertTrue(app.navigationBars["New Hive"].exists)
    }

    // MARK: - The beekeeper's year

    func test_apiaryList_opensTheBeekeepingYearWithTheRegionAndTheEntries() {
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["-resetKeychain", "-mockApiaryWithHive", "-mockNewTools"]
        app.launch()

        let button = app.buttons["beekeepingYearButton"]
        XCTAssertTrue(button.appears(within: 5))
        button.tap()

        XCTAssertTrue(app.navigationBars["Beekeeping year"].appears(within: 5))
        XCTAssertTrue(app.staticTexts["Make the hives winter-proof"].appears(within: 5)
                      || app.staticTexts["Swarm control: look for queen cells"].exists)
        // The timeline opens at today, so the region line above it has scrolled out of the list.
        // The row is the first of the list, so swipe until it is back; a parent's accessibility
        // identifier would also hide the button's own, which is why the row carries none.
        for _ in 0..<40 where !app.buttons["changeRegionButton"].exists {
            app.swipeDown(velocity: .fast)
        }
        XCTAssertTrue(app.buttons["changeRegionButton"].appears(within: 5))
    }

    // MARK: - Editing

    func test_apiaryDetail_editFormHasPublicMapToggleAndSaves() {
        launch(with: "-mockApiaryWithHive")
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))
        app.staticTexts["Meadow"].tap()
        let edit = app.buttons["editApiaryButton"]
        XCTAssertTrue(edit.appears(within: 5))
        edit.tap()

        let toggle = app.switches["apiaryPublicToggle"]
        XCTAssertTrue(toggle.appears(within: 5))
        XCTAssertEqual(toggle.value as? String, "0")

        app.navigationBars.buttons["Save"].tap()
        // The sheet closes once the update request succeeded.
        let gone = expectation(for: NSPredicate(format: "exists == false"), evaluatedWith: toggle)
        wait(for: [gone], timeout: 5)
        XCTAssertTrue(app.navigationBars["Meadow"].appears(within: 5))
    }

    // MARK: - Helper

    private func launch(with arg: String) {
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["-resetKeychain", arg]
        app.launch()
    }
}
