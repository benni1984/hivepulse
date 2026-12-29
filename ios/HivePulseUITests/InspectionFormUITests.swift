import XCTest

final class InspectionFormUITests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        super.setUp()
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["-resetKeychain", "-mockApiaryWithHive"]
        app.launch()
        navigateToInspectionForm()
    }

    override func tearDown() {
        app.terminate()
        super.tearDown()
    }

    /// One way into the form for what does not save (#797); each section is named in the log.
    func test_inspectionForm_sectionsAndButtonsThenCancel() {
        section("navigation title") {
            XCTAssertTrue(app.navigationBars["New Inspection"].exists)
        }

        section("date section") {
            XCTAssertTrue(app.staticTexts["Date"].exists)
        }

        section("queen section") {
            XCTAssertTrue(app.staticTexts["Queen"].exists)
        }

        section("frames section") {
            XCTAssertTrue(app.staticTexts["Frames"].exists)
        }

        section("save button") {
            XCTAssertTrue(app.buttons["Save"].exists)
        }

        section("cancel button") {
            XCTAssertTrue(app.buttons["Cancel"].exists)
        }

        section("cancel dismisses the sheet") {
            app.buttons["Cancel"].tap()
            XCTAssertTrue(app.navigationBars["Hive Alpha"].appears(within: 5))
        }
    }

    func test_inspectionForm_oneTapScalesAndFrameButtons() {
        section("colony strength words") {
            let picker = app.segmentedControls["populationStrengthPicker"]
            XCTAssertTrue(scrollUntilVisible(picker))
            for word in ["Weak", "Medium", "Strong"] {
                XCTAssertTrue(picker.buttons[word].exists, "missing strength option \(word)")
            }
        }

        section("varroa words") {
            let picker = app.segmentedControls["varroaLevelPicker"]
            XCTAssertTrue(scrollUntilVisible(picker))
            for word in ["None", "Low", "Medium", "High"] {
                XCTAssertTrue(picker.buttons[word].exists, "missing varroa option \(word)")
            }
        }

        section("frame buttons large enough for gloves") {
            let zero = app.buttons["honeyFrames0"]
            XCTAssertTrue(scrollUntilVisible(zero))
            // Apple's minimum is 44pt; gloves need more, so the buttons are 60pt tall
            XCTAssertGreaterThanOrEqual(zero.frame.height, 56)
            XCTAssertGreaterThanOrEqual(zero.frame.width, 56)
        }
    }

    // Taps what it scrolled to, so it keeps its own launch: behind the word scales the number
    // sits at the very bottom edge, counts as hittable there and swallows the tap.
    func test_inspectionForm_broodFramesArePickedWithOneTap() {
        let eight = app.buttons["broodFrames8"]
        XCTAssertTrue(scrollUntilVisible(eight))
        eight.tap()
        XCTAssertTrue(eight.isSelected, "tapping a number should select it")

        // Tapping it again clears the field
        eight.tap()
        XCTAssertFalse(eight.isSelected)
    }

    private func scrollUntilVisible(_ element: XCUIElement, maxSteps: Int = 6) -> Bool {
        for _ in 0..<maxSteps {
            if element.exists && element.isHittable { return true }
            app.swipeUp(velocity: .slow)
        }
        // Back up: several of these now share one form, so the next one may be above.
        for _ in 0..<maxSteps {
            app.swipeDown(velocity: .slow)
            if element.exists && element.isHittable { return true }
        }
        return element.appears(within: 3)
    }

    // MARK: - Helper

    private func navigateToInspectionForm() {
        XCTAssertTrue(app.staticTexts["Meadow"].appears(within: 5))
        app.staticTexts["Meadow"].tap()
        XCTAssertTrue(app.staticTexts["Hive Alpha"].appears(within: 5))
        app.staticTexts["Hive Alpha"].tap()
        XCTAssertTrue(app.buttons["New Inspection"].appears(within: 5))
        app.buttons["New Inspection"].tap()
        // On a busy CI simulator the sheet occasionally misses the first tap (it arrives while the hive detail
        // push is still settling) — retry once before failing.
        if !app.navigationBars["New Inspection"].appears(within: 5) {
            app.buttons["New Inspection"].tap()
        }
        XCTAssertTrue(app.navigationBars["New Inspection"].appears(within: 10))
    }
}
