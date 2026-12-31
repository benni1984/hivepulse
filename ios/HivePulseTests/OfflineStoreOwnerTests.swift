import XCTest
@testable import HivePulse

/// Whose offline data this is (#469).
///
/// Nothing used to say. What kept one beekeeper's hives from the next was that signing out
/// cleared the directory — which works exactly as long as everybody signs out, and #467 is the
/// case where nobody does: the session simply ran out.
///
/// Clearing on expiry as well would have been the easy answer and the wrong one. An inspection
/// waiting in the queue was recorded at a hive with no signal and exists nowhere else until it
/// uploads; losing it because an access token aged past thirty days is worse than the dead end
/// that started this. So the data carries an owner, and is cleared when a *different* account
/// signs in — a stronger guarantee than the old one, because it does not depend on anybody
/// having signed out properly.
final class OfflineStoreOwnerTests: XCTestCase {

    private var directory: URL!
    private var store: OfflineStore!

    override func setUp() {
        super.setUp()
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("OfflineStoreOwnerTests-\(UUID().uuidString)", isDirectory: true)
        store = OfflineStore(directory: directory)
    }

    override func tearDown() {
        try? FileManager.default.removeItem(at: directory)
        store = nil
        directory = nil
        super.tearDown()
    }

    private func visit(_ clientId: String = "c-1") -> PendingInspection {
        PendingInspection(
            clientId: clientId, hiveId: "h-1",
            request: InspectionCreateRequest(
                date: "2026-04-23", queenSeen: nil, queenColor: nil, broodFrames: nil,
                honeyFrames: nil, mood: nil, populationStrength: nil, varroaLevel: nil,
                swarmCellsSeen: nil, treatmentApplied: nil, feedingDone: nil,
                feedingType: nil, weightKg: nil, notes: nil, customFields: [:]
            ),
            createdAt: Date()
        )
    }

    private func queued() throws -> [String] {
        try store.pendingInspections().map(\.clientId)
    }

    func test_theSameBeekeeperFindsTheirQueuedVisitsWhereTheyLeftThem() throws {
        store.adopt(userId: "u-1")
        try store.savePending(visit())

        store.adopt(userId: "u-1")

        XCTAssertEqual(try queued(), ["c-1"])
        XCTAssertEqual(store.owner, "u-1")
    }

    func test_aDifferentAccountFindsNothingToReadAndNothingToUpload() throws {
        store.adopt(userId: "u-1")
        try store.savePending(visit())
        store.replaceApiaries([makeApiary(id: "a-1")])

        store.adopt(userId: "u-2")

        XCTAssertEqual(try queued(), [])
        XCTAssertTrue(store.apiaries().isEmpty)
        XCTAssertEqual(store.owner, "u-2")
    }

    func test_theFirstAccountFindsItsQueueAgainAfterAnotherOneSignedIn() throws {
        store.adopt(userId: "u-1")
        try store.savePending(visit())
        store.adopt(userId: "u-2")

        store.adopt(userId: "u-1")

        XCTAssertEqual(try queued(), ["c-1"])
    }

    func test_dataFromBeforeAnybodyWasRecordedBelongsToWhoeverIsSigningIn() throws {
        // Opened before any owner was recorded: it was written by the account that is signing in.
        try store.savePending(visit())

        store.adopt(userId: "u-1")

        XCTAssertEqual(try queued(), ["c-1"])
    }

    func test_deletingRemovesOnlyTheSignedInAccount() throws {
        store.adopt(userId: "u-1")
        try store.savePending(visit("c-1"))
        store.adopt(userId: "u-2")
        try store.savePending(visit("c-2"))

        store.deleteCurrent()

        XCTAssertEqual(try queued(), [])
        store.adopt(userId: "u-1")
        XCTAssertEqual(try queued(), ["c-1"])
    }

    func test_theOwnerSurvivesAnotherStoreOpeningTheSameDirectory() {
        // The owner lives beside the data, not in UserDefaults, so the two can only be lost
        // together.
        store.adopt(userId: "u-1")

        XCTAssertEqual(OfflineStore(directory: directory).owner, "u-1")
    }

    // MARK: - The files of earlier versions

    private func writeLegacy<T: Encodable>(_ value: T, as name: String) throws {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try encoder.encode(value).write(to: directory.appendingPathComponent("\(name).json"))
    }

    private func exists(_ name: String) -> Bool {
        FileManager.default.fileExists(atPath: directory.appendingPathComponent("\(name).json").path)
    }

    func test_queuedVisitsAndTheCacheOfAnEarlierVersionAreTakenOver() throws {
        try writeLegacy([visit()], as: "pending-inspections")
        try writeLegacy([makeApiary(id: "a-1")], as: "apiaries")
        try writeLegacy(["h-1": makeHive(id: "h-1")], as: "hives-by-id")
        try writeLegacy([makeInspection(id: "i-1")], as: "inspections-h-1")

        XCTAssertEqual(try queued(), ["c-1"])
        XCTAssertEqual(store.apiaries().map(\.id), ["a-1"])
        XCTAssertNotNil(store.hive(id: "h-1"))
        XCTAssertFalse(store.inspections(hiveId: makeInspection(id: "i-1").hiveId).isEmpty)
        XCTAssertFalse(exists("pending-inspections"))
        XCTAssertFalse(exists("apiaries"))
    }

    func test_theEarlierVersionsFilesGoToTheirOwnerWhenSomebodyElseSignsIn() throws {
        try writeLegacy("u-1", as: "owner-user-id")
        try writeLegacy([visit()], as: "pending-inspections")

        store.adopt(userId: "u-2")

        XCTAssertEqual(try queued(), [])
        store.adopt(userId: "u-1")
        XCTAssertEqual(try queued(), ["c-1"])
    }

    func test_aQueueFileThatCannotBeDecodedIsKeptOnTheDevice() throws {
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try Data("not a queue".utf8).write(to: directory.appendingPathComponent("pending-inspections.json"))

        XCTAssertEqual(try queued(), [])

        let files = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        XCTAssertTrue(files.contains { (try? Data(contentsOf: $0)) == Data("not a queue".utf8) }, "\(files)")
    }

    func test_aQueueFileThatCannotBeReadStaysForTheNextTime() throws {
        // A directory in the file's place: reading fails the way a locked file does.
        let file = directory.appendingPathComponent("pending-inspections.json")
        try FileManager.default.createDirectory(at: file, withIntermediateDirectories: true)

        try store.savePending(visit())

        XCTAssertEqual(try queued(), ["c-1"])
        XCTAssertTrue(FileManager.default.fileExists(atPath: file.path))
    }

    func test_aDatabaseThatIsNotOneIsMovedAsideNotDeleted() throws {
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let junk = Data(repeating: 0x41, count: 4096)
        try junk.write(to: directory.appendingPathComponent("offline.db"))

        try store.savePending(visit())

        let files = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        XCTAssertTrue(files.contains { (try? Data(contentsOf: $0)) == junk }, "\(files)")
        XCTAssertEqual(try queued(), ["c-1"])
    }
}
