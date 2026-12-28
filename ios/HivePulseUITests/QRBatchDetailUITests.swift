import XCTest

final class QRBatchDetailUITests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        super.setUp()
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments = ["-resetKeychain", "-mockQrBatch"]
        app.launch()
        openBatch()
    }

    override func tearDown() {
        app.terminate()
        super.tearDown()
    }

    func test_batchDetail_showsDownloadButtonAndTokens() {
        XCTAssertTrue(app.buttons["downloadPdfButton"].isEnabled)
        XCTAssertTrue(app.staticTexts["tok-aaaa"].appears(within: 5))
    }

    func test_batchDetail_downloadPdfDoesNotShowAnError() {
        app.buttons["downloadPdfButton"].tap()
        // The old Link-based button opened the URL without a token (rejected by the backend).
        // Now the PDF is fetched with auth and handed to Quick Look — no error alert.
        XCTAssertFalse(app.alerts["Error"].appears(within: 4))
    }

    // MARK: - Helper

    private func openBatch() {
        XCTAssertTrue(app.navigationBars["Apiaries"].appears(within: 5))
        app.buttons["qrBatchesButton"].tap()
        XCTAssertTrue(app.navigationBars["QR Batches"].appears(within: 5))
        let row = app.collectionViews.cells.firstMatch
        XCTAssertTrue(row.appears(within: 5))
        row.tap()
        XCTAssertTrue(app.buttons["downloadPdfButton"].appears(within: 5))
    }
}
