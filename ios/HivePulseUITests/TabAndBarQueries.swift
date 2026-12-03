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
    /// list lost `beekeepingYearButton` that way and the apiary page lost `editApiaryButton`.
    ///
    /// It depends on the language, which is the part worth knowing: the English and Spanish legs
    /// of the store-screenshot run were green while the Polish one was not. So this is used for
    /// every toolbar item, not only the two that happened to fail.
    ///
    /// On an iPhone the first lookup hits and nothing else happens.
    func barButton(_ identifier: String, timeout: TimeInterval = 10) -> XCUIElement {
        let direct = buttons[identifier]
        if direct.waitForExistence(timeout: timeout) {
            return direct
        }
        let overflow = buttons["OverflowBarButtonItem"]
        guard overflow.exists else { return direct }
        overflow.tap()
        let folded = buttons[identifier]
        _ = folded.waitForExistence(timeout: timeout)
        return folded
    }
}
