import SwiftUI

/// The apiary list with the open apiary beside it, for an iPad with room for both.
///
/// Only the layout is new: the left column is the phone's list and the right one the phone's apiary
/// page, which keeps its own `NavigationStack` so a hive, a visit or the sharing page opens inside
/// the column as it opens on a phone. Used only where `ToolbarSplit.splits` says so (a wide iPad);
/// an iPhone and a narrow iPad window keep the single column.
struct ApiarySplitView: View {
    @EnvironmentObject var apiaryVM: ApiaryViewModel
    @State private var selected: ApiaryOut?

    var body: some View {
        NavigationSplitView(columnVisibility: .constant(.all)) {
            ApiaryListView(onSelect: { selected = $0 }, selectedId: selected?.id)
                .environmentObject(apiaryVM)
                .navigationSplitViewColumnWidth(min: 320, ideal: 360, max: 420)
        } detail: {
            NavigationStack {
                if let selected {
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
    }
}
