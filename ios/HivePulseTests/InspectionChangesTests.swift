import XCTest
@testable import HivePulse

private final class MockChangeAPI: InspectionChangeAPI, @unchecked Sendable {
    /// One answer per call; the last one stays.
    var putAnswers: [Result<InspectionPutResult, Error>] = []
    var removeResult: Result<Void, Error> = .success(())
    var bodies: [[String: Any]] = []

    func put(_ id: String, body: Data) async throws -> InspectionPutResult {
        bodies.append(InspectionMerge.object(body))
        return try (putAnswers.count > 1 ? putAnswers.removeFirst() : putAnswers[0]).get()
    }

    func remove(_ id: String) async throws { try removeResult.get() }
}

/// An edit made without a connection must arrive, and must not silently overwrite anybody (#898).
final class InspectionChangesTests: XCTestCase {

    private var directory: URL!
    private var store: OfflineStore!
    private var api: MockChangeAPI!
    private var changes: InspectionChanges!

    override func setUp() async throws {
        try await super.setUp()
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("change-tests-\(UUID().uuidString)", isDirectory: true)
        store = OfflineStore(directory: directory)
        api = MockChangeAPI()
        changes = InspectionChanges(store: store, api: api)
        store.rememberInspections([stored()])
    }

    override func tearDown() async throws {
        try? FileManager.default.removeItem(at: directory)
        try await super.tearDown()
    }

    private func stored(broodFrames: Int = 5, mood: String = "calm", version: Int = 1) -> InspectionOut {
        var inspection = InspectionOut(
            id: "i-1", hiveId: "h-1", date: "2026-04-23", queenSeen: true, queenColor: nil,
            broodFrames: broodFrames, honeyFrames: 2, mood: mood, populationStrength: 3,
            varroaLevel: 1, varroaCount: nil, swarmCellsSeen: false, treatmentApplied: nil,
            feedingDone: false, feedingType: nil, weightKg: 30.5, notes: "Ruhig",
            customFields: [:], clientId: nil, createdAt: Date(timeIntervalSince1970: 1_000)
        )
        inspection.version = version
        return inspection
    }

    /// Seven brood frames instead of five, and the weight cleared.
    private var request: InspectionCreateRequest {
        InspectionCreateRequest(
            date: "2026-04-23", queenSeen: true, queenColor: nil, broodFrames: 7,
            honeyFrames: 2, mood: "calm", populationStrength: 3, varroaLevel: 1,
            swarmCellsSeen: false, treatmentApplied: nil, feedingDone: false,
            feedingType: nil, weightKg: nil, notes: "Ruhig", customFields: [:]
        )
    }

    private var offline: Error { URLError(.notConnectedToInternet) }

    private func conflict(_ current: InspectionOut) throws -> InspectionPutResult {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        return .conflict(current: try encoder.encode(current))
    }

    func test_onlyTheChangedFieldsAreSent_aClearedOneAsNull() async throws {
        api.putAnswers = [.success(.saved(stored(broodFrames: 7, version: 2)))]

        let saved = try await changes.edit("i-1", request: request)

        XCTAssertEqual(saved?.queued, false)
        let body = try XCTUnwrap(api.bodies.first)
        XCTAssertEqual(Set(body.keys), ["brood_frames", "weight_kg", "base_version"])
        XCTAssertTrue(body["weight_kg"] is NSNull)
        XCTAssertTrue(store.allChanges().isEmpty)
    }

    func test_withoutAConnection_theEditWaitsAndTheListShowsIt() async throws {
        api.putAnswers = [.failure(offline)]

        let saved = try await changes.edit("i-1", request: request)

        XCTAssertEqual(saved?.queued, true)
        XCTAssertEqual(saved?.inspection.broodFrames, 7)
        XCTAssertEqual(store.overlay([stored()]).first?.broodFrames, 7)
        let waiting = await changes.flush()
        XCTAssertEqual(waiting, 1)
    }

    func test_aDifferentFieldChangedElsewhere_isMergedAndSentAgain() async throws {
        api.putAnswers = [.success(try conflict(stored(mood: "nervous", version: 2))),
                          .success(.saved(stored(broodFrames: 7, mood: "nervous", version: 3)))]

        _ = try await changes.edit("i-1", request: request)

        XCTAssertEqual(api.bodies.last?["base_version"] as? Int, 2)
        XCTAssertTrue(store.allChanges().isEmpty)
    }

    func test_theSameFieldChangedElsewhere_waitsForThePerson() async throws {
        api.putAnswers = [.success(try conflict(stored(broodFrames: 9, version: 2)))]

        let saved = try await changes.edit("i-1", request: request)

        XCTAssertEqual(saved?.queued, false)
        XCTAssertEqual(store.allChanges().first?.refusedStatus, 409)
        // Not by itself: that would overwrite the other side.
        let waiting = await changes.flush()
        XCTAssertEqual(waiting, 0)
        XCTAssertEqual(api.bodies.count, 1)
    }

    func test_sendingAConflictAgain_putsTheOwnValueOverTheNewerVersion() async throws {
        api.putAnswers = [.success(try conflict(stored(broodFrames: 9, version: 2)))]
        _ = try await changes.edit("i-1", request: request)
        api.putAnswers = [.success(.saved(stored(broodFrames: 7, version: 3)))]

        let sent = await changes.retry("i-1")

        XCTAssertTrue(sent)
        XCTAssertEqual(api.bodies.last?["brood_frames"] as? Int, 7)
        XCTAssertEqual(api.bodies.last?["base_version"] as? Int, 2)
    }

    func test_aDeletionWithoutAConnection_hidesTheVisitAndGoesUpLater() async throws {
        api.removeResult = .failure(offline)

        let queued = try await changes.delete("i-1")

        XCTAssertEqual(queued, true)
        XCTAssertTrue(store.overlay([stored()]).isEmpty)
        api.removeResult = .success(())
        let waiting = await changes.flush()
        XCTAssertEqual(waiting, 0)
        XCTAssertTrue(store.allChanges().isEmpty)
    }

    func test_theMergeCasesSharedWithAndroid() throws {
        let url = try XCTUnwrap(Bundle(for: Self.self).url(forResource: "merge_cases", withExtension: "json"))
        let cases = try XCTUnwrap(
            JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [[String: Any]]
        )
        XCTAssertFalse(cases.isEmpty)
        for item in cases {
            let name = item["name"] as? String ?? ""
            let merged = InspectionMerge.merge(
                base: item["base"] as? [String: Any] ?? [:],
                changes: item["changes"] as? [String: Any] ?? [:],
                current: item["current"] as? [String: Any] ?? [:]
            )
            let expected = item["expect"] as? [String: Any] ?? [:]
            XCTAssertEqual(merged.changes as NSDictionary, expected as NSDictionary, name)
            XCTAssertEqual(merged.conflict, item["conflict"] as? Bool, name)
        }
    }
}
