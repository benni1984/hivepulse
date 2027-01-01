import XCTest
@testable import HivePulse

/// With a current local copy the screens read from it and ask the server nothing (#882). No
/// request is stubbed here, so anything that went to the network would fail.
final class LocalReadTests: XCTestCase {

    private var directory: URL!
    private var store: OfflineStore!
    private let writes = WriteTracker()

    override func setUp() {
        super.setUp()
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("local-read-\(UUID().uuidString)", isDirectory: true)
        store = OfflineStore(directory: directory)
        store.adopt(userId: "u-1")
    }

    override func tearDown() {
        try? FileManager.default.removeItem(at: directory)
        super.tearDown()
    }

    private func markSynced() {
        XCTAssertTrue(store.replaceAll([], syncedAt: Date(), ifGeneration: store.generation))
    }

    func test_aCopyThatWasNeverSyncedIsNotCurrent() {
        XCTAssertFalse(store.isCurrent(writes))
    }

    func test_aChangeIsNotReflectedUntilASyncReadPastIt() {
        markSynced()
        XCTAssertTrue(store.isCurrent(writes))

        writes.begin()
        writes.end()
        XCTAssertFalse(store.isCurrent(writes))

        writes.synced(writes.mark())
        XCTAssertTrue(store.isCurrent(writes))
    }

    func test_apiariesAndHivesComeFromTheCopy() async throws {
        markSynced()
        store.rememberApiary(makeApiary(id: "a-1"))
        let hive = makeHive(id: "h-1")
        store.rememberHive(hive)

        let apiaries = try await ApiaryService(store: store, writes: writes).list()
        let hives = try await HiveService(store: store, writes: writes).listForApiary(hive.apiaryId)

        XCTAssertEqual(apiaries.items.map(\.id), ["a-1"])
        XCTAssertEqual(hives.items.map(\.id), ["h-1"])
    }

    func test_anApiaryWithoutHivesIsAnEmptyList() async throws {
        markSynced()

        let hives = try await HiveService(store: store, writes: writes).listForApiary("empty")

        XCTAssertTrue(hives.items.isEmpty)
    }

    func test_aScannedHiveNeedsNoConnection() async throws {
        markSynced()
        let hive = makeHive(id: "h-1")
        store.rememberHive(hive)

        let result = try await HiveService(store: store, writes: writes).resolveQR(token: hive.qrToken)

        guard case .linked(let found) = result else { return XCTFail("expected the stored hive") }
        XCTAssertEqual(found.id, "h-1")
    }

    func test_aDeletedApiaryLeavesTheCopy() {
        store.rememberApiary(makeApiary(id: "a-1"))

        store.forgetApiary(id: "a-1")

        XCTAssertNil(store.apiary(id: "a-1"))
    }
}
