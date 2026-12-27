import Foundation

/// The news in the app (#736): the dot on Settings, the list, and the banner on the apiary list.
/// What was read and what was dismissed lives on this device only; the server keeps nothing per user.
@MainActor
final class NewsViewModel: ObservableObject {
    @Published private(set) var entries: [NewsEntryOut] = []
    @Published private(set) var isLoaded = false
    @Published private(set) var failed = false
    @Published private(set) var seen: Set<String> = []
    @Published private(set) var dismissed: Set<String> = []
    /// What was new when the list was opened, kept so the "new" marks survive marking it read.
    @Published private(set) var freshIDs: Set<String> = []

    private let service: any NewsServiceProtocol
    private let store: OnboardingStore

    init(service: any NewsServiceProtocol = NewsService(), store: OnboardingStore = OnboardingStore()) {
        self.service = service
        self.store = store
    }

    var unseenCount: Int { NewsLogic.unseen(entries, seen: seen).count }
    var banner: NewsEntryOut? { NewsLogic.banner(entries, dismissed: dismissed) }

    /// A failure is silent for the dot and the banner and only shown on the list.
    func load(markSeen: Bool = false) async {
        do {
            let fetched = try await service.news()
            let ids = Set(fetched.map(\.id))
            // First fetch ever: what exists is history, not news.
            if store.newsSeenIDs == nil {
                store.newsSeenIDs = ids
                store.newsDismissedIDs.formUnion(ids)
            }
            let seenNow = store.newsSeenIDs ?? []
            entries = fetched
            seen = seenNow
            dismissed = store.newsDismissedIDs
            freshIDs = Set(NewsLogic.unseen(fetched, seen: seenNow).map(\.id))
            failed = false
            isLoaded = true
            if markSeen { markAllSeen() }
        } catch {
            failed = true
            isLoaded = true
        }
    }

    func markAllSeen() {
        let all = (store.newsSeenIDs ?? []).union(entries.map(\.id))
        store.newsSeenIDs = all
        seen = all
    }

    func dismissBanner(_ id: String) {
        store.newsDismissedIDs.insert(id)
        dismissed = store.newsDismissedIDs
    }
}
