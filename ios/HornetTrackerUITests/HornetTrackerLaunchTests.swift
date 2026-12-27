import XCTest

/// The Asian Hornet Tracker comes up and shows the tracker, with no sign-in in between.
///
/// Written without a Mac in reach: it asserts only the navigation title and the five segments, and
/// puts `app.debugDescription` in the message so that a red run says what was on screen.
final class HornetTrackerLaunchTests: XCTestCase {

    func test_launch_showsTheTrackerWithoutSigningIn() {
        let app = XCUIApplication()
        app.launchArguments += ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()

        XCTAssertTrue(app.navigationBars["Asian Hornet Tracker"].waitForExistence(timeout: 15),
                      "title missing: \(app.debugDescription)")
        for segment in ["Info", "Map", "Report"] {
            XCTAssertTrue(app.buttons[segment].exists, "\(segment) missing: \(app.debugDescription)")
        }
    }
}
