import SwiftUI

/// What the line above the list says: how old the local copy is and what still waits.
@MainActor
final class SyncStatusModel: ObservableObject {
    @Published private(set) var syncedAt: Date?
    @Published private(set) var pending = 0
    /// How many of the waiting entries the server does not accept as they are.
    @Published private(set) var refused = 0

    private let store: OfflineStore
    private let sync: SyncService

    init(store: OfflineStore = .shared, sync: SyncService = .shared) {
        self.store = store
        self.sync = sync
    }

    /// `force` is for pull-to-refresh, which asks however fresh the copy is.
    func load(force: Bool = false) async {
        show()
        let replaced: Bool
        if force {
            replaced = await sync.sync()
        } else {
            replaced = await sync.syncIfStale()
        }
        if replaced { show() }
    }

    private func show() {
        syncedAt = store.lastSyncedAt()
        let waiting = (try? store.pendingInspections()) ?? []
        pending = waiting.count
        refused = waiting.filter { $0.refusedStatus != nil }.count
    }

    var text: String? {
        var parts: [String] = []
        if let syncedAt {
            parts.append(String(format: NSLocalizedString("sync.asOf", comment: ""), Self.time(syncedAt)))
        }
        if pending > 0 {
            parts.append(String(format: NSLocalizedString("sync.notUploaded", comment: ""), pending))
        }
        return parts.isEmpty ? nil : parts.joined(separator: " · ")
    }

    /// The time of day for a copy from today, the date with it for an older one.
    static func time(_ date: Date, now: Date = Date()) -> String {
        Calendar.current.isDate(date, inSameDayAs: now)
            ? date.formatted(date: .omitted, time: .shortened)
            : date.formatted(date: .numeric, time: .shortened)
    }
}
