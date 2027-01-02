import Foundation

/// An edit or a deletion of an inspection the server already has, not yet confirmed (#898).
struct PendingChange: Codable {
    let inspectionId: String
    let hiveId: String
    let deleted: Bool
    /// The inspection as the person saw it when they changed it, as JSON.
    var base: Data
    /// The fields they changed, as JSON; a cleared one is there with a null.
    var changes: Data
    let createdAt: Date
    var refusedStatus: Int?
}

enum ChangeKind { case new, edit, delete }

/// The same rules as the Android app's `InspectionChanges.kt`; both run `merge_cases.json`.
enum InspectionMerge {
    typealias Object = [String: Any]

    private static let editable = [
        "date", "queen_seen", "queen_color", "brood_frames", "honey_frames", "mood",
        "population_strength", "varroa_level", "swarm_cells_seen", "treatment_applied",
        "feeding_done", "feeding_type", "weight_kg", "notes",
    ]
    private static let custom = "custom_fields"
    private static let notesLimit = 2000

    static func object(_ data: Data) -> Object {
        (try? JSONSerialization.jsonObject(with: data)) as? Object ?? [:]
    }

    static func data(_ object: Object) -> Data {
        (try? JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])) ?? Data("{}".utf8)
    }

    private static func field(_ object: Object, _ name: String) -> Any { object[name] ?? NSNull() }

    private static func fields(_ object: Object) -> Object { object[custom] as? Object ?? [:] }

    static func same(_ a: Any, _ b: Any) -> Bool { NSArray(object: a).isEqual(to: [b]) }

    static func changes(from base: Object, to mine: Object) -> Object {
        var out: Object = [:]
        for name in editable where !same(field(base, name), field(mine, name)) {
            out[name] = field(mine, name)
        }
        let before = fields(base), after = fields(mine)
        if Set(before.keys).union(after.keys).contains(where: { !same(field(before, $0), field(after, $0)) }) {
            out[custom] = after
        }
        return out
    }

    static func apply(_ changes: Object, to base: Object) -> Object {
        base.merging(changes) { _, new in new }
    }

    /// Different fields merge, two texts in the notes are both kept, and the same field changed
    /// twice is a conflict.
    static func merge(base: Object, changes: Object, current: Object) -> (changes: Object, conflict: Bool) {
        var out: Object = [:]
        var conflict = false
        for (name, mine) in changes where name != custom {
            let theirs = field(current, name)
            if same(theirs, mine) { continue }
            if same(theirs, field(base, name)) {
                out[name] = mine
            } else if name == "notes", let text = mine as? String {
                let both = (theirs as? String).map { "\($0)\n\n\(text)" } ?? text
                if both.unicodeScalars.count <= notesLimit {
                    out[name] = both
                } else {
                    out[name] = mine
                    conflict = true
                }
            } else {
                out[name] = mine
                conflict = true
            }
        }
        if let mine = changes[custom] as? Object {
            let before = fields(base), theirs = fields(current)
            var merged = theirs
            for key in Set(before.keys).union(mine.keys) where !same(field(before, key), field(mine, key)) {
                if !same(field(theirs, key), field(before, key)) && !same(field(theirs, key), field(mine, key)) {
                    conflict = true
                }
                merged[key] = field(mine, key)
            }
            if !same(merged, theirs) { out[custom] = merged }
        }
        return (out, conflict)
    }
}

/// What the server answers to an edit: stored, or changed by somebody else in the meantime.
enum InspectionPutResult {
    case saved(InspectionOut)
    /// The inspection as it is now, as JSON.
    case conflict(current: Data)
}

protocol InspectionChangeAPI {
    func put(_ id: String, body: Data) async throws -> InspectionPutResult
    /// Succeeds when the inspection is gone, whoever removed it.
    func remove(_ id: String) async throws
}

extension InspectionAPIService: InspectionChangeAPI {
    func put(_ id: String, body: Data) async throws -> InspectionPutResult {
        try await APIClient.shared.putInspection(id, body: body)
    }

    func remove(_ id: String) async throws {
        try await APIClient.shared.deleteIfPresent("inspections/\(id)")
    }
}

/// Edits and deletions of inspections the server already has. Like the new ones they are written
/// down before any network attempt and removed only once the server confirmed them.
actor InspectionChanges {

    static let shared = InspectionChanges()

    struct Saved {
        let inspection: InspectionOut
        /// It did not reach the server and goes up later.
        let queued: Bool
    }

    private struct StillChanging: Error {}

    private let store: OfflineStore
    private let api: any InspectionChangeAPI

    init(store: OfflineStore = .shared, api: any InspectionChangeAPI = InspectionAPIService()) {
        self.store = store
        self.api = api
    }

    /// Nil when this phone has no copy to compare with; the caller then asks the server itself.
    func edit(_ id: String, request: InspectionCreateRequest) async throws -> Saved? {
        let earlier = store.pendingChange(id)
        if earlier?.deleted == true { return nil }
        guard let baseData = earlier?.base ?? store.inspectionJSON(id: id),
              let original = store.inspection(json: baseData) else { return nil }
        let base = InspectionMerge.object(baseData)
        let mine = InspectionMerge.object((try? JSONEncoder().encode(request)) ?? Data())
        let changes = InspectionMerge.changes(from: base, to: mine)
        if changes.isEmpty {
            store.removeChange(id)
            return Saved(inspection: original, queued: false)
        }
        let entry = PendingChange(
            inspectionId: id, hiveId: original.hiveId, deleted: false, base: baseData,
            changes: InspectionMerge.data(changes), createdAt: earlier?.createdAt ?? Date()
        )
        try store.saveChange(entry)
        do {
            guard let saved = try await send(entry) else { return nil }
            return Saved(inspection: saved, queued: false)
        } catch {
            var stored = store.pendingChange(id) ?? entry
            let shown = store.shown(stored) ?? original
            if stored.refusedStatus != nil { return Saved(inspection: shown, queued: false) }
            guard let status = error.refusedStatus else { return Saved(inspection: shown, queued: true) }
            // The form is still open and keeps what was typed, unless an earlier edit made
            // without a connection would go with it.
            if earlier == nil {
                store.removeChange(id)
                throw error
            }
            stored.refusedStatus = status
            try? store.saveChange(stored)
            return Saved(inspection: shown, queued: false)
        }
    }

    /// True: queued. False: gone on the server. Nil: no copy here, the caller asks the server.
    func delete(_ id: String) async throws -> Bool? {
        let earlier = store.pendingChange(id)
        guard let base = earlier?.base ?? store.inspectionJSON(id: id),
              let original = store.inspection(json: base) else { return nil }
        let entry = PendingChange(
            inspectionId: id, hiveId: original.hiveId, deleted: true, base: base,
            changes: Data("{}".utf8), createdAt: earlier?.createdAt ?? Date()
        )
        try store.saveChange(entry)
        do {
            _ = try await send(entry)
            return false
        } catch {
            guard error.isRefusal else { return true }
            if let earlier { try? store.saveChange(earlier) } else { store.removeChange(id) }
            throw error
        }
    }

    /// The person's decision after a conflict: send it, over what the server has by now.
    func retry(_ id: String) async -> Bool {
        guard let entry = store.pendingChange(id) else { return true }
        do {
            _ = try await send(entry)
            return true
        } catch {
            if let status = error.refusedStatus, status != 409 {
                var stored = store.pendingChange(id) ?? entry
                stored.refusedStatus = status
                try? store.saveChange(stored)
            }
            return false
        }
    }

    func discard(_ id: String) {
        store.removeChange(id)
    }

    /// Sends what is waiting and returns how many are worth another try.
    func flush() async -> Int {
        let owner = store.owner
        for entry in store.allChanges() {
            if store.owner != owner { break }
            // Sending a conflict again by itself would overwrite the other side: only on request.
            if entry.refusedStatus == 409 { continue }
            do {
                _ = try await send(entry)
            } catch {
                if let status = error.refusedStatus {
                    guard var stored = store.pendingChange(entry.inspectionId) else { continue }
                    stored.refusedStatus = status
                    try? store.saveChange(stored)
                } else if error.isOffline || error.stopsTheUpload {
                    break
                }
            }
        }
        return store.allChanges().filter { $0.refusedStatus == nil }.count
    }

    /// Nil for a deletion. A conflict is stored as such and thrown.
    private func send(_ entry: PendingChange) async throws -> InspectionOut? {
        let id = entry.inspectionId
        if entry.deleted {
            try await api.remove(id)
            store.forgetInspection(id: id)
            store.removeChange(id)
            return nil
        }
        var base = InspectionMerge.object(entry.base)
        var changes = InspectionMerge.object(entry.changes)
        for _ in 0..<3 {
            var body = changes
            if let version = base["version"] { body["base_version"] = version }
            switch try await api.put(id, body: InspectionMerge.data(body)) {
            case .saved(let saved):
                store.rememberInspections([saved])
                store.removeChange(id)
                return saved
            case .conflict(let current):
                let theirs = InspectionMerge.object(current)
                let merged = InspectionMerge.merge(base: base, changes: changes, current: theirs)
                let now = store.inspection(json: current)
                if let now { store.rememberInspections([now]) }
                base = theirs
                changes = merged.changes
                if changes.isEmpty {
                    store.removeChange(id)
                    return now
                }
                var updated = entry
                updated.base = current
                updated.changes = InspectionMerge.data(changes)
                updated.refusedStatus = merged.conflict ? 409 : nil
                try store.saveChange(updated)
                if merged.conflict { throw APIError.conflict("") }
            }
        }
        // Somebody keeps editing it: try again later.
        throw StillChanging()
    }
}
