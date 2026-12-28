import XCTest

extension XCUIElement {
    /// `waitForExistence`, without its first second.
    ///
    /// XCTest looks for the first time about a second after the call, also when the element is
    /// already there. With some 400 waits in this suite that was about seven minutes of every CI
    /// run (#797). Looking once first changes nothing about what is asserted: an element that is
    /// not there yet is waited for as before, and an absence still takes the whole timeout.
    func appears(within timeout: TimeInterval) -> Bool {
        exists || waitForExistence(timeout: timeout)
    }
}
