import SwiftUI

/// The entries the server does not accept as they are (#898). They exist only on this phone, so
/// nothing happens to one unless the person says so.
struct NotUploadedView: View {
    @State private var entries: [RefusedInspection]?
    @State private var busy = false
    @State private var stillRefused = false
    @State private var discarding: RefusedInspection?

    private let queue: OfflineInspectionQueue = .shared
    private let store: OfflineStore = .shared

    var body: some View {
        List {
            if let entries {
                Text(NSLocalizedString(entries.isEmpty ? "notUploaded.empty" : "notUploaded.intro", comment: ""))
                    .font(.dmSans(14))
                if stillRefused {
                    Text(NSLocalizedString("notUploaded.failed", comment: ""))
                        .foregroundColor(.red)
                }
                ForEach(entries) { row($0) }
            }
        }
        .navigationTitle(NSLocalizedString("notUploaded.title", comment: ""))
        .task { await load() }
        .alert(
            NSLocalizedString("notUploaded.discardConfirm", comment: ""),
            isPresented: Binding(get: { discarding != nil }, set: { if !$0 { discarding = nil } }),
            presenting: discarding
        ) { entry in
            Button(NSLocalizedString("notUploaded.discard", comment: ""), role: .destructive) {
                Task {
                    await queue.discard(clientId: entry.clientId)
                    await load()
                }
            }
            Button(NSLocalizedString("action.cancel", comment: ""), role: .cancel) {}
        }
    }

    private func row(_ entry: RefusedInspection) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(store.hive(id: entry.hiveId)?.name ?? NSLocalizedString("notUploaded.unknownHive", comment: ""))
                .font(.dmSans(16, weight: .medium))
            Text(DayFormat.string(from: entry.inspection.date))
                .font(.dmSans(13))
                .foregroundColor(.secondary)
            if let notes = entry.inspection.notes, !notes.isEmpty {
                Text(notes)
            }
            if entry.kind == .delete {
                Text(NSLocalizedString("notUploaded.deletion", comment: ""))
            }
            Text(NSLocalizedString(Self.reason(entry.status, kind: entry.kind), comment: ""))
                .font(.dmSans(13))
                .foregroundColor(.red)
            HStack(spacing: 20) {
                Button(NSLocalizedString("notUploaded.send", comment: "")) {
                    Task { await send(entry) }
                }
                Button(NSLocalizedString("notUploaded.discard", comment: ""), role: .destructive) {
                    discarding = entry
                }
                .accessibilityIdentifier("discardRefused")
            }
            // Without a style of their own, two buttons in one row are one tap target.
            .buttonStyle(.borderless)
            .disabled(busy)
        }
    }

    static func reason(_ status: Int, kind: ChangeKind = .new) -> String {
        switch status {
        case 403: return "notUploaded.forbidden"
        case 404: return kind == .edit ? "notUploaded.deleted" : "notUploaded.gone"
        case 409: return "notUploaded.conflict"
        default: return "notUploaded.invalid"
        }
    }

    private func send(_ entry: RefusedInspection) async {
        busy = true
        stillRefused = false
        let sent = await queue.retry(clientId: entry.clientId)
        await load()
        stillRefused = !sent
        busy = false
    }

    private func load() async {
        entries = await queue.refused()
    }
}
