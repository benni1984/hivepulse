import XCTest
@testable import HivePulse

final class ApiarySplitViewTests: XCTestCase {

    func test_anApiaryThatLeavesTheListIsGone() {
        XCTAssertTrue(paneSelectionGone(selectedId: "a", wasListed: true, listedIds: ["b", "c"]))
    }

    func test_theLastApiaryDeletedLeavesAnEmptyList() {
        XCTAssertTrue(paneSelectionGone(selectedId: "a", wasListed: true, listedIds: []))
    }

    func test_anApiaryStillInTheListStays() {
        XCTAssertFalse(paneSelectionGone(selectedId: "a", wasListed: true, listedIds: ["a", "b"]))
    }

    /// A list that has not arrived yet (or failed) must not empty the column.
    func test_anApiaryNeverListedIsNotGone() {
        XCTAssertFalse(paneSelectionGone(selectedId: "a", wasListed: false, listedIds: []))
    }

    func test_nothingChosenIsNeverGone() {
        XCTAssertFalse(paneSelectionGone(selectedId: nil, wasListed: true, listedIds: []))
    }
}
