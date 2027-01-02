import SwiftUI

/// The pages the list's toolbar opens.
enum ApiaryListPage {
    case stats, qrBatches, moves, year
}

/// The page itself, so the phone's `NavigationLink` and the iPad's detail column show the same thing.
struct ApiaryListPageView: View {
    let page: ApiaryListPage
    @EnvironmentObject var apiaryVM: ApiaryViewModel

    var body: some View {
        switch page {
        case .stats: OverviewStatsView().environmentObject(apiaryVM)
        case .qrBatches: QRBatchListView()
        case .moves: MovesOverviewView()
        case .year: BeekeepingYearView()
        }
    }
}

struct ApiaryListView: View {
    @EnvironmentObject var apiaryVM: ApiaryViewModel
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass
    /// Set by the iPad's two-column layout: a row then chooses what the detail column shows
    /// instead of pushing the apiary onto this column. Without it the list behaves as ever.
    var onSelect: ((ApiaryOut) -> Void)? = nil
    var selectedId: String? = nil
    /// Set by the same layout: a toolbar icon then asks the detail column to show its page. A
    /// `NavigationLink` in the sidebar put the page on a stack the detail column's selection does
    /// not reach, so picking an apiary left it open with no way out (run 49315236643).
    var onOpenPage: ((ApiaryListPage) -> Void)? = nil
    @StateObject private var invitationsVM = InvitationsViewModel()
    @StateObject private var homeVM = HomeSummaryViewModel()
    /// Important announcements (#736), shown above the list until dismissed.
    @StateObject private var newsVM = NewsViewModel()
    @State private var showNews = false
    @StateObject private var syncStatus = SyncStatusModel()
    @EnvironmentObject private var authVM: AuthViewModel
    @State private var showCreate = false
    /// Asked once, three days in (#546). `false` until the store has been read in `.task`, so
    /// the card never flashes at somebody who has already answered.
    @State private var askForFeedback = false
    /// One store, not one per call: both the question and the answer read the same preferences,
    /// and two instances would be two chances to disagree about which key holds what.
    private let onboarding = OnboardingStore()
    @State private var showRedeem = false
    @State private var tourOpensApiary = false
    @State private var pastedLink = ""

    /// Invitations to an existing account just show up above the list. A link is only needed for one made to an
    /// address that had no account and who signed up with a password; the website takes the link by itself.

    private var redeemInvitationButton: some View {
        Button { showRedeem = true } label: {
            // A round amber button with an icon, the same in every language: the words were a
            // line of prose that ran into the create button in German (#553 and after).
            Image(systemName: "person.badge.plus")
                .font(.system(size: 22, weight: .bold))
                .foregroundColor(.hpStone900)
                .frame(width: 56, height: 56)
                .background(Color.hpAmber)
                .clipShape(Circle())
                .shadow(color: .black.opacity(0.2), radius: 4, y: 2)
        }
        .buttonStyle(.plain)
        .accessibilityLabel(NSLocalizedString("invitation.redeemTitle", comment: ""))
        .accessibilityIdentifier("redeemInvitationButton")
    }

    @ViewBuilder private var newsBanner: some View {
        if let entry = newsVM.banner {
            NewsBannerCard(entry: entry, onOpen: { showNews = true },
                           onDismiss: { newsVM.dismissBanner(entry.id) })
        }
    }

    /// Both buttons end it, for good, on this device.
    private func answeredFeedback() {
        onboarding.hasAskedForFeedback = true
        askForFeedback = false
    }

    private var splitsToolbar: Bool {
        ToolbarSplit.splits(idiom: UIDevice.current.userInterfaceIdiom,
                            horizontalSizeClass: horizontalSizeClass)
    }

    /// On a wide iPad the icon asks the detail column for the page (`onOpenPage`); everywhere else
    /// it is the `NavigationLink` it always was. The phone's destinations are written out in each
    /// link and not routed through `ApiaryListPageView`: that wrapper made the statistics page
    /// never appear on an iPhone (run 49517441734).
    private func openPage(_ page: ApiaryListPage, systemImage: String) -> some View {
        Button { onOpenPage?(page) } label: { Image(systemName: systemImage) }
    }

    @ViewBuilder
    private var statsLink: some View {
        Group {
            if onOpenPage != nil {
                openPage(.stats, systemImage: "chart.bar")
            } else {
                NavigationLink {
                    OverviewStatsView()
                        .environmentObject(apiaryVM)
                } label: {
                    Image(systemName: "chart.bar")
                }
            }
        }
        .accessibilityLabel(NSLocalizedString("screen.statsOverview", comment: ""))
    }

    // Same place as Android's apiary list top bar — printing QR codes is a field task,
    // not a settings chore, so it must not hide in Settings.
    @ViewBuilder
    private var qrBatchesLink: some View {
        Group {
            if onOpenPage != nil {
                openPage(.qrBatches, systemImage: "printer")
            } else {
                NavigationLink {
                    QRBatchListView()
                } label: {
                    Image(systemName: "printer")
                }
            }
        }
        .accessibilityLabel(NSLocalizedString("screen.qrBatches", comment: ""))
        .accessibilityIdentifier("qrBatchesButton")
        .tourAnchor(TourAnchors.qrBatches, observesTap: false)
    }

    @ViewBuilder
    private var movesLink: some View {
        Group {
            if onOpenPage != nil {
                openPage(.moves, systemImage: "map")
            } else {
                NavigationLink {
                    MovesOverviewView()
                } label: {
                    Image(systemName: "map")
                }
            }
        }
        .accessibilityLabel(NSLocalizedString("moves.overviewTitle", comment: ""))
        .accessibilityIdentifier("movesOverviewButton")
        .tourAnchor(TourAnchors.movesOverview, observesTap: false)
    }

    @ViewBuilder
    private var beekeepingYearLink: some View {
        Group {
            if onOpenPage != nil {
                openPage(.year, systemImage: "calendar")
            } else {
                NavigationLink {
                    BeekeepingYearView()
                } label: {
                    Image(systemName: "calendar")
                }
            }
        }
        .accessibilityLabel(NSLocalizedString("calendar.title", comment: ""))
        .accessibilityIdentifier("beekeepingYearButton")
        .tourAnchor(TourAnchors.beekeepingYear, observesTap: false)
    }

    var body: some View {
        Group {
            if apiaryVM.isLoading && apiaryVM.apiaries.isEmpty {
                ProgressView()
            // A failed load is not "no apiaries yet" (#704).
            } else if apiaryVM.apiaries.isEmpty && invitationsVM.invitations.isEmpty && apiaryVM.errorMessage == nil {
                VStack(spacing: 8) {
                    if #available(iOS 17, *) {
                        ContentUnavailableView(
                            NSLocalizedString("empty.apiaries.title", comment: ""),
                            systemImage: "map",
                            description: Text(NSLocalizedString("empty.apiaries.description", comment: ""))
                        )
                    } else {
                        VStack(spacing: 12) {
                            Image(systemName: "map").font(.largeTitle).foregroundColor(.secondary)
                            Text(NSLocalizedString("empty.apiaries.title", comment: "")).font(.headline)
                            Text(NSLocalizedString("empty.apiaries.description", comment: "")).font(.subheadline).foregroundColor(.secondary)
                        }
                        .padding()
                    }
                    // Here too, and not only over a full list: somebody who has kept the app for
                    // three days without naming a single colony is exactly who to ask why.
                    newsBanner
                        .padding(.horizontal)
                    if askForFeedback {
                        FeedbackPromptCard(onAnswered: answeredFeedback)
                            .padding(.horizontal)
                    }
                }
            } else {
                List {
                    if let status = syncStatus.text {
                        Text(status)
                            .font(.dmSans(13))
                            .foregroundColor(.secondary)
                            .listRowBackground(Color.clear)
                            .accessibilityIdentifier("syncStatus")
                    }
                    if syncStatus.refused > 0 {
                        NavigationLink {
                            NotUploadedView()
                        } label: {
                            Text(String(format: NSLocalizedString("notUploaded.open", comment: ""), syncStatus.refused))
                                .font(.dmSans(14, weight: .medium))
                        }
                        .accessibilityIdentifier("showRefused")
                    }
                    if newsVM.banner != nil {
                        // An important announcement above the question: it is news the beekeeper
                        // should read, the card below is only us asking.
                        Section { newsBanner }
                    }
                    if askForFeedback {
                        Section { FeedbackPromptCard(onAnswered: answeredFeedback) }
                    }
                    if !invitationsVM.invitations.isEmpty {
                        Section {
                            InvitationsSection(vm: invitationsVM) { await apiaryVM.load() }
                        }
                    }
                    HomeSummarySections(vm: homeVM)
                    ForEach(apiaryVM.apiaries) { apiary in
                        Group {
                            if let onSelect {
                                Button { onSelect(apiary) } label: { ApiaryRow(apiary: apiary) }
                                    .buttonStyle(.plain)
                                    .listRowBackground(apiary.id == selectedId ? Color.hpAmber.opacity(0.15) : nil)
                            } else {
                                NavigationLink(destination: ApiaryDetailView(apiary: apiary)) {
                                    ApiaryRow(apiary: apiary)
                                }
                            }
                        }
                        // Only the first row: pointing at all of them would say nothing.
                        // Only the first row, and bounds only: a gesture here would break the
                        // link (see `tourAnchor`).
                        .modifier(OptionalTourAnchor(
                            id: apiary.id == apiaryVM.apiaries.first?.id ? TourAnchors.apiaryOpen : nil,
                            observesTap: false))
                        // Only the owner deletes: the server would refuse anybody else.
                        .deleteDisabled(!apiary.isOwner)
                    }
                    .onDelete { indices in
                        Task {
                            for i in indices {
                                let apiary = apiaryVM.apiaries[i]
                                guard apiary.hiveCount == 0 else {
                                    apiaryVM.errorMessage = NSLocalizedString("error.apiaryHasHives", comment: "")
                                    return
                                }
                                do {
                                    try await apiaryVM.delete(apiary.id)
                                } catch {
                                    apiaryVM.errorMessage = error.localizedDescription
                                }
                            }
                        }
                    }
                }
            }
        }
        // Above the list and above the empty page alike.
        .safeAreaInset(edge: .top, spacing: 0) {
            if authVM.sessionHasExpired {
                SessionExpiredBanner { authVM.askSignIn() }
            }
        }
        .navigationTitle(NSLocalizedString("screen.apiaries", comment: ""))
        // Beside the open apiary the column is narrow and the icons fill its bar: the title gets a
        // line of its own, or it reads "Api…".
        .navigationBarTitleDisplayMode(onSelect != nil ? .large : .automatic)
        .hpScreenBackground()
        // A tour that lives inside an apiary opens the first one for the beekeeper (#449).
        .tourDepth(0, open: $tourOpensApiary, canOpen: !apiaryVM.apiaries.isEmpty,
                   busy: showCreate || showRedeem)
        .navigationDestination(isPresented: $tourOpensApiary) {
            if let first = apiaryVM.apiaries.first { ApiaryDetailView(apiary: first) }
        }
        .hpFloatingButton(NSLocalizedString("action.newApiary", comment: ""), identifier: "newApiaryButton",
                          tourAnchor: TourAnchors.newApiary) {
            showCreate = true
        }
        // The other way an apiary gets into this list, on the same line as the first one (#553).
        //
        // It was the last row of the list before: a beekeeper with twelve apiaries scrolled past
        // all twelve to reach a rare recovery action, and arrived between the floating button and
        // the tab bar. Here it is reachable without scrolling at all, and the two controls divide
        // the bottom line instead of stacking in it.
        .overlay(alignment: .bottomLeading) {
            redeemInvitationButton.padding(16)
        }
        .toolbar {
            // Same order as Android's top bar: statistics, QR batches, moves map, beekeeping year.
            // Creating an apiary is the amber button at the bottom right, as on Android. On an iPad
            // the first two sit on the leading side so that nothing is folded away (ToolbarSplit);
            // read left to right the order is the same one.
            ToolbarItemGroup(placement: .topBarLeading) {
                if splitsToolbar {
                    statsLink
                    qrBatchesLink
                }
            }
            ToolbarItemGroup(placement: .primaryAction) {
                if apiaryVM.isLoading { ProgressView() }
                if !splitsToolbar {
                    statsLink
                    qrBatchesLink
                }
                movesLink
                beekeepingYearLink
            }
        }
        .task {
            askForFeedback = onboarding.shouldAskForFeedback()
            await invitationsVM.load()
            await homeVM.load()
            await newsVM.load()
            await syncStatus.load()
        }
        .sheet(isPresented: $showNews) {
            NavigationStack { NewsView(onClose: { showNews = false }) }
        }
        .reloadOnSync {
            await apiaryVM.load()
            await homeVM.load()
        }
        .refreshable {
            await apiaryVM.load()
            await invitationsVM.load()
            await homeVM.load()
            await syncStatus.load(force: true)
        }
        .sheet(isPresented: $showCreate) {
            ApiaryFormView(mode: .create) { name, desc, lat, lon, addr, isPublic in
                try await apiaryVM.create(name: name, description: desc, latitude: lat, longitude: lon, address: addr, isPublic: isPublic)
                showCreate = false
            }
        }
        .alert(NSLocalizedString("invitation.redeemTitle", comment: ""), isPresented: $showRedeem) {
            TextField(NSLocalizedString("invitation.redeemField", comment: ""), text: $pastedLink)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
            Button(NSLocalizedString("invitation.redeemButton", comment: "")) {
                let pasted = pastedLink
                pastedLink = ""
                Task {
                    if await invitationsVM.redeem(pasted) {
                        await apiaryVM.load()
                        await invitationsVM.load()
                    }
                }
            }
            Button(NSLocalizedString("action.cancel", comment: ""), role: .cancel) { pastedLink = "" }
        } message: {
            Text(NSLocalizedString("invitation.redeemMessage", comment: ""))
        }
        .alert(NSLocalizedString("alert.error", comment: ""), isPresented: Binding(
            get: { invitationsVM.errorMessage != nil },
            set: { if !$0 { invitationsVM.errorMessage = nil } }
        )) {
            Button("OK", role: .cancel) { invitationsVM.errorMessage = nil }
        } message: {
            Text(invitationsVM.errorMessage ?? "")
        }
        .alert(NSLocalizedString("alert.error", comment: ""), isPresented: Binding(
            get: { apiaryVM.errorMessage != nil },
            set: { if !$0 { apiaryVM.errorMessage = nil } }
        )) {
            Button("OK", role: .cancel) { apiaryVM.errorMessage = nil }
        } message: {
            Text(apiaryVM.errorMessage ?? "")
        }
    }
}

private struct ApiaryRow: View {
    let apiary: ApiaryOut
    var body: some View {
        HStack(spacing: 14) {
            Image(systemName: "hexagon.fill")
                .font(.system(size: 22))
                .foregroundColor(.hpAmber)
                .frame(width: 44, height: 44)
                .background(Color.hpAmber.opacity(0.12))
                .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
                .accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 3) {
                Text(apiary.name)
                    .font(.dmSans(17, weight: .bold, relativeTo: .headline))
                    .foregroundColor(.hpStone900)
                HStack(spacing: 6) {
                    Text(hiveCountText(apiary.hiveCount))
                    if let addr = apiary.address {
                        Text("·")
                        Text(addr).lineLimit(1)
                    }
                }
                .font(.dmSans(14, relativeTo: .subheadline))
                .foregroundColor(.hpStone500)
                if !apiary.isOwner, let owner = apiary.ownerName {
                    Text(String(format: NSLocalizedString(apiary.access == "partial" ? "label.partialBy" : "label.sharedBy", comment: ""), owner))
                        .font(.dmSans(13, relativeTo: .caption))
                        .foregroundColor(.hpAmberDark)
                }
            }
        }
        .padding(.vertical, 6)
    }
}

/// "1 hive", "2 hives": the one case the plural word does not fit.
func hiveCountText(_ count: Int, bundle: Bundle = .main) -> String {
    let key = count == 1 ? "label.hive" : "label.hives"
    return "\(count) \(NSLocalizedString(key, bundle: bundle, comment: ""))"
}
