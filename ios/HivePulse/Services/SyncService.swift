import Foundation

protocol SnapshotSource {
    func snapshot(cursor: String?) async throws -> SyncSnapshot
}

struct APISnapshotSource: SnapshotSource {
    func snapshot(cursor: String?) async throws -> SyncSnapshot {
        var path = "sync/snapshot"
        if let cursor,
           let encoded = cursor.addingPercentEncoding(withAllowedCharacters: .alphanumerics) {
            path += "?cursor=\(encoded)"
        }
        return try await APIClient.shared.get(path)
    }
}

/// Keeps the local database equal to the server (`GET /sync/snapshot`, #882). What the server no
/// longer lists was deleted or is no longer shared, so it goes here too. What has not been uploaded
/// lives in its own table and is never touched.
actor SyncService {

    static let shared = SyncService()

    static let maxAge: TimeInterval = 5 * 60
    private static let attempts = 3
    /// A server that never stops handing out pages must not keep the phone reading for ever.
    private static let maxPages = 1000

    private let store: OfflineStore
    private let source: any SnapshotSource
    private let writes: WriteTracker
    private let signedIn: () -> Bool
    private var running: Task<Bool, Never>?

    init(store: OfflineStore = .shared,
         source: any SnapshotSource = APISnapshotSource(),
         writes: WriteTracker = .shared,
         signedIn: @escaping () -> Bool = { KeychainService.shared.accessToken != nil }) {
        self.store = store
        self.source = source
        self.writes = writes
        self.signedIn = signedIn
    }

    /// `sync()`, unless the copy is younger than `maxAge`.
    @discardableResult
    func syncIfStale() async -> Bool {
        // Signed out there is nothing to ask for, and no database to open for it.
        guard signedIn() else { return false }
        if let last = store.lastSyncedAt(), (0..<Self.maxAge).contains(Date().timeIntervalSince(last)) {
            return false
        }
        return await sync()
    }

    /// True when the local copy was replaced. It never fails loudly: a sync that does not work
    /// leaves the copy as it was, and the screens say for themselves what they could not load.
    @discardableResult
    func sync() async -> Bool {
        // Whoever asks while one is under way gets its answer.
        if let running { return await running.value }
        let task = Task { await self.run() }
        running = task
        let done = await task.value
        running = nil
        return done
    }

    private func run() async -> Bool {
        guard signedIn() else { return false }
        for _ in 0..<Self.attempts {
            // The account may change while the pages come in; nothing of one goes to another.
            let generation = store.generation
            let mark = writes.mark()
            guard let pages = try? await read() else { return false }
            guard writes.quiet(since: mark) else { continue }
            return store.replaceAll(pages, syncedAt: Date(), ifGeneration: generation)
        }
        return false
    }

    private func read() async throws -> [SyncSnapshot]? {
        var pages: [SyncSnapshot] = []
        var cursor: String?
        repeat {
            guard pages.count < Self.maxPages else { return nil }
            let page = try await source.snapshot(cursor: cursor)
            pages.append(page)
            cursor = page.nextCursor.flatMap { $0.isEmpty ? nil : $0 }
        } while cursor != nil
        return pages
    }
}
