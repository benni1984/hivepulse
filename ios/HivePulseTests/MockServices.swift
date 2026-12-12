import Foundation
@testable import HivePulse

// MARK: - Test helpers

func makeUser(id: String = "u-1", name: String = "Test User", isAdmin: Bool = false, isSupporter: Bool = false) -> UserOut {
    UserOut(id: id, email: "test@example.com", name: name, locale: "en", createdAt: Date(), isAdmin: isAdmin, isSupporter: isSupporter)
}

func makeApiary(id: String = "a-1", name: String = "Test Apiary") -> ApiaryOut {
    ApiaryOut(id: id, name: name, description: nil, latitude: nil, longitude: nil,
              address: nil, hiveCount: 0, createdAt: Date())
}

func makeHive(id: String = "h-1", name: String = "Test Hive") -> HiveOut {
    HiveOut(id: id, qrToken: "tok-\(id)", apiaryId: "a-1", name: name,
            hiveType: "langstroth", latitude: nil, longitude: nil,
            acquisitionDate: nil, notes: nil, customFields: [:],
            initializedAt: Date(), lastInspectionAt: nil, createdAt: Date())
}

func makeInspection(id: String = "i-1") -> InspectionOut {
    InspectionOut(id: id, hiveId: "h-1", date: "2024-06-01",
                  queenSeen: nil, queenColor: nil, broodFrames: nil, honeyFrames: nil,
                  mood: nil, populationStrength: nil, varroaLevel: nil, varroaCount: nil,
                  swarmCellsSeen: nil, treatmentApplied: nil, feedingDone: nil,
                  feedingType: nil, weightKg: nil, notes: nil,
                  customFields: [:], clientId: nil, createdAt: Date())
}

func makeTokenResponse() -> TokenResponse {
    TokenResponse(accessToken: "access-tok", refreshToken: "refresh-tok", user: makeUser())
}

func makePage<T>(_ items: [T], page: Int = 1, pages: Int = 1, perPage: Int = 50) -> PaginatedResponse<T> where T: Codable {
    PaginatedResponse(items: items, total: items.count, page: page, perPage: perPage, pages: pages)
}

// MARK: - MockAuthService

func makeReminderSettings(
    enabled: Bool = true,
    intervalDays: Int = 7,
    seasonStart: Int = 4,
    seasonEnd: Int = 8,
    emailEnabled: Bool = false
) -> ReminderSettingsOut {
    ReminderSettingsOut(
        reminderEnabled: enabled,
        reminderIntervalDays: intervalDays,
        reminderSeasonStart: seasonStart,
        reminderSeasonEnd: seasonEnd,
        pushTokenApns: nil,
        pushTokenFcm: nil,
        reminderEmailEnabled: emailEnabled
    )
}

final class MockAuthService: AuthServiceProtocol {
    var loginResult: Result<TokenResponse, Error> = .success(makeTokenResponse())
    var registerResult: Result<TokenResponse, Error> = .success(makeTokenResponse())
    var getMeResult: Result<UserOut, Error> = .success(makeUser())
    var updateMeResult: Result<UserOut, Error> = .success(makeUser())
    var changePasswordResult: Result<UserOut, Error> = .success(makeUser())
    var deleteMeError: Error? = nil
    var getReminderResult: Result<ReminderSettingsOut, Error> = .success(makeReminderSettings())
    var updateReminderResult: Result<ReminderSettingsOut, Error> = .success(makeReminderSettings())
    var registerPushTokenError: Error? = nil
    private(set) var lastReminderUpdate: ReminderSettingsUpdate?

    func login(email: String, password: String) async throws -> TokenResponse { try loginResult.get() }
    var socialResult: Result<TokenResponse, Error> = .failure(APIError.unauthorized)
    var providersResult: Result<SignInProviders, Error> = .success(SignInProviders(google: nil, apple: nil))
    private(set) var lastSocialName: String?
    private(set) var lastAuthorizationCode: String?
    func signInWithApple(idToken: String, name: String?, authorizationCode: String?) async throws -> TokenResponse {
        lastSocialName = name
        lastAuthorizationCode = authorizationCode
        return try await socialResult.get()
    }
    func signInWithGoogle(idToken: String) async throws -> TokenResponse { try socialResult.get() }
    /// How long the provider lookup takes, for the test of the wait that bounds it.
    var providersDelayNanos: UInt64 = 0
    func signInProviders() async throws -> SignInProviders {
        if providersDelayNanos > 0 { try await Task.sleep(nanoseconds: providersDelayNanos) }
        return try providersResult.get()
    }
    func register(email: String, password: String, name: String, locale: String) async throws -> TokenResponse { try registerResult.get() }
    func logout(refreshToken: String) async throws {}
    func getMe() async throws -> UserOut { try getMeResult.get() }
    func updateMe(name: String?, locale: String?) async throws -> UserOut { try updateMeResult.get() }
    func changePassword(currentPassword: String, newPassword: String) async throws -> UserOut { try changePasswordResult.get() }
    func deleteMe() async throws { if let err = deleteMeError { throw err } }
    func getReminderSettings() async throws -> ReminderSettingsOut { try getReminderResult.get() }
    func updateReminderSettings(_ body: ReminderSettingsUpdate) async throws -> ReminderSettingsOut {
        lastReminderUpdate = body
        return try updateReminderResult.get()
    }
    func registerPushToken(platform: String, token: String) async throws { if let err = registerPushTokenError { throw err } }
}

// MARK: - MockApiaryService

final class MockApiaryService: ApiaryServiceProtocol {
    var listResult: Result<PaginatedResponse<ApiaryOut>, Error> = .success(makePage([]))
    var createResult: Result<ApiaryOut, Error> = .success(makeApiary())
    var updateResult: Result<ApiaryOut, Error> = .success(makeApiary())
    var deleteError: Error? = nil

    func list(page: Int) async throws -> PaginatedResponse<ApiaryOut> { try listResult.get() }
    func get(_ id: String) async throws -> ApiaryOut { makeApiary(id: id) }
    var lastCreateIsPublic: Bool?
    var lastUpdateIsPublic: Bool?
    var updateCalled = false
    func create(name: String, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool) async throws -> ApiaryOut { lastCreateIsPublic = isPublic; return try createResult.get() }
    func update(_ id: String, name: String?, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Bool?) async throws -> ApiaryOut { updateCalled = true; lastUpdateIsPublic = isPublic; return try updateResult.get() }
    func delete(_ id: String) async throws { if let err = deleteError { throw err } }
    func fieldDefinitions(_ apiaryId: String) async throws -> [FieldDefinitionOut] { [] }
    func userFieldDefinitions() async throws -> [FieldDefinitionOut] { [] }
    func createFieldDefinition(_ apiaryId: String, body: FieldDefinitionCreate) async throws -> FieldDefinitionOut {
        FieldDefinitionOut(id: "fd-1", scope: "apiary", apiaryId: apiaryId,
                           target: body.target, name: body.name, type: body.type,
                           options: body.options, required: body.required, sortOrder: body.sortOrder)
    }
    func deleteFieldDefinition(_ apiaryId: String, fieldId: String) async throws {}
}

// MARK: - MockQrBatchService

func makeQrBatch(id: String = "b-1") -> QrBatchOut {
    QrBatchOut(id: id, count: 2, createdAt: Date(), tokens: [
        QrTokenOut(token: "tok-a", linkedHiveId: nil),
        QrTokenOut(token: "tok-b", linkedHiveId: "h-1"),
    ])
}

final class MockQrBatchService: QrBatchServiceProtocol {
    var getResult: Result<QrBatchOut, Error> = .success(makeQrBatch())
    var pdfResult: Result<Data, Error> = .success(Data("%PDF-1.4".utf8))
    var pdfDelayNanoseconds: UInt64 = 0
    private(set) var pdfCallCount = 0
    var listItems: [QrBatchSummary] = []
    var listError: Error? = nil
    var deleteError: Error? = nil
    private(set) var deletedIds: [String] = []
    private(set) var createdCounts: [Int] = []

    func list(page: Int) async throws -> PaginatedResponse<QrBatchSummary> {
        if let listError { throw listError }
        return makePage(listItems, perPage: 20)
    }
    func get(_ id: String) async throws -> QrBatchOut { try getResult.get() }
    func create(count: Int) async throws -> QrBatchOut {
        createdCounts.append(count)
        return makeQrBatch()
    }
    func delete(_ id: String) async throws {
        if let deleteError { throw deleteError }
        deletedIds.append(id)
    }
    func pdfData(batchId: String) async throws -> Data {
        pdfCallCount += 1
        if pdfDelayNanoseconds > 0 { try await Task.sleep(nanoseconds: pdfDelayNanoseconds) }
        return try pdfResult.get()
    }
}

// MARK: - MockHiveService

final class MockHiveService: HiveServiceProtocol {
    var listResult: Result<PaginatedResponse<HiveOut>, Error> = .success(makePage([]))
    var resolveResult: QRScanResult = .unlinked(token: "test-token")
    var deleteError: Error? = nil
    var qrImageResult: Result<Data, Error> = .success(MockHiveService.onePixelPNG)

    func listForApiary(_ apiaryId: String, page: Int) async throws -> PaginatedResponse<HiveOut> { try listResult.get() }
    func get(_ id: String) async throws -> HiveOut { makeHive(id: id) }
    func initialize(request: HiveInitializeRequest) async throws -> HiveOut { makeHive(id: "h-new", name: request.name) }
    var createError: Error?
    private(set) var createRequests: [(apiaryId: String, request: HiveCreateRequest)] = []
    func create(apiaryId: String, request: HiveCreateRequest) async throws -> HiveOut {
        createRequests.append((apiaryId, request))
        if let err = createError { throw err }
        return makeHive(id: "h-created", name: request.name)
    }
    var lastUpdateRequest: HiveUpdateRequest?
    func update(_ id: String, request: HiveUpdateRequest) async throws -> HiveOut {
        lastUpdateRequest = request
        return makeHive(id: id, name: request.name ?? "Updated")
    }
    func delete(_ id: String) async throws { if let err = deleteError { throw err } }
    func resolveQR(token: String) async throws -> QRScanResult { resolveResult }
    func qrImageData(hiveId: String) async throws -> Data { try qrImageResult.get() }

    // Minimal valid 1x1 transparent PNG, usable as a realistic fixture in tests.
    static let onePixelPNG = Data([
        0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
        0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01, 0x08, 0x06, 0x00, 0x00, 0x00, 0x1F, 0x15, 0xC4,
        0x89, 0x00, 0x00, 0x00, 0x0D, 0x49, 0x44, 0x41, 0x54, 0x78, 0xDA, 0x63, 0x64, 0xF8, 0x0F, 0x00,
        0x01, 0x05, 0x01, 0x01, 0x27, 0x18, 0xE3, 0x66, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E, 0x44,
        0xAE, 0x42, 0x60, 0x82
    ])
}

// MARK: - Admin helpers

func makeAdminUser(id: String = "u-1", email: String = "test@example.com", isSupporter: Bool = false) -> AdminUserOut {
    AdminUserOut(id: id, email: email, name: "Test User", createdAt: Date(),
                 isSupporter: isSupporter, apiaryCount: 1, hiveCount: 2, inspectionCount: 5)
}

func makePlatformStats() -> PlatformStats {
    PlatformStats(totalUsers: 10, newUsersInPeriod: 2, supporterCount: 1,
                  totalApiaries: 5, publicApiaries: 3, totalHives: 20,
                  totalInspections: 100, activeUsers30d: 4, signupsByDay: [])
}

func makeAdminTokenStats() -> AdminTokenStats {
    AdminTokenStats(totalActiveSessions: 8, usersWithActiveSessions: 4, avgSessionsPerUser: 2.0)
}

func makeHealthSummary() -> HealthSummary {
    HealthSummary(inactiveUsersCount: 3, noVarroaApiariesCount: 2, zeroInspectionHivesCount: 1)
}

func makeAdminApiary(id: String = "ap-1") -> AdminApiary {
    AdminApiary(id: id, name: "Test Apiary", ownerEmail: "owner@example.com",
                latitude: 48.8, longitude: 2.3, hiveCount: 5)
}

// MARK: - MockAdminService

final class MockAdminService: AdminServiceProtocol {
    var statsResult: Result<PlatformStats, Error> = .success(makePlatformStats())
    var tokenStatsResult: Result<AdminTokenStats, Error> = .success(makeAdminTokenStats())
    var usersResult: Result<PaginatedResponse<AdminUserOut>, Error> = .success(makePage([makeAdminUser()]))
    var setSupporterResult: Result<AdminUserOut, Error> = .success(makeAdminUser(isSupporter: true))
    var deleteError: Error? = nil
    var revokeError: Error? = nil
    var apiariedResult: Result<PaginatedResponse<AdminApiary>, Error> = .success(makePage([makeAdminApiary()]))
    var setPrivateError: Error? = nil
    var healthSummaryResult: Result<HealthSummary, Error> = .success(makeHealthSummary())
    var inactiveUsersResult: Result<PaginatedResponse<InactiveUser>, Error> = .success(makePage([]))
    var noVarroaResult: Result<[NoVarroaApiary], Error> = .success([])
    var zeroHivesResult: Result<PaginatedResponse<ZeroInspectionHive>, Error> = .success(makePage([]))

    func getStats(preset: String) async throws -> PlatformStats { try statsResult.get() }
    func getTokenStats() async throws -> AdminTokenStats { try tokenStatsResult.get() }
    func getUsers(page: Int, search: String?, isSupporter: Bool?) async throws -> PaginatedResponse<AdminUserOut> { try usersResult.get() }
    func setSupporter(userId: String, isSupporter: Bool) async throws -> AdminUserOut { try setSupporterResult.get() }
    func deleteUser(userId: String) async throws { if let e = deleteError { throw e } }
    func revokeTokens(userId: String) async throws { if let e = revokeError { throw e } }
    func getApiaries(page: Int) async throws -> PaginatedResponse<AdminApiary> { try apiariedResult.get() }
    func getFlaggedApiaries(page: Int) async throws -> PaginatedResponse<AdminApiary> { try apiariedResult.get() }
    func setPrivate(apiaryId: String) async throws { if let e = setPrivateError { throw e } }
    func getHealthSummary() async throws -> HealthSummary { try healthSummaryResult.get() }
    func getInactiveUsers(page: Int) async throws -> PaginatedResponse<InactiveUser> { try inactiveUsersResult.get() }
    func getNoVarroaApiaries() async throws -> [NoVarroaApiary] { try noVarroaResult.get() }
    func getZeroInspectionHives(page: Int) async throws -> PaginatedResponse<ZeroInspectionHive> { try zeroHivesResult.get() }
}

// MARK: - Hornet helpers

func makeHornetStats() -> HornetStats {
    HornetStats(totalCaught: 42, totalNests: 7, destroyedNests: 2,
                pendingSightings: 3, confirmedSightings: 5, totalTraps: 4)
}

func makeHornetTrap(accessCode: String = "ABCD1234") -> HornetTrapOut {
    HornetTrapOut(id: "t-1", accessCode: accessCode, name: "Garden trap",
                  latitude: 48.85, longitude: 2.35, notes: "Near roses",
                  ownerName: "Bob", createdAt: Date(), totalCaught: 7,
                  catches: [
                    HornetTrapCatchOut(id: "c-1", trapId: "t-1", count: 4,
                                       caughtOn: "2026-05-10", createdAt: Date()),
                    HornetTrapCatchOut(id: "c-2", trapId: "t-1", count: 3,
                                       caughtOn: "2026-05-11", createdAt: Date()),
                  ])
}

func makeHornetNearby() -> HornetTrapNearbyOut {
    HornetTrapNearbyOut(accessCode: "ABCD1234", name: "Garden trap",
                        latitude: 48.85, longitude: 2.35, distanceM: 15, totalCaught: 7)
}

func makeHornetNestGeoJSON() -> HornetNestGeoJSON {
    HornetNestGeoJSON(type: "FeatureCollection", features: [
        HornetNestFeature(
            type: "Feature",
            geometry: HornetNestGeometry(type: "Point", coordinates: [2.35, 48.85]),
            properties: HornetNestProperties(
                id: "n-1", status: "found",
                reporterName: nil, notes: nil, photoUrl: nil,
                createdAt: "2026-05-01T10:00:00"
            )
        )
    ])
}

func makeHornetSighting(id: String = "s-1") -> HornetSightingOut {
    HornetSightingOut(id: id, photoUrl: "https://example.com/s.jpg",
                      description: "Near flowers", reporterName: "Alice",
                      status: "pending", yesVotes: 2, noVotes: 1,
                      createdAt: Date(), latitude: 48.85, longitude: 2.35)
}

// MARK: - MockHornetService

final class MockHornetService: HornetServiceProtocol {
    var statsResult: Result<HornetStats, Error> = .success(makeHornetStats())
    var nestsResult: Result<HornetNestGeoJSON, Error> = .success(makeHornetNestGeoJSON())
    var sightingsResult: Result<PaginatedResponse<HornetSightingOut>, Error> = .success(makePage([makeHornetSighting()]))
    var submitCatchResult: Result<HornetCatchOut, Error> = .success(
        HornetCatchOut(id: "c-1", count: 3, latitude: nil, longitude: nil, createdAt: Date()))
    var submitNestResult: Result<HornetNestOut, Error> = .success(
        HornetNestOut(id: "n-new", latitude: 48.85, longitude: 2.35, status: "found",
                      reporterName: nil, notes: nil, photoUrl: nil,
                      createdAt: Date(), updatedAt: Date()))
    var submitSightingResult: Result<HornetSightingOut, Error> = .success(makeHornetSighting())
    var voteError: Error? = nil
    var reportError: Error? = nil
    private(set) var reported: [String] = []
    // Traps
    var createTrapResult: Result<HornetTrapOut, Error> = .success(makeHornetTrap())
    var getTrapResult: Result<HornetTrapOut, Error> = .success(makeHornetTrap())
    var addCatchResult: Result<HornetTrapCatchOut, Error> = .success(
        HornetTrapCatchOut(id: "c-new", trapId: "t-1", count: 2, caughtOn: "2026-05-15", createdAt: Date()))
    var nearbyResult: Result<[HornetTrapNearbyOut], Error> = .success([makeHornetNearby()])
    var geoJSONResult: Result<HornetTrapsGeoJSON, Error> = .success(
        HornetTrapsGeoJSON(type: "FeatureCollection", features: []))

    func getStats() async throws -> HornetStats { try statsResult.get() }
    func submitCatch(_ body: HornetCatchCreate) async throws -> HornetCatchOut { try submitCatchResult.get() }
    func getNests() async throws -> HornetNestGeoJSON { try nestsResult.get() }
    func submitNest(_ body: HornetNestCreate) async throws -> HornetNestOut { try submitNestResult.get() }
    func getSightings(page: Int) async throws -> PaginatedResponse<HornetSightingOut> { try sightingsResult.get() }
    func submitSighting(_ body: HornetSightingCreate) async throws -> HornetSightingOut { try submitSightingResult.get() }
    func vote(sightingId: String, vote: String) async throws { if let e = voteError { throw e } }
    func report(sightingId: String) async throws {
        if let e = reportError { throw e }
        reported.append(sightingId)
    }
    func createTrap(_ body: HornetTrapCreate) async throws -> HornetTrapOut { try createTrapResult.get() }
    func getTrap(accessCode: String) async throws -> HornetTrapOut { try getTrapResult.get() }
    func addTrapCatch(accessCode: String, body: HornetTrapCatchCreate) async throws -> HornetTrapCatchOut { try addCatchResult.get() }
    func getNearbyTraps(lat: Double, lon: Double, radiusM: Int) async throws -> [HornetTrapNearbyOut] { try nearbyResult.get() }
    func getTrapsGeoJSON() async throws -> HornetTrapsGeoJSON { try geoJSONResult.get() }
}

// MARK: - MockInspectionService

final class MockInspectionService: InspectionServiceProtocol, @unchecked Sendable {
    var listResult: Result<PaginatedResponse<InspectionOut>, Error> = .success(makePage([], perPage: 20))
    var createResult: Result<InspectionOut, Error> = .success(makeInspection())
    var updateResult: Result<InspectionOut, Error> = .success(makeInspection())
    var deleteError: Error? = nil
    /// Every create the queue attempted, so a test can check the retry carries the same client_id.
    var sentRequests: [InspectionCreateRequest] = []
    var lastRequest: InspectionCreateRequest? { sentRequests.last }

    func list(hiveId: String, page: Int) async throws -> PaginatedResponse<InspectionOut> { try listResult.get() }
    func get(_ id: String) async throws -> InspectionOut { makeInspection(id: id) }
    func create(hiveId: String, request: InspectionCreateRequest) async throws -> InspectionOut {
        sentRequests.append(request)
        return try createResult.get()
    }
    func update(_ id: String, request: InspectionCreateRequest) async throws -> InspectionOut { try updateResult.get() }
    func delete(_ id: String) async throws { if let err = deleteError { throw err } }
}
