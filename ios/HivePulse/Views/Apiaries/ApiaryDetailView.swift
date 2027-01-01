import SwiftUI

struct ApiaryDetailView: View {
    @State private var apiary: ApiaryOut
    @StateObject private var hiveVM = HiveViewModel()
    @StateObject private var apiaryVM = ApiaryViewModel()
    @State private var showEdit = false
    @State private var showAddHive = false
    @State private var showMove = false
    @State private var tourOpensHive = false
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass

    init(apiary: ApiaryOut) {
        _apiary = State(initialValue: apiary)
    }

    private var splitsToolbar: Bool {
        ToolbarSplit.splits(idiom: UIDevice.current.userInterfaceIdiom,
                            horizontalSizeClass: horizontalSizeClass)
    }

    /// Taking hives to where something is in bloom is the owner's to do.
    @ViewBuilder private var moveHivesButton: some View {
        if apiary.isOwner && !hiveVM.hives.isEmpty {
            Button { showMove = true } label: {
                Image(systemName: "arrow.left.arrow.right")
            }
            .accessibilityLabel(NSLocalizedString("moves.title", comment: ""))
            .accessibilityIdentifier("moveHivesButton")
            .tourAnchor(TourAnchors.moveHives)
        }
    }

    @ViewBuilder private var shareApiaryLink: some View {
        if apiary.isOwner {
            NavigationLink(destination: SharingView(target: .apiary(apiary.id), isHive: false)) {
                Image(systemName: "person.2")
            }
            .accessibilityLabel(NSLocalizedString("sharing.title", comment: ""))
            .accessibilityIdentifier("shareApiaryButton")
            .tourAnchor(TourAnchors.shareApiary, observesTap: false)
        }
    }

    // Somebody who has single hives of it cannot edit the apiary around them.
    @ViewBuilder private var treatmentsLink: some View {
        if apiary.canEdit {
            NavigationLink(destination: TreatmentsView(target: .apiary(apiary.id))) {
                Image(systemName: "cross.case")
            }
            .accessibilityLabel(NSLocalizedString("treatments.title", comment: ""))
            .accessibilityIdentifier("apiaryTreatmentsButton")
            .tourAnchor(TourAnchors.treatments, observesTap: false)
        }
    }

    @ViewBuilder private var customFieldsLink: some View {
        if apiary.canEdit {
            NavigationLink(destination: FieldDefinitionsView(apiaryId: apiary.id)) {
                Image(systemName: "slider.horizontal.3")
            }
            .accessibilityLabel(NSLocalizedString("fielddefs.apiaryTitle", comment: ""))
            .accessibilityIdentifier("apiaryFieldsButton")
            .tourAnchor(TourAnchors.customFields, observesTap: false)
        }
    }

    @ViewBuilder private var editApiaryButton: some View {
        if apiary.canEdit {
            Button { showEdit = true } label: {
                Image(systemName: "pencil")
            }
            .accessibilityLabel(NSLocalizedString("action.editApiary", comment: ""))
            .accessibilityIdentifier("editApiaryButton")
        }
    }

    var body: some View {
        Group {
            if hiveVM.isLoading && hiveVM.hives.isEmpty {
                ProgressView()
            // A failed load is not "no hives yet" (#704).
            } else if hiveVM.hives.isEmpty && hiveVM.errorMessage == nil {
                if #available(iOS 17, *) {
                    ContentUnavailableView(
                        NSLocalizedString("empty.hives.title", comment: ""),
                        systemImage: "hexagon",
                        description: Text(NSLocalizedString("empty.hives.description", comment: ""))
                    )
                } else {
                    VStack(spacing: 12) {
                        Image(systemName: "hexagon").font(.largeTitle).foregroundColor(.secondary)
                        Text(NSLocalizedString("empty.hives.title", comment: "")).font(.headline)
                        Text(NSLocalizedString("empty.hives.description", comment: "")).font(.subheadline).foregroundColor(.secondary)
                    }
                    .padding()
                }
            } else {
                List {
                    if let lat = apiary.latitude, let lon = apiary.longitude {
                        Section {
                            Label(
                                String(format: "%.4f, %.4f", lat, lon),
                                systemImage: "location"
                            ).foregroundColor(.secondary)
                        }
                    }

                    Section(NSLocalizedString("section.hives", comment: "")) {
                        ForEach(hiveVM.hives) { hive in
                            NavigationLink(destination: HiveDetailView(hive: hive, apiaryId: apiary.id)) {
                                HiveRow(hive: hive)
                            }
                            .deleteDisabled(!hive.isOwner)
                        }
                        .onDelete { indices in
                            Task {
                                for i in indices { try? await hiveVM.delete(hiveVM.hives[i].id) }
                            }
                        }
                    }
                }
            }
        }
        .navigationTitle(apiary.name)
        .hpScreenBackground()
        // A tour step on a hive: open the first one (#449).
        .tourDepth(1, open: $tourOpensHive, canOpen: !hiveVM.hives.isEmpty,
                   busy: showEdit || showAddHive || showMove)
        .navigationDestination(isPresented: $tourOpensHive) {
            if let first = hiveVM.hives.first { HiveDetailView(hive: first, apiaryId: apiary.id) }
        }
        // Making a hive by hand, as the web has it: a sticker is not needed to start. Not for somebody who was
        // given single hives of this apiary: the server would refuse.
        .hpFloatingButton(NSLocalizedString("action.newHive", comment: ""), identifier: "newHiveButton",
                          isVisible: apiary.canEdit,
                          tourAnchor: TourAnchors.newHive) {
            showAddHive = true
        }
        .toolbar {
            // Five icons do not fit beside the tab bar iPadOS floats in the middle of this row, and
            // what does not fit is folded into a menu no UI test can see (ToolbarSplit). On an iPad
            // the first two move to the leading side; left to right the order is unchanged.
            ToolbarItemGroup(placement: .topBarLeading) {
                if splitsToolbar {
                    moveHivesButton
                    shareApiaryLink
                }
            }
            ToolbarItemGroup(placement: .primaryAction) {
                if !splitsToolbar {
                    moveHivesButton
                    shareApiaryLink
                }
                treatmentsLink
                customFieldsLink
                editApiaryButton
            }
        }
        .task { await hiveVM.load(apiaryId: apiary.id) }
        .reloadOnSync { await hiveVM.load(apiaryId: apiary.id) }
        .refreshable { await hiveVM.load(apiaryId: apiary.id) }
        .sheet(isPresented: $showAddHive) {
            HiveEditView { name, hiveType, acquisitionDate, notes in
                _ = try await hiveVM.create(apiaryId: apiary.id, name: name, hiveType: hiveType,
                                        acquisitionDate: acquisitionDate, notes: notes)
            }
        }
        .sheet(isPresented: $showMove) {
            MoveHivesView(apiaryId: apiary.id, hives: hiveVM.hives) { _ in
                // The hives that left are gone from this list.
                Task { await hiveVM.load(apiaryId: apiary.id) }
            }
        }
        .sheet(isPresented: $showEdit) {
            // Saving used to only close the sheet, so edits (and making an apiary public) were lost.
            ApiaryFormView(mode: .edit(apiary)) { name, desc, lat, lon, addr, isPublic in
                apiary = try await apiaryVM.update(apiary.id, name: name, description: desc,
                                                   latitude: lat, longitude: lon, address: addr,
                                                   isPublic: isPublic)
                showEdit = false
            }
        }
    }
}

struct HiveRow: View {
    let hive: HiveOut
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(hive.name)
                .font(.dmSans(17, weight: .bold, relativeTo: .headline))
                .foregroundColor(.hpStone900)
            HStack(spacing: 8) {
                Text(NSLocalizedString("hiveType.\(hive.hiveType)", comment: ""))
                    .font(.caption)
                    .padding(.horizontal, 8).padding(.vertical, 2)
                    .background(Color.hpAmber.opacity(0.15))
                    .foregroundColor(.hpAmberDark)
                    .cornerRadius(6)
                if let last = hive.lastInspectionAt {
                    Text(last, style: .relative)
                        .font(.caption).foregroundColor(.secondary)
                } else {
                    Text(NSLocalizedString("label.neverInspected", comment: ""))
                        .font(.caption).foregroundColor(.secondary)
                }
            }
        }
        .padding(.vertical, 4)
    }
}
