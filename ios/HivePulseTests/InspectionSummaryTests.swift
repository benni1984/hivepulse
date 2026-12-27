import XCTest
@testable import HivePulse

/// The lines of the "Last visit" card and of the inspection form's "Earlier visits" page.
final class InspectionSummaryTests: XCTestCase {

    private func visit(queenSeen: Bool? = nil, queenColor: String? = nil, brood: Int? = nil,
                       mood: String? = nil, notes: String? = nil) -> InspectionOut {
        InspectionOut(id: "i-1", hiveId: "h-1", date: "2026-05-01",
                      queenSeen: queenSeen, queenColor: queenColor, broodFrames: brood, honeyFrames: nil,
                      mood: mood, populationStrength: nil, varroaLevel: nil, varroaCount: nil,
                      swarmCellsSeen: nil, treatmentApplied: nil, feedingDone: nil,
                      feedingType: nil, weightKg: nil, notes: notes,
                      customFields: [:], clientId: nil, createdAt: Date())
    }

    func test_a_visit_with_nothing_recorded_has_no_lines() {
        XCTAssertTrue(InspectionSummaryView.lines(for: visit()).isEmpty)
    }

    func test_only_what_was_recorded_appears_and_the_queen_comes_first() {
        let lines = InspectionSummaryView.lines(for: visit(queenSeen: true, brood: 6, mood: "calm"))
        XCTAssertEqual(lines.count, 3)
        XCTAssertEqual(lines.first?.label, NSLocalizedString("field.queenSeen", comment: ""))
        XCTAssertEqual(lines.first?.value, NSLocalizedString("label.yes", comment: ""))
        XCTAssertEqual(lines[1].value, "6")
    }

    func test_the_queen_colour_is_named_only_when_she_was_seen() {
        let seen = InspectionSummaryView.lines(for: visit(queenSeen: true, queenColor: "yellow"))
        XCTAssertTrue(seen[0].value.hasSuffix(NSLocalizedString("queenColor.yellow", comment: "")))

        let notSeen = InspectionSummaryView.lines(for: visit(queenSeen: false, queenColor: "yellow"))
        XCTAssertEqual(notSeen[0].value, NSLocalizedString("label.no", comment: ""))
    }
}
