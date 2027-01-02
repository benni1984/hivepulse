import XCTest
@testable import HivePulse

/// The same cases Android runs and the server answers (`backend/tests/test_home_fixtures.py`, #882).
final class HomeFromCopyTests: XCTestCase {

    private struct Cases: Decodable { let cases: [Case] }

    private struct Case: Decodable {
        let name: String
        let today: String
        let intervalDays: Int
        let apiaries: [ApiaryOut]
        let hives: [HiveOut]
        let inspections: [InspectionOut]
        let treatments: [PlannedTreatmentOut]
        enum CodingKeys: String, CodingKey {
            case name, today, apiaries, hives, inspections, treatments
            case intervalDays = "interval_days"
        }
    }

    private func data() throws -> Data {
        let url = try XCTUnwrap(Bundle(for: Self.self).url(forResource: "home_cases", withExtension: "json"))
        return try Data(contentsOf: url)
    }

    private func cases() throws -> [Case] {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .hivePulseBackend
        return try decoder.decode(Cases.self, from: data()).cases
    }

    private func expected() throws -> [String: NSDictionary] {
        let root = try XCTUnwrap(JSONSerialization.jsonObject(with: data()) as? [String: Any])
        let cases = try XCTUnwrap(root["cases"] as? [[String: Any]])
        return Dictionary(uniqueKeysWithValues: try cases.map {
            (try XCTUnwrap($0["name"] as? String), try XCTUnwrap($0["expected"] as? NSDictionary))
        })
    }

    private func summary(intervalDays: Int, today: String, inSeason: Bool = true, ad: HomeAd? = nil) -> HomeSummary {
        HomeSummary(
            today: today, inSeason: inSeason, apiaryCount: 0, hiveCount: 0,
            inspections: HomeInspections(intervalDays: intervalDays, overdueCount: 0, dueSoonCount: 0, next: []),
            health: HomeHealth(ok: 0, watch: 0, alert: 0, unknown: 0, attention: []),
            treatments: HomeTreatments(openCount: 0, overdueCount: 0, upcoming: []),
            ad: ad)
    }

    private func compute(_ testCase: Case, last: HomeSummary?) -> HomeSummary {
        HomeFromCopy.summary(
            apiaries: testCase.apiaries, hives: testCase.hives, inspections: testCase.inspections,
            treatments: testCase.treatments, last: last, today: testCase.today)
    }

    func test_theSharedCases() throws {
        let cases = try cases()
        let expected = try expected()
        XCTAssertFalse(cases.isEmpty)
        for testCase in cases {
            let home = compute(testCase, last: summary(intervalDays: testCase.intervalDays, today: testCase.today))
            let got: [String: Any] = [
                "apiary_count": home.apiaryCount,
                "hive_count": home.hiveCount,
                "overdue_count": home.inspections.overdueCount,
                "due_soon_count": home.inspections.dueSoonCount,
                "next": home.inspections.next.map { item -> [Any] in
                    [item.hiveId, item.dueOn, item.overdueDays, item.lastInspectionOn.map { $0 as Any } ?? NSNull()]
                },
                "ok": home.health.ok,
                "watch": home.health.watch,
                "alert": home.health.alert,
                "unknown": home.health.unknown,
                "attention": home.health.attention.map { item -> [Any] in [item.hiveId, item.status, item.reasons] },
                "open_count": home.treatments.openCount,
                "treatments_overdue": home.treatments.overdueCount,
                "upcoming": home.treatments.upcoming.map { item -> [Any] in [item.id, item.overdue] },
            ]
            XCTAssertEqual(got as NSDictionary, expected[testCase.name], testCase.name)
        }
    }

    func test_theIntervalAndTheAnnouncementComeFromTheLastAnswer() throws {
        let testCase = try XCTUnwrap(try cases().first { $0.name == "due hives" })
        let ad = HomeAd(id: "x", label: "Ad", title: "Title", body: "Body", url: nil)

        let home = compute(testCase, last: summary(intervalDays: 30, today: testCase.today, inSeason: false, ad: ad))

        XCTAssertEqual(home.inspections.intervalDays, 30)
        XCTAssertEqual(home.inspections.overdueCount, 0)
        XCTAssertFalse(home.inSeason)
        XCTAssertEqual(home.ad, ad)
    }

    func test_aSeasonThatWasOverLastMonthIsNotSaidToBeOver() throws {
        let testCase = try XCTUnwrap(try cases().first)

        let home = compute(testCase, last: summary(intervalDays: 7, today: "2026-05-30", inSeason: false))

        XCTAssertTrue(home.inSeason)
    }
}
