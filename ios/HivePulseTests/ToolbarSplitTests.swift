import SwiftUI
import UIKit
import XCTest
@testable import HivePulse

/// Only one of the four combinations splits the toolbar, and each of the other three is a real
/// device somebody uses (#581).
final class ToolbarSplitTests: XCTestCase {

    func test_aWideIPadSplitsTheToolbar() {
        XCTAssertTrue(ToolbarSplit.splits(idiom: .pad, horizontalSizeClass: .regular))
    }

    /// An iPad app in a narrow split view gets the old bottom tab bar back, and with it the whole
    /// navigation bar — there is nothing to work around.
    func test_aNarrowIPadDoesNot() {
        XCTAssertFalse(ToolbarSplit.splits(idiom: .pad, horizontalSizeClass: .compact))
    }

    /// A Pro Max in landscape reports a regular width and keeps its tab bar at the bottom. Asking
    /// the size class alone would have moved its icons for no reason.
    func test_anIPhoneDoesNotEvenAtARegularWidth() {
        XCTAssertFalse(ToolbarSplit.splits(idiom: .phone, horizontalSizeClass: .regular))
        XCTAssertFalse(ToolbarSplit.splits(idiom: .phone, horizontalSizeClass: .compact))
    }

    /// Before the first layout there is no size class at all.
    func test_anUnknownWidthDoesNot() {
        XCTAssertFalse(ToolbarSplit.splits(idiom: .pad, horizontalSizeClass: nil))
        XCTAssertFalse(ToolbarSplit.splits(idiom: .unspecified, horizontalSizeClass: nil))
    }
}
