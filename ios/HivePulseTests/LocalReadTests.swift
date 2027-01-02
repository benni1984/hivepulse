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

    private func makeTreatment(_ id: String, due: String, done: String? = nil, hive: String = "h-1") -> PlannedTreatmentOut {
        PlannedTreatmentOut(
            id: id, target: TreatmentTarget(type: "hive", id: hive, name: "Berta"), apiaryName: "Meadow",
            product: "Oxalic", dueOn: due, note: nil, amount: nil, withdrawalDays: nil, doneOn: done,
            hiveCountTreated: nil, overdue: false, createdByName: nil, createdAt: Date())
    }

    private func makeMove(_ id: String, hive: String, on: String) -> HiveMoveOut {
        HiveMoveOut(
            id: id, hiveId: hive, hiveName: "Berta", movedOn: on, forage: nil, note: nil,
            from: MovePlace(apiaryId: "a-1", name: "Meadow", latitude: nil, longitude: nil),
            to: MovePlace(apiaryId: "a-2", name: "Heath", latitude: nil, longitude: nil),
            createdByName: nil, createdAt: Date())
    }

    func test_treatmentsComeFromTheCopyEarliestFirstAndOverdueAsOfToday() async throws {
        markSynced()
        store.rememberTreatment(makeTreatment("later", due: "2999-01-01"))
        store.rememberTreatment(makeTreatment("late", due: "2000-01-01"))
        store.rememberTreatment(makeTreatment("done", due: "2000-01-01", done: "2000-01-02"))
        store.rememberTreatment(makeTreatment("other", due: "2000-01-01", hive: "h-2"))
        let service = TreatmentService(store: store, writes: writes)

        let open = try await service.list(TreatmentFilter(status: "open", hiveId: "h-1"))
        let done = try await service.list(TreatmentFilter(status: "done", hiveId: "h-1"))

        XCTAssertEqual(open.map(\.id), ["late", "later"])
        XCTAssertEqual(open.map(\.overdue), [true, false])
        XCTAssertEqual(done.map(\.id), ["done"])
    }

    func test_movesComeFromTheCopyNewestFirst() async throws {
        markSynced()
        let hive = makeHive(id: "h-1")
        store.rememberHive(hive)
        store.rememberApiary(makeApiary(id: hive.apiaryId))
        store.rememberMoves([makeMove("old", hive: "h-1", on: "2026-04-01"),
                             makeMove("new", hive: "h-1", on: "2026-06-01"),
                             makeMove("x", hive: "h-2", on: "2026-05-01")])
        let service = MoveService(store: store, writes: writes)

        let history = try await service.moves(forHive: "h-1")
        let overview = try await service.overview(from: "2026-05-01", to: nil)

        XCTAssertEqual(history.map(\.id), ["new", "old"])
        XCTAssertEqual(overview.map(\.id), ["new"])
    }

    func test_theHomeSummaryIsWorkedOutOnlyFromASyncedCopy() async {
        let queue = OfflineInspectionQueue(store: store)
        let before = await HomeService(store: store, queue: queue).local()
        XCTAssertNil(before)

        markSynced()
        store.rememberApiary(makeApiary(id: "a-1"))
        let after = await HomeService(store: store, queue: queue).local()

        XCTAssertEqual(after?.apiaryCount, 1)
    }
}
