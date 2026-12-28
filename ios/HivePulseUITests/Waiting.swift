import XCTest

extension XCUIElement {
    /// `waitForExistence`, without its first second.
    ///
    /// XCTest looks for the first time about a second after the call, also when the element is
    /// already there. With some 400 waits in this suite that was about seven minutes of every CI
    /// run (#797). Looking once first changes nothing about what is asserted: an element that is
    /// not there yet is waited for as before, and an absence still takes the whole timeout.
    @discardableResult
    func appears(within timeout: TimeInterval) -> Bool {
        exists || waitForExistence(timeout: timeout)
    }
}

extension XCTestCase {
    /// A named part of a test that looks at several things after one launch (#797): the name
    /// stands in the log and in the result bundle, so a failure says which part it was.
    func section(_ name: String, _ body: () -> Void) {
        XCTContext.runActivity(named: name) { _ in body() }
    }
}
