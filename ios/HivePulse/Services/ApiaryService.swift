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

    init(store: OfflineStore = .shared) { self.store = store }

    func cached() -> [ApiaryOut] {
        store.apiaries()
    }

    /// Network first; the cached list is what keeps the app usable at the apiary.
    func list(page: Int = 1) async throws -> PaginatedResponse<ApiaryOut> {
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
        do {
            return try await client.get("apiaries/\(id)")
        } catch {
            guard error.isOffline,
                  let cached = store.apiaries().first(where: { $0.id == id })
            else { throw error }
            return cached
        }
    }

    func create(name: String, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool) async throws -> ApiaryOut {
        let body = ApiaryCreate(name: name, description: description, latitude: latitude, longitude: longitude, address: address, isPublic: isPublic)
        return try await client.post("apiaries", body: body)
    }

    func update(_ id: String, name: String?, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool?) async throws -> ApiaryOut {
        let body = ApiaryCreate(name: name ?? "", description: description, latitude: latitude, longitude: longitude, address: address, isPublic: isPublic)
        return try await client.put("apiaries/\(id)", body: body)
    }

    func delete(_ id: String) async throws {
        try await client.delete("apiaries/\(id)")
    }

    func fieldDefinitions(_ apiaryId: String) async throws -> [FieldDefinitionOut] {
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
