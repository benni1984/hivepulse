import Foundation

protocol MoveServiceProtocol {
    func move(_ request: MoveCreateRequest) async throws -> MoveResult
    func moves(forHive hiveId: String) async throws -> [HiveMoveOut]
    func overview(from: String?, to: String?) async throws -> [HiveMoveOut]
}

/// Moving hives needs a connection: unlike an inspection, a move is not queued while offline. The
/// history is read from the local copy while it is current, and without a connection (#882).
struct MoveService: MoveServiceProtocol {
    private let client = APIClient.shared
    private let store: OfflineStore
    private let writes: WriteTracker

    init(store: OfflineStore = .shared, writes: WriteTracker = .shared) {
        self.store = store
        self.writes = writes
    }

    func move(_ request: MoveCreateRequest) async throws -> MoveResult {
        let result: MoveResult = try await client.post("hives/move", body: request)
        keep(result)
        return result
    }

    private func keep(_ result: MoveResult) {
        store.rememberMoves(result.moves)
        store.rememberApiary(result.apiary)
        for move in result.moves {
            if let hive = store.hive(id: move.hiveId) { store.rememberHive(hive.moved(to: result.apiary.id)) }
        }
    }

    func moves(forHive hiveId: String) async throws -> [HiveMoveOut] {
        // A hive the copy does not know may be newer than the last sync: ask for it.
        if store.isCurrent(writes), store.hive(id: hiveId) != nil { return localMoves(hiveId) }
        do {
            let moves: [HiveMoveOut] = try await client.get("hives/" + hiveId + "/moves")
            store.rememberMoves(moves)
            return moves
        } catch {
            guard error.isOffline, store.hasSynced else { throw error }
            return localMoves(hiveId)
        }
    }

    func overview(from: String?, to: String?) async throws -> [HiveMoveOut] {
        if store.isCurrent(writes) { return localOverview(from: from, to: to) }
        var query: [String] = []
        if let from, !from.isEmpty { query.append("from=" + from) }
        if let to, !to.isEmpty { query.append("to=" + to) }
        let suffix = query.isEmpty ? "" : "?" + query.joined(separator: "&")
        do {
            let moves: [HiveMoveOut] = try await client.get("hives/moves/overview" + suffix)
            store.rememberMoves(moves)
            return moves
        } catch {
            guard error.isOffline, store.hasSynced else { throw error }
            return localOverview(from: from, to: to)
        }
    }

    private func localMoves(_ hiveId: String) -> [HiveMoveOut] {
        newestFirst(store.moves().filter { $0.hiveId == hiveId })
    }

    /// As the server does it: the hives in the caller's own apiaries, not the shared ones.
    private func localOverview(from: String?, to: String?) -> [HiveMoveOut] {
        let own = Set(store.apiaries().filter(\.isOwner).map(\.id))
        let hives = Set(store.allHives().filter { own.contains($0.apiaryId) }.map(\.id))
        return newestFirst(store.moves().filter { move in
            hives.contains(move.hiveId)
                && (from ?? "" <= move.movedOn)
                && (to.map { $0.isEmpty || move.movedOn <= $0 } ?? true)
        })
    }

    private func newestFirst(_ moves: [HiveMoveOut]) -> [HiveMoveOut] {
        moves.sorted { ($0.movedOn, $0.createdAt) > ($1.movedOn, $1.createdAt) }
    }
}
