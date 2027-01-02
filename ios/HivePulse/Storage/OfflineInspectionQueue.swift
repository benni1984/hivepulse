import Foundation

/// Prefix of the id a queued inspection carries until the server assigns a real one.
let pendingIdPrefix = "pending:"

extension InspectionOut {
    var isPending: Bool { id.hasPrefix(pendingIdPrefix) }
}

/// An inspection recorded at the apiary without a connection.
struct PendingInspection: Codable {
    let clientId: String
    let hiveId: String
    let request: InspectionCreateRequest
    let createdAt: Date
    var attempts: Int = 0
    var lastError: String?
    /// The HTTP status of the server's "no", once it said so: 403 no write access, 404 the hive
    /// is gone, otherwise the entry itself.
    var refusedStatus: Int?
    /// Changed after it was queued: an earlier attempt may have stored the older text.
    var edited: Bool?
    /// Deleted by the person. Kept until the server has no copy of it either.
    var deleted: Bool?
}

/// An entry the server does not accept as it is; the person decides what happens to it.
struct RefusedInspection: Identifiable {
    let clientId: String
    let hiveId: String
    let status: Int
    let inspection: InspectionOut
    var kind: ChangeKind = .new

    var id: String { clientId }
}

/// Inspections recorded without a connection.
///
/// The queue is the reason an inspection is never lost: the entry is written before any
/// network attempt, carries a `client_id` so a retry cannot duplicate the visit on the
/// server, and is only removed once the server confirmed it. The one exception is a refusal of
/// the first attempt, which the person still looking at the form is told about.
actor OfflineInspectionQueue {

    static let shared = OfflineInspectionQueue()

    private let store: OfflineStore
    private let service: any InspectionServiceProtocol

    private let changes: InspectionChanges
    private static let changePrefix = "change:"
    /// Server ids of what went up while the app runs: a form or a list may still hold the old one.
    private var uploaded: [String: String] = [:]


    init(store: OfflineStore = .shared, service: any InspectionServiceProtocol = InspectionAPIService(),
         changes: InspectionChanges? = nil) {
        self.store = store
        self.service = service
        self.changes = changes ?? (store === OfflineStore.shared ? .shared : InspectionChanges(store: store))
    }

    private var entries: [PendingInspection] { (try? store.pendingInspections()) ?? [] }

    /// New inspections, edits and deletions alike: one outbox to the person waiting for it.
    var count: Int { entries.count + store.allChanges().count }

    /// Everything that waits, for any hive.
    func allPending() -> [InspectionOut] { entries.filter { $0.deleted != true }.map(\.asInspection) }

    func pending(hiveId: String) -> [InspectionOut] {
        entries.filter { $0.hiveId == hiveId && $0.deleted != true }.map(\.asInspection)
    }

    func refused() -> [RefusedInspection] {
        let new: [RefusedInspection] = entries.compactMap { entry in
            entry.refusedStatus.map {
                RefusedInspection(clientId: entry.clientId, hiveId: entry.hiveId, status: $0,
                                  inspection: entry.asInspection)
            }
        }
        let changed: [RefusedInspection] = store.allChanges().compactMap { change in
            guard let status = change.refusedStatus, let shown = store.shown(change) else { return nil }
            return RefusedInspection(clientId: Self.changePrefix + change.inspectionId, hiveId: change.hiveId,
                                     status: status, inspection: shown, kind: change.deleted ? .delete : .edit)
        }
        return new + changed
    }

    /// Sends one entry again. True once the server has it; otherwise it stays where it is.
    func retry(clientId: String) async -> Bool {
        if clientId.hasPrefix(Self.changePrefix) {
            return await changes.retry(String(clientId.dropFirst(Self.changePrefix.count)))
        }
        guard let entry = entries.first(where: { $0.clientId == clientId }) else { return true }
        do {
            try await upload(entry)
            return true
        } catch {
            recordFailure(clientId: clientId, error: error)
            return false
        }
    }

    /// Changes a visit that still waits, and tries to send it.
    func edit(clientId: String, request: InspectionCreateRequest) async throws -> InspectionOut {
        guard var entry = entries.first(where: { $0.clientId == clientId }) else {
            // It went up while the form was open: the change goes to the stored one.
            if let id = uploaded[clientId], let saved = try await changes.edit(id, request: request) {
                return saved.inspection
            }
            throw APIError.notFound(NSLocalizedString("notUploaded.deleted", comment: ""))
        }
        entry = PendingInspection(
            clientId: clientId, hiveId: entry.hiveId, request: request.withClientId(clientId),
            createdAt: entry.createdAt, attempts: entry.attempts, edited: true
        )
        try store.savePending(entry)
        _ = await retry(clientId: clientId)
        return (entries.first { $0.clientId == clientId } ?? entry).asInspection
    }

    private func upload(_ entry: PendingInspection) async throws {
        let saved = try await service.create(hiveId: entry.hiveId, request: entry.request)
        store.rememberInspections([saved])
        uploaded[entry.clientId] = saved.id
        let now = entries.first { $0.clientId == entry.clientId }
        remove(clientId: entry.clientId)
        // Changed or deleted since, or an earlier attempt had stored an older text: follow up.
        if now?.deleted == true {
            _ = try? await changes.delete(saved.id)
        } else if let now, now.edited == true {
            _ = try? await changes.edit(saved.id, request: now.request)
        }
    }

    /// Only ever on the person's own word: the entry is nowhere else.
    func discard(clientId: String) async {
        if clientId.hasPrefix(Self.changePrefix) {
            await changes.discard(String(clientId.dropFirst(Self.changePrefix.count)))
            return
        }
        guard var entry = entries.first(where: { $0.clientId == clientId }) else {
            if let id = uploaded[clientId] { _ = try? await changes.delete(id) }
            return
        }
        // The server said no to it, so there is no copy anywhere else.
        if entry.refusedStatus != nil {
            remove(clientId: clientId)
            return
        }
        // An attempt whose answer got lost may have stored it: ask again, then delete.
        entry.deleted = true
        try? store.savePending(entry)
        _ = await retry(clientId: clientId)
    }

    /// Stores the entry, then tries once. Returns the server's inspection or the queued one.
    func submit(hiveId: String, request: InspectionCreateRequest) async throws -> InspectionOut {
        let clientId = request.clientId ?? UUID().uuidString
        let withId = request.withClientId(clientId)
        let entry = PendingInspection(
            clientId: clientId, hiveId: hiveId, request: withId, createdAt: Date()
        )
        var storageError: Error?
        do { try store.savePending(entry) } catch { storageError = error }

        do {
            let saved = try await service.create(hiveId: hiveId, request: withId)
            remove(clientId: clientId)
            return saved
        } catch {
            // Not stored: never claim that it is waiting. The form keeps what was typed.
            if let storageError { throw storageError }
            guard !error.isRefusal else {
                // Validation, a deleted hive, no write access: the form is still open, so say
                // so there instead of queueing what cannot be sent.
                remove(clientId: clientId)
                throw error
            }
            return entry.asInspection
        }
    }

    /// Sends everything that is waiting. Returns how many are worth another try.
    ///
    /// Nothing is removed without the server's confirmation. An entry it refuses stays where it
    /// is (it goes again with the next flush, in case access came back) and the ones behind it
    /// still go.
    @discardableResult
    func flush() async -> Int {
        let owner = store.owner
        var refused = 0
        for entry in entries {
            // Somebody else signed in meanwhile: nothing of this account goes out under theirs.
            if store.owner != owner { break }
            do {
                try await upload(entry)
            } catch {
                recordFailure(clientId: entry.clientId, error: error)
                if error.isRefusal {
                    refused += 1
                    continue
                }
                // No connection, no session, too many requests: the rest will not fare better.
                if error.isOffline || error.stopsTheUpload { break }
            }
        }
        let waiting = max(entries.count - refused, 0)
        // After the new ones: an edit never depends on them, and they are what was lost before.
        guard store.owner == owner else { return waiting }
        return waiting + (await changes.flush())
    }

    private func remove(clientId: String) {
        try? store.removePending(clientId: clientId)
    }

    private func recordFailure(clientId: String, error: Error) {
        guard var entry = entries.first(where: { $0.clientId == clientId }) else { return }
        entry.attempts += 1
        entry.lastError = error.localizedDescription
        // Deleted by the person and not accepted by the server: gone on both sides.
        if entry.deleted == true && error.isRefusal {
            remove(clientId: clientId)
            return
        }
        // A lost connection says nothing about the entry: what the server said before stands.
        if let status = error.refusedStatus { entry.refusedStatus = status }
        try? store.savePending(entry)
    }
}

extension Error {
    /// A real "no" from the server: sending the same thing again will not change the answer. An
    /// expired session, a rate limit and a server error pass with time.
    var isRefusal: Bool { refusedStatus != nil }

    var refusedStatus: Int? {
        switch self as? APIError {
        case .rejected: return 403
        case .notFound: return 404
        case .conflict: return 409
        case .validation: return 422
        default: return nil
        }
    }

    var stopsTheUpload: Bool {
        switch self as? APIError {
        case .unauthorized, .tooManyRequests: return true
        default: return false
        }
    }
}

private extension PendingInspection {
    var asInspection: InspectionOut {
        InspectionOut(
            id: pendingIdPrefix + clientId,
            hiveId: hiveId,
            date: request.date,
            queenSeen: request.queenSeen,
            queenColor: request.queenColor,
            broodFrames: request.broodFrames,
            honeyFrames: request.honeyFrames,
            mood: request.mood,
            populationStrength: request.populationStrength,
            varroaLevel: request.varroaLevel,
            varroaCount: nil,
            swarmCellsSeen: request.swarmCellsSeen,
            treatmentApplied: request.treatmentApplied,
            feedingDone: request.feedingDone,
            feedingType: request.feedingType,
            weightKg: request.weightKg,
            notes: request.notes,
            customFields: request.customFields,
            clientId: clientId,
            createdAt: createdAt
        )
    }
}
