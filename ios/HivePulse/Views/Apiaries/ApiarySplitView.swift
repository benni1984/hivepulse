import SwiftUI

/// The apiary list with the open apiary beside it, for an iPad with room for both.
///
/// Only the layout is new: the left column is the phone's list and the right one the phone's apiary
/// page, which keeps its own `NavigationStack` so a hive, a visit or the sharing page opens inside
/// the column as it opens on a phone. Used only where `ToolbarSplit.splits` says so (a wide iPad);
/// an iPhone and a narrow iPad window keep the single column.
/// True when the apiary open in the detail column has left the list: it was listed and is not any
/// more (deleted from the list beside it). One that was never listed — the list still loading, or
/// failed — does not count, so the column is not emptied by a list that has not arrived yet.
func paneSelectionGone(selectedId: String?, wasListed: Bool, listedIds: [String]) -> Bool {
    guard let selectedId else { return false }
    return wasListed && !listedIds.contains(selectedId)
}

struct ApiarySplitView: View {
    @EnvironmentObject var apiaryVM: ApiaryViewModel
    @State private var selected: ApiaryOut?
    /// A page opened from the list's toolbar takes the detail column. It has no back button, so
    /// picking an apiary is the way out, and that clears it.
    @State private var page: ApiaryListPage?
    @State private var wasListed = false

    var body: some View {
        NavigationSplitView(columnVisibility: .constant(.all)) {
            ApiaryListView(onSelect: { wasListed = false; page = nil; selected = $0 },
                           selectedId: page == nil ? selected?.id : nil,
                           onOpenPage: { page = $0 })
                .environmentObject(apiaryVM)
                .navigationSplitViewColumnWidth(min: 320, ideal: 360, max: 420)
                // The columns are fixed, so the button did nothing but take room from the title.
                .toolbar(removing: .sidebarToggle)
        } detail: {
            NavigationStack {
                if let page {
                    ApiaryListPageView(page: page)
                        .environmentObject(apiaryVM)
                } else if let selected {
                    ApiaryDetailView(apiary: selected)
                        .id(selected.id)
                } else {
                    Text(NSLocalizedString("pane.pickApiary", comment: ""))
                        .font(.dmSans(17, weight: .medium))
                        .foregroundColor(.hpStone500)
                        .accessibilityIdentifier("paneNothingChosen")
                }
            }
        }
        .tint(.hpAmberDark)
        .onChange(of: apiaryVM.apiaries.map(\.id)) { _, ids in
            guard let id = selected?.id else { return }
            if ids.contains(id) { wasListed = true }
            else if paneSelectionGone(selectedId: id, wasListed: wasListed, listedIds: ids) {
                selected = nil
                wasListed = false
            }
        }
    }
}
