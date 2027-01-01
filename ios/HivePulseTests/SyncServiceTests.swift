import XCTest
@testable import HivePulse

/// The cases in `Fixtures/sync_cases.json` are run by the Android app too (#882).
final class SyncServiceTests: XCTestCase {

    private var directory: URL!
    private var store: OfflineStore!
    private let writes = WriteTracker()

    override func setUp() {
        super.setUp()
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("SyncServiceTests-\(UUID().uuidString)", isDirectory: true)
        store = OfflineStore(directory: directory)
        store.adopt(userId: "u-1")
    }

    override func tearDown() {
        try? FileManager.default.removeItem(at: directory)
        super.tearDown()
    }

    private static let tables = [
        "apiaries", "hives", "inspections", "treatments", "field_definitions", "moves", "qr_tokens",
    ]

    private struct Case {
        let name: String
        let before: [String: [String]]
        let pages: [SyncSnapshot]
        let disturbedReadings: Int
        let failingPage: Int?
        let synced: Bool
        let expected: [String: [String]]
    }

    private func decode<T: Decodable>(_ type: T.Type, _ object: Any) throws -> T {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .hivePulseBackend
        return try decoder.decode(type, from: JSONSerialization.data(withJSONObject: object))
    }

    private func rawCases() throws -> [[String: Any]] {
        let url = try XCTUnwrap(Bundle(for: Self.self).url(forResource: "sync_cases", withExtension: "json"))
        let root = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any]
        return try XCTUnwrap(root?["cases"] as? [[String: Any]])
    }

    private func cases() throws -> [Case] {
        try rawCases().map { raw in
            Case(
                name: try XCTUnwrap(raw["name"] as? String),
                before: try XCTUnwrap(raw["before"] as? [String: [String]]),
                pages: try decode([SyncSnapshot].self, try XCTUnwrap(raw["pages"])),
                disturbedReadings: try XCTUnwrap(raw["disturbed_readings"] as? Int),
                failingPage: raw["failing_page"] as? Int,
                synced: try XCTUnwrap(raw["synced"] as? Bool),
                expected: try XCTUnwrap(raw["expected"] as? [String: [String]])
            )
        }
    }

    /// Rows that were there before, made from the first case's objects under another id.
    private func seed(_ before: [String: [String]]) throws {
        let pages = try XCTUnwrap(rawCases().first?["pages"] as? [[String: Any]])
        var page: [String: Any] = ["qr_tokens": [String]()]
        for table in Self.tables where table != "qr_tokens" {
            let template = pages.compactMap { ($0[table] as? [[String: Any]])?.first }.first
            page[table] = try (before[table] ?? []).map { id -> [String: Any] in
                var object = try XCTUnwrap(template)
                object["id"] = id
                return object
            }
        }
        XCTAssertTrue(store.replaceAll([try decode(SyncSnapshot.self, page)], syncedAt: Date(),
                                       ifGeneration: store.generation))
        store.forgetLastSync()
    }

    private final class Source: SnapshotSource {
        private let testCase: Case
        private let writes: WriteTracker
        private var disturbed = 0
        private(set) var requests = 0

        init(_ testCase: Case, _ writes: WriteTracker) {
            self.testCase = testCase
            self.writes = writes
        }

        func snapshot(cursor: String?) async throws -> SyncSnapshot {
            requests += 1
            let index = cursor == nil ? 0 : (testCase.pages.firstIndex { $0.nextCursor == cursor } ?? 0) + 1
            if index == testCase.failingPage { throw URLError(.notConnectedToInternet) }
            if index == 0 && disturbed < testCase.disturbedReadings {
                disturbed += 1
                writes.begin()
                writes.end()
            }
            return testCase.pages[index]
        }
    }

    private func service(_ source: any SnapshotSource, signedIn: Bool = true) -> SyncService {
        SyncService(store: store, source: source, writes: writes, signedIn: { signedIn })
    }

    private func rows() -> [String: [String]] {
        Dictionary(uniqueKeysWithValues: Self.tables.map { ($0, store.ids(in: "cached_\($0)")) })
    }

    func test_theSharedCases() async throws {
        let all = try cases()
        XCTAssertFalse(all.isEmpty)
        for testCase in all {
            try seed(testCase.before)
            let synced = await service(Source(testCase, writes)).sync()

            XCTAssertEqual(synced, testCase.synced, testCase.name)
            var expected = testCase.expected
            for table in Self.tables where expected[table] == nil { expected[table] = [] }
            XCTAssertEqual(rows(), expected, testCase.name)
            XCTAssertEqual(store.lastSyncedAt() != nil, testCase.synced, testCase.name)
        }
    }

    func test_aSyncKeepsWhatWaitsForUpload() async throws {
        try store.savePending(PendingInspection(
            clientId: "c-1", hiveId: "h1",
            request: InspectionCreateRequest(
                date: "2026-04-23", queenSeen: nil, queenColor: nil, broodFrames: nil,
                honeyFrames: nil, mood: nil, populationStrength: nil, varroaLevel: nil,
                swarmCellsSeen: nil, treatmentApplied: nil, feedingDone: nil,
                feedingType: nil, weightKg: nil, notes: nil, customFields: [:]
            ),
            createdAt: Date()
        ))
        let first = try XCTUnwrap(cases().first)

        await service(Source(first, writes)).sync()

        XCTAssertEqual(try store.pendingInspections().map(\.clientId), ["c-1"])
        XCTAssertEqual(store.hive(qrToken: "QR1")?.id, "h1")
    }

    func test_nobodySignedInAsksNothing() async throws {
        let source = Source(try XCTUnwrap(cases().first), writes)

        let synced = await service(source, signedIn: false).syncIfStale()

        XCTAssertFalse(synced)
        XCTAssertEqual(source.requests, 0)
    }

    func test_aFreshCopyIsNotReadAgain() async throws {
        let source = Source(try XCTUnwrap(cases().first), writes)
        let sync = service(source)

        let first = await sync.syncIfStale()
        let second = await sync.syncIfStale()

        XCTAssertTrue(first)
        XCTAssertFalse(second)
        XCTAssertEqual(source.requests, 2)
    }

    /// A reading that started before a sign-out must not bring the removed data back.
    func test_nothingIsWrittenOnceTheDataWasRemoved() throws {
        let generation = store.generation
        store.deleteCurrent()
        let page = try XCTUnwrap(cases().first?.pages.first)

        XCTAssertFalse(store.replaceAll([page], syncedAt: Date(), ifGeneration: generation))
        XCTAssertEqual(store.apiaries().count, 0)
    }

    func test_onlyChangesDisturbAReading() {
        func request(_ method: String, _ path: String) -> URLRequest {
            var request = URLRequest(url: URL(string: "https://example.test/api/v1/\(path)")!)
            request.httpMethod = method
            return request
        }
        XCTAssertTrue(WriteTracker.isChange(request("POST", "apiaries")))
        XCTAssertTrue(WriteTracker.isChange(request("DELETE", "inspections/i1")))
        XCTAssertFalse(WriteTracker.isChange(request("GET", "apiaries")))
        XCTAssertFalse(WriteTracker.isChange(request("POST", "auth/refresh")))
    }
}
