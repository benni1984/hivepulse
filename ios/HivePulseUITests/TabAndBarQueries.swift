import XCTest

/// Two queries that mean different things on an iPhone and on an iPad, and one place to keep them
/// (#581). Both were found by running the existing suites on an iPad simulator for the first time:
/// nine of the nineteen screenshot captures failed, and none of them for a reason a screenshot
/// would have shown.
extension XCUIApplication {

    /// One of the five tabs, by its label.
    ///
    /// On an iPhone the tabs live in a real `UITabBar`. From iPadOS 18 the system draws them as a
    /// floating row of its own — the elements report themselves as `_UIFloatingTabBarItemCell` —
    /// and XCUITest finds **no `TabBar` element at all**: `app.tabBars` is empty, so every query
    /// through it fails with "No matches found for Descendants matching type TabBar". Apple offers
    /// no supported way to put the bar back at the bottom.
    ///
    /// The bar is preferred where it exists, because there the query is unambiguous. The fallback
    /// is harmless on an iPhone too: a tab bar button is also a button of the application.
    func tabButton(_ label: String) -> XCUIElement {
        let bar = tabBars.firstMatch
        if bar.exists {
            return bar.buttons[label]
        }
        return buttons[label].firstMatch
    }

    /// A toolbar control, which iPadOS may have folded away.
    ///
    /// The floating tab bar takes the top row of the window, so the navigation bar gets only what
    /// is left beside the centred tab group. When the toolbar does not fit there, iPadOS moves its
    /// last items behind a "More" button — `OverflowBarButtonItem` — and says nothing. The apiary
    /// page shows three of its five items and folds `apiaryFieldsButton` and `editApiaryButton`.
    ///
    /// **The identifier does not survive the fold.** UIKit rebuilds the folded items as menu
    /// entries, and the accessibility identifier our SwiftUI toolbar set is not carried over: the
    /// first run after the overflow was handled still failed, on a menu that was open and held no
    /// `editApiaryButton`. What the entry keeps is its *label*, so a caller passes the localized
    /// one and the search falls back to it. The label is why every toolbar button needs an
    /// `accessibilityLabel` — an icon without one is a nameless entry in that menu, for a
    /// screen reader as much as for a test.
    ///
    /// Which items fold depends on the language, which is the part worth knowing: the English and
    /// Spanish legs of the store-screenshot run were green while the Polish one was not. So this
    /// is used for every toolbar item, not only the ones that happened to fail.
    ///
    /// On an iPhone the first lookup hits and nothing else happens.
    func barButton(_ identifier: String, label: String? = nil,
                   timeout: TimeInterval = 10) -> XCUIElement {
        let direct = buttons[identifier]
        if direct.waitForExistence(timeout: timeout) {
            return direct
        }

        let overflow = buttons["OverflowBarButtonItem"]
        guard overflow.exists else { return direct }
        overflow.tap()

        for candidate in foldedCandidates(identifier: identifier, label: label) {
            if candidate.waitForExistence(timeout: 2) {
                return candidate
            }
        }

        XCTFail("""
            \(identifier) is neither in the navigation bar nor in the menu iPadOS folded it into.
            Looked for the label \(label ?? "<none given>") as well.
            \(debugDescription)
            """)
        return direct
    }

    /// Everything the folded entry could be called, most precise first. The identifier is tried
    /// first in case a future iPadOS does carry it over; `.any` because the entry is a menu item
    /// on one system version and a button on another, and the test should not have to know which.
    private func foldedCandidates(identifier: String, label: String?) -> [XCUIElement] {
        var candidates = [
            buttons[identifier],
            descendants(matching: .any).matching(identifier: identifier).firstMatch,
        ]
        guard let label else { return candidates }
        candidates += [
            menuItems[label],
            buttons[label],
            descendants(matching: .any)
                .matching(NSPredicate(format: "label == %@", label)).firstMatch,
        ]
        return candidates
    }
}
