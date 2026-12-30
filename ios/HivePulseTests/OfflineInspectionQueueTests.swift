import XCTest
@testable import HivePulse

/// An inspection recorded at the apiary must never be lost, must never be stored twice,
/// and a rejection from the server must be told to the person who is still looking at the form.
final class OfflineInspectionQueueTests: XCTestCase {

    private var directory: URL!
    private var store: OfflineStore!
    private var service: MockInspectionService!
    private var queue: OfflineInspectionQueue!

    override func setUp() async throws {
        try await super.setUp()
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("offline-tests-\(UUID().uuidString)", isDirectory: true)
        store = OfflineStore(directory: directory)
        service = MockInspectionService()
        queue = OfflineInspectionQueue(store: store, service: service)
    }

    override func tearDown() async throws {
        try? FileManager.default.removeItem(at: directory)
        try await super.tearDown()
    }

    private func request(notes: String = "Ruhig") -> InspectionCreateRequest {
        InspectionCreateRequest(
            date: "2026-04-23", queenSeen: true, queenColor: nil, broodFrames: 5,
            honeyFrames: 2, mood: "calm", populationStrength: 3, varroaLevel: 1,
            swarmCellsSeen: false, treatmentApplied: nil, feedingDone: false,
            feedingType: nil, weightKg: nil, notes: notes, customFields: [:]
        )
    }

    private var offline: Error { URLError(.notConnectedToInternet) }

    func test_onlineSave_reachesTheServerAndLeavesNothingQueued() async throws {
        service.createResult = .success(makeInspection(id: "i-1"))

        let result = try await queue.submit(hiveId: "h-1", request: request())

        XCTAssertEqual(result.id, "i-1")
        XCTAssertFalse(result.isPending)
        let count = await queue.count
        XCTAssertEqual(count, 0)
        XCTAssertNotNil(service.lastRequest?.clientId, "a client_id is always sent")
    }

    func test_withoutAConnection_theVisitIsQueuedAndReturnedAsPending() async throws {
        service.createResult = .failure(offline)

        let result = try await queue.submit(hiveId: "h-1", request: request())

        XCTAssertTrue(result.isPending)
        XCTAssertEqual(result.date, "2026-04-23")
        XCTAssertEqual(result.broodFrames, 5)
        let count = await queue.count
        XCTAssertEqual(count, 1)
    }

    func test_aRejectionFromTheServerIsReportedNotQueued() async throws {
        service.createResult = .failure(APIError.validation("brood_frames"))

        do {
            _ = try await queue.submit(hiveId: "h-1", request: request())
            XCTFail("expected the validation error to surface")
        } catch {
            // expected
        }
        let count = await queue.count
        XCTAssertEqual(count, 0, "a refused visit must not sit in the queue forever")
    }

    func test_queuedVisitsSurviveANewQueueInstance() async throws {
        service.createResult = .failure(offline)
        _ = try await queue.submit(hiveId: "h-1", request: request())

        // The app was closed and started again
        let restarted = OfflineInspectionQueue(store: OfflineStore(directory: directory), service: service)
        let pending = await restarted.pending(hiveId: "h-1")

        XCTAssertEqual(pending.count, 1)
        XCTAssertTrue(pending[0].isPending)
    }

    func test_flushUploadsEveryQueuedVisitWithItsOriginalClientId() async throws {
        service.createResult = .failure(offline)
        let first = try await queue.submit(hiveId: "h-1", request: request(notes: "first"))
        _ = try await queue.submit(hiveId: "h-2", request: request(notes: "second"))

        service.createResult = .success(makeInspection())
        let remaining = await queue.flush()

        XCTAssertEqual(remaining, 0)
        XCTAssertEqual(service.sentRequests.count, 4, "two offline attempts plus two retries")
        let retriedIds = service.sentRequests.suffix(2).compactMap(\.clientId)
        XCTAssertTrue(retriedIds.contains(first.clientId ?? ""), "the retry carries the original id")
    }

    func test_flushStopsAtTheFirstOfflineFailureAndKeepsTheEntries() async throws {
        service.createResult = .failure(offline)
        _ = try await queue.submit(hiveId: "h-1", request: request())
        _ = try await queue.submit(hiveId: "h-2", request: request())

        let remaining = await queue.flush()

        XCTAssertEqual(remaining, 2, "nothing is lost while there is still no connection")
    }

    private var refusals: [APIError] {
        [.rejected("forbidden"), .notFound("hive gone"), .conflict("taken"), .validation("brood_frames")]
    }

    private var forNow: [APIError] {
        [.unauthorized, .tooManyRequests("slow down"), .server("503")]
    }

    func test_flushNeverDeletesAnEntryTheServerDidNotConfirm() async throws {
        service.createResult = .failure(offline)
        _ = try await queue.submit(hiveId: "h-1", request: request())

        for error in refusals + forNow {
            service.createResult = .failure(error)
            await queue.flush()
            let count = await queue.count
            XCTAssertEqual(count, 1, "\(error) must not cost the visit")
        }
    }

    func test_aRefusedEntryDoesNotBlockTheOnesBehindIt() async throws {
        service.createResult = .failure(offline)
        _ = try await queue.submit(hiveId: "gone", request: request())
        _ = try await queue.submit(hiveId: "h-2", request: request())

        service.createResult = .success(makeInspection())
        service.createErrorByHive = ["gone": APIError.notFound("hive gone")]
        let remaining = await queue.flush()

        XCTAssertEqual(remaining, 0, "nothing left that another try would help")
        let parked = await queue.pending(hiveId: "gone")
        XCTAssertEqual(parked.count, 1)
        let sent = await queue.pending(hiveId: "h-2")
        XCTAssertEqual(sent.count, 0)
    }

    func test_anExpiredSessionOrARateLimitStopsTheFlushAndKeepsEverything() async throws {
        service.createResult = .failure(offline)
        _ = try await queue.submit(hiveId: "h-1", request: request())
        _ = try await queue.submit(hiveId: "h-2", request: request())

        for error in [APIError.unauthorized, .tooManyRequests("slow down")] {
            service.sentRequests = []
            service.createResult = .failure(error)
            let remaining = await queue.flush()
            XCTAssertEqual(remaining, 2)
            XCTAssertEqual(service.sentRequests.count, 1, "the rest would fare no better")
        }
    }

    func test_aFirstAttemptThatFailsForNowLeavesTheVisitQueued() async throws {
        for (index, error) in forNow.enumerated() {
            service.createResult = .failure(error)
            let result = try await queue.submit(hiveId: "h-1", request: request())
            XCTAssertTrue(result.isPending, "\(error)")
            let count = await queue.count
            XCTAssertEqual(count, index + 1)
        }
    }

    // MARK: - A queue file that cannot be read is never overwritten

    private var queueFile: URL { directory.appendingPathComponent("pending-inspections.json") }

    func test_aFileThatCannotBeDecodedIsKeptBesideTheNewQueue() async throws {
        try Data("not a queue".utf8).write(to: queueFile)
        service.createResult = .failure(offline)

        _ = try await queue.submit(hiveId: "h-1", request: request())

        let files = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        XCTAssertTrue(files.contains { (try? Data(contentsOf: $0)) == Data("not a queue".utf8) },
                      "what could not be read is still on the device: \(files)")
        let count = await queue.count
        XCTAssertEqual(count, 1, "and the new visit is queued")
    }

    func test_aFileThatCannotBeReadIsLeftAloneAndTheVisitIsNotClaimedAsStored() async throws {
        // A directory in the file's place: reading fails the way a locked or damaged file does.
        try FileManager.default.createDirectory(at: queueFile, withIntermediateDirectories: true)
        let inside = queueFile.appendingPathComponent("keep")
        try Data("keep".utf8).write(to: inside)
        service.createResult = .failure(offline)

        do {
            _ = try await queue.submit(hiveId: "h-1", request: request())
            XCTFail("a visit that is not stored must not be reported as queued")
        } catch {}
        await queue.flush()

        XCTAssertEqual(try Data(contentsOf: inside), Data("keep".utf8))
    }

    func test_pendingVisitsAreListedForTheirOwnHive() async throws {
        service.createResult = .failure(offline)
        _ = try await queue.submit(hiveId: "h-1", request: request())
        _ = try await queue.submit(hiveId: "h-2", request: request())

        let forFirst = await queue.pending(hiveId: "h-1")
        XCTAssertEqual(forFirst.count, 1)
        XCTAssertEqual(forFirst[0].hiveId, "h-1")
    }

    func test_signingOutClearsTheQueue() async throws {
        service.createResult = .failure(offline)
        _ = try await queue.submit(hiveId: "h-1", request: request())

        await queue.clear()

        let count = await queue.count
        XCTAssertEqual(count, 0)
    }
}
