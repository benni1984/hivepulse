import Foundation

protocol ApiaryServiceProtocol {
    /// What the phone already has, to show while `list` is on its way (#866).
    func cached() -> [ApiaryOut]
    func list(page: Int) async throws -> PaginatedResponse<ApiaryOut>
    func get(_ id: String) async throws -> ApiaryOut
    func create(name: String, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool) async throws -> ApiaryOut
    func update(_ id: String, name: String?, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool?) async throws -> ApiaryOut
    func delete(_ id: String) async throws
    func fieldDefinitions(_ apiaryId: String) async throws -> [FieldDefinitionOut]
    func createFieldDefinition(_ apiaryId: String, body: FieldDefinitionCreate) async throws -> FieldDefinitionOut
    func deleteFieldDefinition(_ apiaryId: String, fieldId: String) async throws
    func userFieldDefinitions() async throws -> [FieldDefinitionOut]
}

extension ApiaryServiceProtocol {
    func cached() -> [ApiaryOut] { [] }
    func list() async throws -> PaginatedResponse<ApiaryOut> { try await list(page: 1) }
}

struct ApiaryService: ApiaryServiceProtocol {
    private let client = APIClient.shared
    private let store: OfflineStore
    private let writes: WriteTracker

    init(store: OfflineStore = .shared, writes: WriteTracker = .shared) {
        self.store = store
        self.writes = writes
    }

    func cached() -> [ApiaryOut] {
        store.apiaries().sorted { $0.createdAt < $1.createdAt }
    }

    /// From the local copy when it is current, so nothing waits for the network (#882); otherwise
    /// network first, and the cached list is what keeps the app usable at the apiary.
    func list(page: Int = 1) async throws -> PaginatedResponse<ApiaryOut> {
        if page == 1, store.isCurrent(writes) {
            let local = cached()
            return PaginatedResponse(items: local, total: local.count, page: 1, perPage: local.count, pages: 1)
        }
        do {
            let response: PaginatedResponse<ApiaryOut> = try await client.get("apiaries?page=\(page)&per_page=50")
            if page == 1 { store.replaceApiaries(response.items) }
            return response
        } catch {
            let cached = store.apiaries()
            guard error.isOffline, page == 1, !cached.isEmpty else { throw error }
            return PaginatedResponse(items: cached, total: cached.count, page: 1, perPage: cached.count, pages: 1)
        }
    }

    func get(_ id: String) async throws -> ApiaryOut {
        if store.isCurrent(writes), let local = store.apiary(id: id) { return local }
        do {
            return try await client.get("apiaries/\(id)")
        } catch {
            guard error.isOffline, let cached = store.apiary(id: id) else { throw error }
            return cached
        }
    }

    func create(name: String, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool) async throws -> ApiaryOut {
        let body = ApiaryCreate(name: name, description: description, latitude: latitude, longitude: longitude, address: address, isPublic: isPublic)
        let created: ApiaryOut = try await client.post("apiaries", body: body)
        store.rememberApiary(created)
        return created
    }

    func update(_ id: String, name: String?, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool?) async throws -> ApiaryOut {
        let body = ApiaryCreate(name: name ?? "", description: description, latitude: latitude, longitude: longitude, address: address, isPublic: isPublic)
        let updated: ApiaryOut = try await client.put("apiaries/\(id)", body: body)
        store.rememberApiary(updated)
        return updated
    }

    func delete(_ id: String) async throws {
        try await client.delete("apiaries/\(id)")
        store.forgetApiary(id: id)
    }

    func fieldDefinitions(_ apiaryId: String) async throws -> [FieldDefinitionOut] {
        if store.isCurrent(writes) { return store.fieldDefinitions(apiaryId: apiaryId) }
        do {
            let definitions: [FieldDefinitionOut] = try await client.get("apiaries/\(apiaryId)/field-definitions")
            store.replaceFieldDefinitions(definitions, apiaryId: apiaryId)
            return definitions
        } catch {
            let cached = store.fieldDefinitions(apiaryId: apiaryId)
            guard error.isOffline, !cached.isEmpty else { throw error }
            return cached
        }
    }

    func createFieldDefinition(_ apiaryId: String, body: FieldDefinitionCreate) async throws -> FieldDefinitionOut {
        try await client.post("apiaries/\(apiaryId)/field-definitions", body: body)
    }

    func deleteFieldDefinition(_ apiaryId: String, fieldId: String) async throws {
        try await client.delete("apiaries/\(apiaryId)/field-definitions/\(fieldId)")
    }

    func userFieldDefinitions() async throws -> [FieldDefinitionOut] {
        if store.isCurrent(writes) { return store.fieldDefinitions(apiaryId: nil) }
        do {
            let definitions: [FieldDefinitionOut] = try await client.get("field-definitions")
            store.replaceFieldDefinitions(definitions, apiaryId: nil)
            return definitions
        } catch {
            let cached = store.fieldDefinitions(apiaryId: nil)
            guard error.isOffline, !cached.isEmpty else { throw error }
            return cached
        }
    }
}
