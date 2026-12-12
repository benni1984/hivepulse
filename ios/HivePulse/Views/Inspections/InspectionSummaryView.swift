import SwiftUI

/// What was recorded on one visit, read-only, as short labelled lines. Only what was actually
/// recorded appears, so a visit with three answers is three lines.
///
/// Used twice: as the "Last visit" card at the top of the hive page, which is what the scan lands
/// on, and as each entry on the "Earlier visits" page of the inspection form. The twin of
/// Android's `InspectionSummary` (`ui/inspections/InspectionSummary.kt`); change one, change both.
struct InspectionSummaryView: View {
    let inspection: InspectionOut

    /// The lines, in the order a beekeeper reads a hive: queen, brood, mood, health, notes last.
    /// Static and pure so the unit tests can check them without building a view.
    static func lines(for i: InspectionOut) -> [(label: String, value: String)] {
        func yesNo(_ b: Bool) -> String { NSLocalizedString(b ? "label.yes" : "label.no", comment: "") }
        func label(_ key: String) -> String { NSLocalizedString(key, comment: "") }
        var out: [(String, String)] = []
        if let seen = i.queenSeen {
            var value = yesNo(seen)
            if seen, let color = i.queenColor { value += ", " + NSLocalizedString("queenColor.\(color)", comment: "") }
            out.append((label("field.queenSeen"), value))
        }
        if let v = i.broodFrames { out.append((label("field.broodFrames"), "\(v)")) }
        if let v = i.honeyFrames { out.append((label("field.honeyFrames"), "\(v)")) }
        if let v = i.mood { out.append((label("field.mood"), NSLocalizedString("mood.\(v)", comment: ""))) }
        if let v = i.populationStrength { out.append((label("field.populationStrength"), InspectionScale.strengthLabel(v))) }
        if let v = i.swarmCellsSeen { out.append((label("field.swarmCellsSeen"), yesNo(v))) }
        if let v = i.varroaLevel { out.append((label("field.varroaLevel"), InspectionScale.varroaLabel(v))) }
        if let v = i.treatmentApplied, !v.isEmpty { out.append((label("field.treatmentApplied"), v)) }
        if let v = i.feedingDone {
            var value = yesNo(v)
            if v, let t = i.feedingType, !t.isEmpty { value += ", " + FeedingType.label(t) }
            out.append((label("field.feedingDone"), value))
        }
        if let v = i.weightKg { out.append((label("field.weightKg"), String(format: "%.1f kg", v))) }
        return out
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 8) {
                Text(DayFormat.string(from: inspection.date)).font(.dmSans(16, weight: .bold, relativeTo: .headline))
                if let author = inspection.createdByName {
                    Text(String(format: NSLocalizedString("label.recordedBy", comment: ""), author))
                        .font(.caption).foregroundColor(.secondary)
                }
            }
            ForEach(Array(Self.lines(for: inspection).enumerated()), id: \.offset) { _, line in
                HStack(alignment: .firstTextBaseline) {
                    Text(line.label).font(.subheadline).foregroundColor(.secondary)
                    Spacer()
                    Text(line.value).font(.subheadline).multilineTextAlignment(.trailing)
                }
            }
            if let notes = inspection.notes, !notes.isEmpty {
                Text(notes)
                    .font(.subheadline)
                    .padding(.top, 2)
                    .accessibilityIdentifier("summaryNotes")
            }
        }
        .padding(.vertical, 2)
    }
}

enum InspectionFormPage: Hashable { case now, history }

/// The two pages of the inspection form: what is being recorded now, and the visits before it.
///
/// Swiping sideways or tapping the switch above moves between them. The form itself is the first
/// page and keeps its state, because its `@State` lives in `InspectionFormView`, outside the pager;
/// a page the pager takes off screen loses nothing that was typed. With no earlier visit (a new
/// hive) there is nothing to switch to, so the pager is not built at all.
struct InspectionHistoryPager<Content: View>: View {
    let history: [InspectionOut]
    @Binding var page: InspectionFormPage
    @ViewBuilder let form: () -> Content

    var body: some View {
        if history.isEmpty {
            form()
        } else {
            VStack(spacing: 0) {
                // A visible switch as well as the swipe: a sideways swipe is hard to hit with
                // gloves, and it competes with the frame grids and steppers on the form.
                Picker("", selection: $page) {
                    Text(NSLocalizedString("inspectionForm.pageNow", comment: "")).tag(InspectionFormPage.now)
                    Text(NSLocalizedString("inspectionForm.pageHistory", comment: "")).tag(InspectionFormPage.history)
                }
                .pickerStyle(.segmented)
                .padding(.horizontal)
                .padding(.vertical, 8)
                .accessibilityIdentifier("inspectionPageSwitch")

                TabView(selection: $page) {
                    form().tag(InspectionFormPage.now)
                    List(history) { insp in
                        InspectionSummaryView(inspection: insp)
                    }
                    .accessibilityIdentifier("inspectionHistoryList")
                    .tag(InspectionFormPage.history)
                }
                .tabViewStyle(.page(indexDisplayMode: .never))
            }
        }
    }
}
