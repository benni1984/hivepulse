import XCTest
import UIKit
@testable import HivePulse

/// The guided tour points at the real control, and for the five tabs that control belongs to UIKit:
/// a `tabItem` label is not a live view that could measure itself. `TabBarLocator` therefore reads
/// the slot off the bar, and the arithmetic it used to do — the bar's width split evenly by five —
/// is an iPhone assumption. These tests pin the difference, because it cannot be seen in a
/// simulator screenshot: a spotlight 200 points left of the button still looks like a spotlight.
@MainActor
final class TabBarLocatorTests: XCTestCase {

    /// A bar the way an iPhone draws it: the five buttons fill it edge to edge.
    private let phoneBar = CGRect(x: 0, y: 790, width: 393, height: 83)
    private var phoneButtons: [CGRect] {
        let width = phoneBar.width / 5
        return (0..<5).map {
            CGRect(x: phoneBar.minX + width * CGFloat($0), y: phoneBar.minY + 8,
                   width: width, height: 49)
        }
    }

    /// A bar the way an iPad draws it: as wide as the screen, with the five buttons as a group in
    /// the middle. Everything to the left and right of that group is chrome.
    private let padBar = CGRect(x: 0, y: 1300, width: 1024, height: 65)
    private var padButtons: [CGRect] {
        let buttonWidth: CGFloat = 85
        let group = buttonWidth * 5
        let start = padBar.midX - group / 2          // 299.5
        return (0..<5).map {
            CGRect(x: start + buttonWidth * CGFloat($0), y: padBar.minY + 6,
                   width: buttonWidth, height: 50)
        }
    }

    // MARK: - The iPhone, which was always right

    func test_onAPhoneBar_eachSlotSitsOnItsButton() throws {
        for index in 0..<5 {
            let slot = try XCTUnwrap(
                TabBarLocator.slot(ofTab: index, of: 5, bar: phoneBar, buttons: phoneButtons)
            )
            XCTAssertEqual(slot.minX, phoneButtons[index].minX, accuracy: 0.01,
                           "tab \(index) should start where its button starts")
        }
    }

    // MARK: - The iPad, which the even split got wrong

    func test_onAPadBar_theFirstSlotIsOnTheButtonAndNotAtTheLeftEdge() throws {
        let slot = try XCTUnwrap(
            TabBarLocator.slot(ofTab: 0, of: 5, bar: padBar, buttons: padButtons)
        )

        XCTAssertEqual(slot.minX, padButtons[0].minX, accuracy: 0.01)
        // What the old arithmetic would have returned: the leftmost fifth of a 1024 point bar,
        // which on an iPad contains no button at all.
        XCTAssertGreaterThan(slot.minX, padBar.width / 5,
                             "the first tab sits past the first fifth of an iPad bar")
    }

    func test_onAPadBar_everySlotCoversItsOwnButtonAndNoOther() throws {
        for index in 0..<5 {
            let slot = try XCTUnwrap(
                TabBarLocator.slot(ofTab: index, of: 5, bar: padBar, buttons: padButtons)
            )
            XCTAssertTrue(slot.insetBy(dx: 0.5, dy: 0).intersects(padButtons[index]),
                          "tab \(index) must light up its own button")
            for other in 0..<5 where other != index {
                XCTAssertFalse(slot.insetBy(dx: 0.5, dy: 0).intersects(padButtons[other]),
                               "tab \(index) must not reach into tab \(other)")
            }
        }
    }

    // MARK: - The height is the bar's, on purpose

    func test_theSlotIsAsTallAsTheBar_notAsTallAsTheButton() throws {
        let slot = try XCTUnwrap(
            TabBarLocator.slot(ofTab: 2, of: 5, bar: padBar, buttons: padButtons)
        )

        // The shade cuts around the whole slot the finger aims at, which is taller than the icon
        // and its label; a hole the size of the button alone leaves a lit rim nobody can tap.
        XCTAssertEqual(slot.height, padBar.height, accuracy: 0.01)
        XCTAssertEqual(slot.minY, padBar.minY, accuracy: 0.01)
        XCTAssertGreaterThan(slot.height, padButtons[2].height)
    }

    // MARK: - When UIKit gives us nothing usable

    func test_withNoButtons_itFallsBackToTheEvenSplit() throws {
        let slot = try XCTUnwrap(
            TabBarLocator.slot(ofTab: 1, of: 5, bar: phoneBar, buttons: [])
        )

        XCTAssertEqual(slot.width, phoneBar.width / 5, accuracy: 0.01)
        XCTAssertEqual(slot.minX, phoneBar.width / 5, accuracy: 0.01)
    }

    func test_withAnUnexpectedNumberOfButtons_itFallsBackToTheEvenSplit() throws {
        // UIKit hands us whatever it has. Four buttons for five tabs means the search picked up
        // something that is not a tab, or missed one -- either way the mapping is a guess and the
        // even split is the honest answer.
        let slot = try XCTUnwrap(
            TabBarLocator.slot(ofTab: 0, of: 5, bar: padBar, buttons: Array(padButtons.prefix(4)))
        )

        XCTAssertEqual(slot.minX, padBar.minX, accuracy: 0.01)
        XCTAssertEqual(slot.width, padBar.width / 5, accuracy: 0.01)
    }

    func test_aZeroWidthButtonFallsBackRatherThanReturningAnEmptySlot() throws {
        var buttons = padButtons
        buttons[3] = CGRect(x: buttons[3].minX, y: buttons[3].minY, width: 0, height: 50)

        let slot = try XCTUnwrap(
            TabBarLocator.slot(ofTab: 3, of: 5, bar: padBar, buttons: buttons)
        )

        XCTAssertGreaterThan(slot.width, 0, "an empty rectangle would cut no hole at all")
    }

    // MARK: - Nothing to point at

    func test_anIndexOutsideTheTabsIsNil() {
        XCTAssertNil(TabBarLocator.slot(ofTab: -1, of: 5, bar: phoneBar, buttons: phoneButtons))
        XCTAssertNil(TabBarLocator.slot(ofTab: 5, of: 5, bar: phoneBar, buttons: phoneButtons))
    }

    func test_aBarWithNoSizeIsNil() {
        // The bar exists but has not been laid out yet. Returning a zero rectangle here made the
        // overlay draw a hole of nothing over the whole screen.
        let flat = CGRect(x: 0, y: 790, width: 0, height: 83)
        XCTAssertNil(TabBarLocator.slot(ofTab: 0, of: 5, bar: flat, buttons: []))

        let thin = CGRect(x: 0, y: 790, width: 393, height: 0)
        XCTAssertNil(TabBarLocator.slot(ofTab: 0, of: 5, bar: thin, buttons: []))
    }

    func test_zeroTabsIsNil() {
        XCTAssertNil(TabBarLocator.slot(ofTab: 0, of: 0, bar: phoneBar, buttons: []))
    }
}
