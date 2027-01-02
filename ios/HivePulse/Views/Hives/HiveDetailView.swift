import SwiftUI

struct HiveDetailView: View {
    @State private var hive: HiveOut
    let apiaryId: String
    @StateObject private var inspectionVM = InspectionViewModel()
    @StateObject private var hiveVM = HiveViewModel()
    @State private var showAddInspection = false
    @State private var editingWaiting: InspectionOut?
    @State private var showEdit = false
    @State private var showMove = false
    /// The hives of this apiary, so the form can offer them with this one ticked.
    @State private var siblings: [HiveOut] = []
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass

    init(hive: HiveOut, apiaryId: String) {
        _hive = State(initialValue: hive)
        self.apiaryId = apiaryId
    }
    @State private var showStats = false
    @State private var showQR = false

    private var splitsToolbar: Bool {
        ToolbarSplit.splits(idiom: UIDevice.current.userInterfaceIdiom,
                            horizontalSizeClass: horizontalSizeClass)
    }

    @ViewBuilder private var shareHiveLink: some View {
        if hive.isOwner {
            NavigationLink(destination: SharingView(target: .hive(hive.id), isHive: true)) {
                Image(systemName: "person.2")
            }
            .accessibilityLabel(NSLocalizedString("sharing.title", comment: ""))
            .accessibilityIdentifier("shareHiveButton")
        }
    }

    private var editHiveButton: some View {
        Button { showEdit = true } label: { Image(systemName: "pencil") }
            .accessibilityLabel(NSLocalizedString("screen.editHive", comment: ""))
            .accessibilityIdentifier("editHiveButton")
    }

    // Both carry a label because iPadOS can fold what does not fit into a menu, and an icon
    // without a label becomes a nameless entry there — for a screen reader as much as for the
    // screenshot tests (#581).
    private var qrButton: some View {
        Button { showQR = true } label: { Image(systemName: "qrcode") }
            .accessibilityLabel(NSLocalizedString("screen.qrCode", comment: ""))
            .accessibilityIdentifier("hiveQRButton")
    }

    private var statsButton: some View {
        Button { showStats = true } label: { Image(systemName: "chart.xyaxis.line") }
            .accessibilityLabel(NSLocalizedString("screen.hiveStats", comment: ""))
            .accessibilityIdentifier("hiveStatsButton")
    }

    var body: some View {
        List {
            // What the scan is for: where did I leave this hive last time. The list is newest
            // first, so a visit still waiting to upload, recorded here a minute ago, is the one.
            if let last = inspectionVM.inspections.first {
                Section(NSLocalizedString("lastVisit.title", comment: "")) {
                    InspectionSummaryView(inspection: last)
                        .accessibilityElement(children: .combine)
                        .accessibilityIdentifier("lastVisitCard")
                }
            }

            Section {
                HiveInfoRow(icon: "hexagon", label: NSLocalizedString("field.hiveType", comment: ""), value: NSLocalizedString("hiveType.\(hive.hiveType)", comment: ""))
                if let date = hive.acquisitionDate {
                    HiveInfoRow(icon: "calendar", label: NSLocalizedString("field.acquisitionDate", comment: ""), value: DayFormat.string(from: date))
                }
                if let lat = hive.latitude, let lon = hive.longitude {
                    HiveInfoRow(icon: "location", label: NSLocalizedString("field.location", comment: ""), value: String(format: "%.4f, %.4f", lat, lon))
                }
                if let notes = hive.notes, !notes.isEmpty {
                    HiveInfoRow(icon: "note.text", label: NSLocalizedString("field.notes", comment: ""), value: notes)
                }
            }

            if !hive.customFields.isEmpty {
                Section(NSLocalizedString("section.customFields", comment: "")) {
                    ForEach(hive.customFields.sorted(by: { $0.key < $1.key }), id: \.key) { key, value in
                        HiveInfoRow(icon: "tag", label: key, value: value.displayString)
                    }
                }
            }

            Section {
                NavigationLink(destination: HiveMovesView(hiveId: hive.id)) {
                    Label(NSLocalizedString("moves.historyTitle", comment: ""), systemImage: "arrow.left.arrow.right")
                }
                .accessibilityIdentifier("hiveMovesLink")
                if hive.isOwner {
                    Button {
                        Task {
                            await hiveVM.load(apiaryId: apiaryId)
                            siblings = hiveVM.hives.contains(where: { $0.id == hive.id }) ? hiveVM.hives : [hive] + hiveVM.hives
                            showMove = true
                        }
                    } label: {
                        Label(NSLocalizedString("moves.moveHive", comment: ""), systemImage: "arrow.triangle.swap")
                    }
                    .accessibilityIdentifier("moveThisHiveButton")
                }
                NavigationLink(destination: TreatmentsView(target: .hive(hive.id))) {
                    Label(NSLocalizedString("treatments.title", comment: ""), systemImage: "cross.case")
                }
                .accessibilityIdentifier("hiveTreatmentsLink")
            }

            Section(NSLocalizedString("section.inspections", comment: "")) {
                // A failed load is not "no inspections yet" (#704).
                if inspectionVM.inspections.isEmpty && !inspectionVM.isLoading && inspectionVM.errorMessage == nil {
                    Text(NSLocalizedString("empty.inspections", comment: ""))
                        .foregroundColor(.secondary)
                } else {
                    ForEach(inspectionVM.inspections) { insp in
                        if insp.isPending {
                            // Recorded without a connection and not uploaded yet: it opens
                            // straight in the form.
                            Button { editingWaiting = insp } label: { InspectionRow(inspection: insp) }
                                .buttonStyle(.plain)
                        } else {
                            NavigationLink(destination: InspectionDetailView(inspection: insp, hiveId: hive.id, apiaryId: apiaryId, inspectionVM: inspectionVM)) {
                                InspectionRow(inspection: insp)
                            }
                        }
                    }
                    .onDelete { indices in
                        Task {
                            for i in indices {
                                let inspection = inspectionVM.inspections[i]
                                try? await inspectionVM.delete(inspection.id)
                            }
                        }
                    }
                    if inspectionVM.isLoading {
                        HStack { Spacer(); ProgressView(); Spacer() }
                    }
                }
            }
        }
        .navigationTitle(hive.name)
        .hpScreenBackground()
        .tourDepth(2, busy: showAddInspection || showEdit || showMove || showStats || showQR)
        .toolbar {
            // On an iPad the first two go to the leading side, so that none of the four is folded
            // into a menu beside the floating tab bar (ToolbarSplit). Order stays share, edit, QR,
            // statistics, read from left to right.
            ToolbarItemGroup(placement: .topBarLeading) {
                if splitsToolbar {
                    shareHiveLink
                    editHiveButton
                }
            }
            ToolbarItemGroup(placement: .primaryAction) {
                if !splitsToolbar {
                    shareHiveLink
                    editHiveButton
                }
                qrButton
                statsButton
            }
        }
        .hpFloatingButton(NSLocalizedString("action.newInspection", comment: ""), identifier: "newInspectionButton",
                          tourAnchor: TourAnchors.newInspection) {
            showAddInspection = true
        }
        .task { await inspectionVM.load(hiveId: hive.id) }
        .reloadOnSync { await inspectionVM.load(hiveId: hive.id) }
        .refreshable { await inspectionVM.load(hiveId: hive.id) }
        .sheet(item: $editingWaiting) { waiting in
            InspectionFormView(hiveId: hive.id, apiaryId: apiaryId, mode: .edit(waiting)) { req in
                try await inspectionVM.update(waiting.id, request: req)
                editingWaiting = nil
                await inspectionVM.load(hiveId: hive.id)
            }
        }
        .sheet(isPresented: $showAddInspection) {
            InspectionFormView(hiveId: hive.id, apiaryId: apiaryId, mode: .create,
                               history: inspectionVM.inspections) { req in
                _ = try await inspectionVM.create(hiveId: hive.id, request: req)
                showAddInspection = false
            }
        }
        .sheet(isPresented: $showEdit) {
            HiveEditView(hive: hive) { name, hiveType, acquisitionDate, notes in
                hive = try await hiveVM.update(hive.id, name: name, hiveType: hiveType,
                                               notes: notes, acquisitionDate: acquisitionDate)
            }
        }
        .sheet(isPresented: $showMove) {
            MoveHivesView(apiaryId: apiaryId, hives: siblings, selected: [hive.id]) { _ in
                // The hive stands in another apiary now.
                Task { if let moved = try? await HiveService().get(hive.id) { hive = moved } }
            }
        }
        .sheet(isPresented: $showStats) {
            NavigationStack { HiveStatsView(hiveId: hive.id, hiveName: hive.name) }
        }
        .sheet(isPresented: $showQR) {
            NavigationStack { HiveQRView(hive: hive) }
        }
    }
}

private struct HiveInfoRow: View {
    let icon: String
    let label: String
    let value: String
    var body: some View {
        Label {
            HStack {
                Text(label).foregroundColor(.secondary)
                Spacer()
                Text(value).multilineTextAlignment(.trailing)
            }
        } icon: {
            Image(systemName: icon).foregroundColor(.hpAmberDark)
        }
    }
}

private struct InspectionRow: View {
    let inspection: InspectionOut
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack(spacing: 8) {
                Text(DayFormat.string(from: inspection.date)).font(.dmSans(16, weight: .bold, relativeTo: .headline))
                if let author = inspection.createdByName {
                    Text(String(format: NSLocalizedString("label.recordedBy", comment: ""), author))
                        .font(.caption).foregroundColor(.secondary)
                }
                if inspection.isPending {
                    Label(NSLocalizedString("offline.pendingUpload", comment: ""), systemImage: "icloud.and.arrow.up")
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .accessibilityIdentifier("pendingUploadBadge")
                }
            }
            HStack(spacing: 12) {
                if let mood = inspection.mood {
                    Label(NSLocalizedString("mood.\(mood)", comment: ""), systemImage: moodIcon(mood))
                        .font(.caption).foregroundColor(moodColor(mood))
                }
                if let level = inspection.varroaLevel {
                    Label(InspectionScale.varroaLabel(level), systemImage: "ant").font(.caption).foregroundColor(.secondary)
                }
                if inspection.queenSeen == true {
                    Label(NSLocalizedString("label.queenSeen", comment: ""), systemImage: "crown")
                        .font(.caption).foregroundColor(.hpAmberDark)
                }
            }
        }
        .padding(.vertical, 2)
    }

    private func moodIcon(_ mood: String) -> String {
        switch mood {
        case "calm": return "face.smiling"
        case "nervous": return "face.dashed"
        case "aggressive": return "bolt.circle"
        default: return "face.smiling"
        }
    }

    private func moodColor(_ mood: String) -> Color {
        switch mood {
        case "calm": return .hpGreen
        case "nervous": return .hpAmberDark
        case "aggressive": return .hpRed
        default: return .secondary
        }
    }
}
