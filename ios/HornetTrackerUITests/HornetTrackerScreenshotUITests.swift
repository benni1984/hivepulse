import XCTest

/// Takes the App Store pictures of the Asian Hornet Tracker, one per segment.
///
/// Run by `hornets-ios-store-screenshots.yml` once per language and device family. The app answers
/// from fixed data (`-mockStoreData`), so a picture shows the same thing every week and no
/// stranger's position. The segments are tapped by position, not by name: the name changes with the
/// language and this is the one test that runs in all five.
///
/// Written without a Mac in reach, so every assertion carries `app.debugDescription`.
final class HornetTrackerScreenshotUITests: XCTestCase {

    private let languages: [String: String] = [
        "en": "en_US", "de": "de_DE", "fr": "fr_FR", "es": "es_ES", "pl": "pl_PL",
    ]

    /// The language this run photographs, from SCREENSHOT_LANG (the workflow passes
    /// TEST_RUNNER_SCREENSHOT_LANG); English when unset.
    private var language: String {
        let value = ProcessInfo.processInfo.environment["SCREENSHOT_LANG"] ?? "en"
        XCTAssertNotNil(languages[value], "SCREENSHOT_LANG=\(value) is not one of the five store languages")
        return languages[value] != nil ? value : "en"
    }

    /// The five segments of the tracker, in the order the screens are mounted, with the name each
    /// picture gets. The order is the order of the listing.
    private let pictures = ["01-info", "02-report", "03-community", "04-traps"]

    /// The segment each picture comes from. The map (segment 1) is left out: a simulator on a CI
    /// runner has no tiles, and a drawn stand-in is not a picture of the app in use.
    private let segmentOf = [0, 2, 3, 4]

    func test_capture_every_segment() {
        let app = XCUIApplication()
        app.launchArguments += ["-mockStoreData",
                                "-AppleLanguages", "(\(language))",
                                "-AppleLocale", languages[language] ?? "en_US"]
        app.launch()

        let control = app.segmentedControls.firstMatch
        XCTAssertTrue(control.waitForExistence(timeout: 20), "no segmented control: \(app.debugDescription)")
        let segments = control.buttons
        XCTAssertEqual(segments.count, 5, "segments: \(app.debugDescription)")

        for (index, name) in pictures.enumerated() {
            segments.element(boundBy: segmentOf[index]).tap()
            Thread.sleep(forTimeInterval: 2.5)
            switch name {
            case "02-report":
                // The second half of the report form (nest) has more to show than the first.
                let kinds = app.segmentedControls.element(boundBy: 1)
                if kinds.waitForExistence(timeout: 5) { kinds.buttons.element(boundBy: 1).tap() }
                Thread.sleep(forTimeInterval: 1.5)
            case "04-traps":
                // The first card is "traps near me"; the fixed location opens its list.
                let card = app.scrollViews.buttons.firstMatch
                XCTAssertTrue(card.waitForExistence(timeout: 5), "no trap card: \(app.debugDescription)")
                card.tap()
                Thread.sleep(forTimeInterval: 2.5)
            default:
                break
            }
            snap(name)
        }
    }

    private func snap(_ name: String) {
        let screenshot = XCUIScreen.main.screenshot()
        let attachment = XCTAttachment(screenshot: screenshot)
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)

        guard let dir = ProcessInfo.processInfo.environment["SCREENSHOT_DIR"], !dir.isEmpty else { return }
        let folder = URL(fileURLWithPath: dir).appendingPathComponent(language)
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        try? screenshot.pngRepresentation.write(to: folder.appendingPathComponent("\(name).png"))
    }
}
