import Foundation

/// Says whether anything was changed on the server while a sync was reading it. Such a reading may
/// lack the new object, and replacing the local copy with it would take that object for deleted.
final class WriteTracker: @unchecked Sendable {

    static let shared = WriteTracker()

    private let lock = NSLock()
    private var changes = 0
    private var running = 0
    private var syncedMark = 0

    func begin() {
        lock.withLock {
            changes += 1
            running += 1
        }
    }

    func end() {
        lock.withLock {
            changes += 1
            running -= 1
        }
    }

    /// A mark to hand to `quiet(since:)` later.
    func mark() -> Int { lock.withLock { changes } }

    func quiet(since mark: Int) -> Bool {
        lock.withLock { running == 0 && changes == mark }
    }

    /// The local copy now holds everything up to `mark`.
    func synced(_ mark: Int) {
        lock.withLock { syncedMark = mark }
    }

    /// False once something was changed on the server that no sync has brought back yet.
    var reflected: Bool {
        lock.withLock { running == 0 && changes == syncedMark }
    }

    /// Reading, signing in and renewing a token change nothing a snapshot holds.
    static func isChange(_ request: URLRequest) -> Bool {
        request.httpMethod != "GET" && request.url?.pathComponents.contains("auth") != true
    }
}
