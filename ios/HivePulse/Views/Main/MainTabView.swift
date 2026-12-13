import HornetKit
import SwiftUI

struct MainTabView: View {
    @EnvironmentObject var authVM: AuthViewModel
    @StateObject private var apiaryVM = ApiaryViewModel()
    /// Kept by the app root: choosing a language rebuilds this view, and the beekeeper stays on the tab they were on.
    @Binding var selection: Int
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass

    /// A wide iPad shows the apiary list and the open apiary side by side.
    private var twoColumns: Bool {
        ToolbarSplit.splits(idiom: UIDevice.current.userInterfaceIdiom,
                            horizontalSizeClass: horizontalSizeClass)
    }

    var body: some View {
        // Same order as Android's bottom bar: apiaries, scan, hornets, members, settings.
        TabView(selection: $selection) {
            Group {
                if twoColumns {
                    ApiarySplitView()
                        .environmentObject(apiaryVM)
                } else {
                    NavigationStack {
                        ApiaryListView()
                            .environmentObject(apiaryVM)
                    }
                }
            }
            // No .readableWidth() on this tab: a frame around a NavigationStack narrows its
            // navigation bar too, and the toolbar icons of the apiary list, apiary and hive then
            // fold into "More" (IPadLayoutUITests, run 49012795507). A wide iPad gets the split view.
            .tint(.hpAmberDark)
            .tabItem {
                Label(NSLocalizedString("tab.apiaries", comment: ""), systemImage: "hexagon")
            }
            .tag(0)

            NavigationStack {
                QRScanEntryView()
                    .environmentObject(apiaryVM)
            }
            .tint(.hpAmberDark)
            .tabItem {
                Label(NSLocalizedString("tab.scan", comment: ""), systemImage: "qrcode.viewfinder")
            }
            .tag(1)

            HornetView()
            .environment(\.hornetAnchorApplier, hornetTourAnchorApplier)
            .tabItem {
                Label {
                    Text(NSLocalizedString("tab.hornets", comment: ""))
                } icon: {
                    Image(uiImage: HornetIcon.tabImage)
                }
            }
            .tag(2)

            NavigationStack {
                MembersView()
                    .environmentObject(authVM)
            }
            .readableWidth()
            .tint(.hpAmberDark)
            .tabItem {
                Label(NSLocalizedString("tab.members", comment: ""), systemImage: "person.3")
            }
            .tag(3)

            NavigationStack {
                SettingsView()
                    .environmentObject(authVM)
            }
            .readableWidth()
            .tint(.hpAmberDark)
            .tabItem {
                Label(NSLocalizedString("tab.settings", comment: ""), systemImage: "gear")
            }
            .tag(4)
        }
        // Amber selection on the forest-green tab bar (see HivePulseAppearance); DM Sans for all content
        .tint(.hpAmber)
        .font(.dmSans(17))
        .task { await apiaryVM.load() }
        // The tab bar is the system's, so the tour cannot watch a tap on it. It is told which tab
        // was chosen instead (the anchors for the tabs themselves are worked out in `TabBarLocator`).
        .onChange(of: selection) { _, new in
            if let tab = RootTab(rawValue: new) { TourController.shared.tabSelected(tab) }
        }
    }
}
