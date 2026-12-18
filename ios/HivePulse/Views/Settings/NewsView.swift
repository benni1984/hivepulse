import SwiftUI

/// Settings → News: what the website's news page shows, in the app's language (#736).
struct NewsView: View {
    @StateObject private var vm = NewsViewModel()
    /// Set when the list opens in a sheet from the banner, which has no back button of its own.
    var onClose: (() -> Void)? = nil

    private let language = AppLanguage.effective(profileLocale: nil)

    var body: some View {
        Group {
            if !vm.isLoaded {
                ProgressView().frame(maxWidth: .infinity, maxHeight: .infinity)
            } else if vm.failed {
                Text(NSLocalizedString("news.loadFailed", comment: ""))
                    .foregroundColor(.secondary).padding()
                    .accessibilityIdentifier("newsFailed")
            } else if vm.entries.isEmpty {
                Text(NSLocalizedString("news.empty", comment: ""))
                    .foregroundColor(.secondary).padding()
                    .accessibilityIdentifier("newsEmpty")
            } else {
                ScrollView {
                    LazyVStack(spacing: 10) {
                        ForEach(vm.entries) { entry in
                            card(entry, isNew: vm.freshIDs.contains(entry.id))
                        }
                    }
                    .padding()
                }
                .accessibilityIdentifier("newsList")
            }
        }
        .background(Color.hpStone50)
        .navigationTitle(NSLocalizedString("news.title", comment: ""))
        .toolbar {
            if let onClose {
                ToolbarItem(placement: .confirmationAction) {
                    Button(NSLocalizedString("news.dismiss", comment: ""), action: onClose)
                        .accessibilityIdentifier("newsClose")
                }
            }
        }
        .task { await vm.load(markSeen: true) }
    }

    private func card(_ entry: NewsEntryOut, isNew: Bool) -> some View {
        let text = NewsLogic.text(for: entry, language: language)
        return VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 8) {
                Text(Self.tagLabel(entry.tag)).foregroundColor(.hpAmberDark)
                Text(entry.date).foregroundColor(.secondary)
                if isNew {
                    Text(NSLocalizedString("news.new", comment: "")).foregroundColor(.hpAmberDark)
                }
            }
            .font(.caption.weight(.semibold))
            Text(text.title).font(.headline)
            // Blank lines separate paragraphs; plain text, as the contract says.
            Text(text.body).font(.subheadline)
        }
        .hpCard()
        .accessibilityIdentifier("newsCard")
    }

    static func tagLabel(_ tag: String) -> String {
        switch tag {
        case "feature", "fix", "design", "release", "privacy":
            return NSLocalizedString("news.tag.\(tag)", comment: "")
        default:
            return NSLocalizedString("news.title", comment: "")
        }
    }
}

/// An important entry, above the apiary list, until it is dismissed (#736). A tap on the card opens
/// the whole list; the button only hides this one.
struct NewsBannerCard: View {
    let entry: NewsEntryOut
    let onOpen: () -> Void
    let onDismiss: () -> Void

    var body: some View {
        let text = NewsLogic.text(for: entry, language: AppLanguage.effective(profileLocale: nil))
        HStack(alignment: .center, spacing: 8) {
            Button(action: onOpen) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(text.title).font(.subheadline.weight(.semibold)).foregroundColor(.primary)
                    Text(text.body).font(.caption).foregroundColor(.secondary).lineLimit(2)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("newsBannerOpen")

            Button(NSLocalizedString("news.dismiss", comment: ""), action: onDismiss)
                .buttonStyle(.borderless)
                .accessibilityIdentifier("newsBannerDismiss")
        }
        .padding(.vertical, 4)
        // No identifier on the stack itself: it would hide the two buttons (see FeedbackPromptCard).
    }
}
