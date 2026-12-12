import XCTest
@testable import HivePulse

final class ReadableWidthTests: XCTestCase {

    /// The cap must stay above every iPhone width (the widest, a Pro Max in portrait, is 440 points),
    /// or the phone layout would change; and below an iPad's, or the iPad would not be capped.
    func test_the_cap_leaves_every_iphone_alone_and_limits_an_ipad() {
        XCTAssertGreaterThan(ReadableWidth.points, 440)
        XCTAssertLessThan(ReadableWidth.points, 744) // the smallest iPad (mini) in portrait
    }

    /// Android uses the same number (`READABLE_WIDTH`, 640 dp), so the two tablets look alike.
    func test_the_cap_matches_android() {
        XCTAssertEqual(ReadableWidth.points, 640)
    }
}
