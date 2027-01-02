import Foundation

protocol HomeServiceProtocol {
    func home() async throws -> HomeSummary
    /// The summary worked out from the local copy; nil until a sync filled it.
    func local() async -> HomeSummary?
}

extension HomeServiceProtocol {
    func local() async -> HomeSummary? { nil }
}

/// The server's answer wins; without a connection the summary is worked out from the local copy (#882).
struct HomeService: HomeServiceProtocol {
    private let client = APIClient.shared
    private let store: OfflineStore
    private let queue: OfflineInspectionQueue

    init(store: OfflineStore = .shared, queue: OfflineInspectionQueue = .shared) {
        self.store = store
        self.queue = queue
    }

    func home() async throws -> HomeSummary {
        do {
            let summary: HomeSummary = try await client.get("home")
            store.rememberHome(summary)
            return summary
        } catch {
            guard error.isOffline, let summary = await local() else { throw error }
            return summary
        }
    }

    func local() async -> HomeSummary? {
        guard store.hasSynced else { return nil }
        // A visit still waiting for upload was made all the same.
        let waiting = await queue.allPending()
        return HomeFromCopy.summary(
            apiaries: store.apiaries(), hives: store.allHives(),
            inspections: store.allInspections() + waiting, treatments: store.treatments(),
            last: store.lastHome(), today: DayFormat.today()
        )
    }
}

/// Which treatments to ask for: the open ones or the done ones, optionally of one hive or one apiary.
struct TreatmentFilter {
    var status = "open"
    var hiveId: String?
    var apiaryId: String?

    var query: String {
        var parts = ["status=" + status]
        if let hiveId { parts.append("hive_id=" + hiveId) }
        if let apiaryId { parts.append("apiary_id=" + apiaryId) }
        return parts.joined(separator: "&")
    }
}

protocol TreatmentServiceProtocol {
    func list(_ filter: TreatmentFilter) async throws -> [PlannedTreatmentOut]
    func create(_ request: TreatmentCreateRequest) async throws -> PlannedTreatmentOut
    func markDone(_ id: String) async throws -> PlannedTreatmentOut
    func reopen(_ id: String) async throws -> PlannedTreatmentOut
    func delete(_ id: String) async throws
    /// The year's treatments as a PDF to keep. Part of the supporter subscription (#477).
    func record(apiaryId: String, year: Int) async throws -> Data
}

private struct TreatmentEmptyBody: Encodable {}

/// Internal rather than private so `DayFormatTests` can check what actually goes on the wire.
struct TreatmentDoneBody: Encodable {
    let doneOn: String
    enum CodingKeys: String, CodingKey { case doneOn = "done_on" }
}

/// `POST /subscriptions/sync` takes an empty body. Its own type, like `SharingEmptyBody`:
/// `AdminService`'s is private to that file.
private struct SubscriptionEmptyBody: Encodable {}

protocol SubscriptionServiceProtocol {
    func mine() async throws -> SubscriptionOut
    /// Asks the server to re-read this account from the provider now, instead of waiting
    /// for the webhook. Called right after a purchase and after a restore, so the unlock is
    /// immediate rather than webhook-fast -- the webhook stays the authority either way.
    func sync() async throws -> SubscriptionOut
}

struct SubscriptionService: SubscriptionServiceProtocol {
    private let client = APIClient.shared

    func mine() async throws -> SubscriptionOut {
        try await client.get("subscriptions/me")
    }

    func sync() async throws -> SubscriptionOut {
        try await client.post("subscriptions/sync", body: SubscriptionEmptyBody())
    }
}

/// Treatments are read from the local copy while it is current, and without a connection (#882).
struct TreatmentService: TreatmentServiceProtocol {
    private let client = APIClient.shared
    private let store: OfflineStore
    private let writes: WriteTracker

    init(store: OfflineStore = .shared, writes: WriteTracker = .shared) {
        self.store = store
        self.writes = writes
    }

    func list(_ filter: TreatmentFilter) async throws -> [PlannedTreatmentOut] {
        if store.isCurrent(writes) { return local(filter) }
        do {
            let items: [PlannedTreatmentOut] = try await client.get("treatments?" + filter.query)
            items.forEach(store.rememberTreatment)
            return items
        } catch {
            guard error.isOffline, store.hasSynced else { throw error }
            return local(filter)
        }
    }

    /// The server's filters and order (`backend/app/routers/treatments.py`).
    private func local(_ filter: TreatmentFilter) -> [PlannedTreatmentOut] {
        let mine = store.treatments().filter {
            (filter.hiveId == nil || ($0.target.type == "hive" && $0.target.id == filter.hiveId))
                && (filter.apiaryId == nil || ($0.target.type == "apiary" && $0.target.id == filter.apiaryId))
        }
        if filter.status == "open" {
            let today = DayFormat.today()
            return mine.filter { $0.doneOn == nil }
                .sorted { ($0.dueOn, $0.createdAt) < ($1.dueOn, $1.createdAt) }
                .map { $0.asOf(today) }
        }
        return mine.filter { $0.doneOn != nil }
            .sorted { ($0.doneOn ?? "", $0.createdAt) > ($1.doneOn ?? "", $1.createdAt) }
    }

    private func keep(_ treatment: PlannedTreatmentOut) -> PlannedTreatmentOut {
        store.rememberTreatment(treatment)
        return treatment
    }

    func create(_ request: TreatmentCreateRequest) async throws -> PlannedTreatmentOut {
        keep(try await client.post("treatments", body: request))
    }

    func markDone(_ id: String) async throws -> PlannedTreatmentOut {
        // Send the phone's day. Left out, the server falls back to its UTC day, which from about
        // 22:00 in Europe is yesterday — the treatment would be filed a day early (#443).
        keep(try await client.post("treatments/" + id + "/done", body: TreatmentDoneBody(doneOn: DayFormat.today())))
    }

    func reopen(_ id: String) async throws -> PlannedTreatmentOut {
        keep(try await client.post("treatments/" + id + "/reopen", body: TreatmentEmptyBody()))
    }

    func delete(_ id: String) async throws {
        try await client.delete("treatments/" + id)
        store.forgetTreatment(id: id)
    }

    func record(apiaryId: String, year: Int) async throws -> Data {
        try await client.getRawData("apiaries/\(apiaryId)/treatment-record?year=\(year)")
    }
}
