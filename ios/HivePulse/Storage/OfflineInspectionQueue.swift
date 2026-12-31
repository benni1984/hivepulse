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

    init(store: OfflineStore = .shared, service: any InspectionServiceProtocol = InspectionAPIService()) {
        self.store = store
        self.service = service
    }

    private func load() throws -> [PendingInspection] {
        try store.loadPreserving([PendingInspection].self, for: OfflineStore.Key.pendingInspections) ?? []
    }

    /// Reads, changes and writes in one go. Writes nothing when the file cannot be read.
    private func update(_ change: ([PendingInspection]) -> [PendingInspection]) throws {
        try store.saveOrThrow(change(try load()), for: OfflineStore.Key.pendingInspections)
    }

    private var entries: [PendingInspection] { (try? load()) ?? [] }

    var count: Int { entries.count }

    func pending(hiveId: String) -> [InspectionOut] {
        entries.filter { $0.hiveId == hiveId }.map(\.asInspection)
    }

    /// Stores the entry, then tries once. Returns the server's inspection or the queued one.
    func submit(hiveId: String, request: InspectionCreateRequest) async throws -> InspectionOut {
        let clientId = request.clientId ?? UUID().uuidString
        let withId = request.withClientId(clientId)
        let entry = PendingInspection(
            clientId: clientId, hiveId: hiveId, request: withId, createdAt: Date()
        )
        var storageError: Error?
        do { try update { $0 + [entry] } } catch { storageError = error }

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
        var refused = 0
        for entry in entries {
            do {
                _ = try await service.create(hiveId: entry.hiveId, request: entry.request)
                remove(clientId: entry.clientId)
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
        return max(entries.count - refused, 0)
    }

    func clear() {
        store.remove(OfflineStore.Key.pendingInspections)
    }

    private func remove(clientId: String) {
        try? update { $0.filter { $0.clientId != clientId } }
    }

    private func recordFailure(clientId: String, error: Error) {
        try? update { entries in
            entries.map { entry in
                guard entry.clientId == clientId else { return entry }
                var updated = entry
                updated.attempts += 1
                updated.lastError = error.localizedDescription
                return updated
            }
        }
    }
}

private extension Error {
    /// A real "no" from the server: sending the same thing again will not change the answer. An
    /// expired session, a rate limit and a server error pass with time.
    var isRefusal: Bool {
        switch self as? APIError {
        case .rejected, .notFound, .conflict, .validation: return true
        default: return false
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
