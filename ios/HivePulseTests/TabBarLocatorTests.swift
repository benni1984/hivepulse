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

    private let phoneWindow = CGRect(x: 0, y: 0, width: 393, height: 873)

    /// A row the way an iPad draws it — and these are not invented numbers. They are read off the
    /// accessibility hierarchy of the iPad Pro 13" simulator in CI: the row spans the window and
    /// sits at the *top* of it, the five buttons are a group in the middle, and each is as wide as
    /// its own label rather than a fifth of anything. Everything left and right of the group is
    /// chrome.
    private let padWindow = CGRect(x: 0, y: 0, width: 1032, height: 1376)
    private let padBar = CGRect(x: 0, y: 32, width: 1032, height: 44)
    private let padButtons = [
        CGRect(x: 284.0, y: 36, width: 95.5, height: 36),    // Apiaries
        CGRect(x: 379.5, y: 36, width: 71.0, height: 36),    // Scan
        CGRect(x: 450.5, y: 36, width: 95.0, height: 36),    // Hornets
        CGRect(x: 545.5, y: 36, width: 105.5, height: 36),   // Members
        CGRect(x: 651.0, y: 36, width: 97.0, height: 36),    // Settings
    ]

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

    // MARK: - Finding the row at all, which an iPad made a question (#581)

    /// On an iPad there is no `UITabBar` in the window: iPadOS draws the tabs as a row of its own.
    /// It has no public class to ask for, so it is recognised by its shape — and a search that
    /// walks the whole window has to be told what is *not* the tabs, or a tour step ends up
    /// pointing at the first toolbar it meets.

    func test_theRealIPadRowIsRecognisedAsTheTabs() {
        XCTAssertTrue(TabBarLocator.looksLikeATabRow(
            row: padBar, buttons: padButtons, window: padWindow, count: 5))
    }

    func test_thePhoneBarIsRecognisedAsTheTabs() {
        XCTAssertTrue(TabBarLocator.looksLikeATabRow(
            row: phoneBar, buttons: phoneButtons, window: phoneWindow, count: 5))
    }

    func test_fiveIconsInTheMiddleOfTheScreenAreNotTheTabs() {
        // A row of controls in the content: the one thing a shape test must not take for a tab
        // bar. The tabs sit at an edge of the window on both idioms.
        let middle = CGRect(x: 0, y: 600, width: 1032, height: 44)
        let buttons = (0..<5).map {
            CGRect(x: 284 + 95 * CGFloat($0), y: 604, width: 95, height: 36)
        }

        XCTAssertFalse(TabBarLocator.looksLikeATabRow(
            row: middle, buttons: buttons, window: padWindow, count: 5))
    }

    func test_aNarrowGroupOfFiveIsNotTheTabs() {
        // A segmented control at the top of a screen. The tabs' row spans the window even when
        // the buttons in it do not.
        let narrow = CGRect(x: 300, y: 40, width: 400, height: 32)
        let buttons = (0..<5).map {
            CGRect(x: 304 + 78 * CGFloat($0), y: 44, width: 78, height: 24)
        }

        XCTAssertFalse(TabBarLocator.looksLikeATabRow(
            row: narrow, buttons: buttons, window: padWindow, count: 5))
    }

    func test_aColumnOfFiveIsNotTheTabs() {
        let column = CGRect(x: 0, y: 32, width: 1032, height: 300)
        let buttons = (0..<5).map {
            CGRect(x: 40, y: 40 + 56 * CGFloat($0), width: 200, height: 44)
        }

        XCTAssertFalse(TabBarLocator.looksLikeATabRow(
            row: column, buttons: buttons, window: padWindow, count: 5))
    }

    func test_fourControlsAreNotFiveTabs() {
        XCTAssertFalse(TabBarLocator.looksLikeATabRow(
            row: padBar, buttons: Array(padButtons.prefix(4)), window: padWindow, count: 5))
    }

    func test_aControlReachingOutsideTheRowMeansItIsNotTheRow() {
        // The container holds something besides the tabs, so its bounds are not a tab bar's and
        // the even split over them would be meaningless.
        var buttons = padButtons
        buttons[4] = CGRect(x: 1100, y: 36, width: 97, height: 36)

        XCTAssertFalse(TabBarLocator.looksLikeATabRow(
            row: padBar, buttons: buttons, window: padWindow, count: 5))
    }

    func test_overlappingControlsAreNotTheTabs() {
        var buttons = padButtons
        buttons[2] = CGRect(x: 300, y: 36, width: 95, height: 36)
        buttons.sort { $0.minX < $1.minX }   // the search sorts before asking

        XCTAssertFalse(TabBarLocator.looksLikeATabRow(
            row: padBar, buttons: buttons, window: padWindow, count: 5))
    }
}
