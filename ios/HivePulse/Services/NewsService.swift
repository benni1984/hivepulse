import Foundation

protocol NewsServiceProtocol {
    func news() async throws -> [NewsEntryOut]
}

/// The news written in the admin editor, as the website shows them (#736).
struct NewsService: NewsServiceProtocol {
    private let client = APIClient.shared

    func news() async throws -> [NewsEntryOut] {
        try await client.get("public/news")
    }
}

/// What the app decides about news, apart from drawing it. Pure, so the rules are tested without
/// a server or a screen. Android's `NewsLogic` holds the same three functions.
enum NewsLogic {
    /// The text in the app's language; English when that one is empty, which a published entry never is.
    static func text(for entry: NewsEntryOut, language: String) -> NewsTextOut {
        if let own = entry.text[language], !own.title.trimmingCharacters(in: .whitespaces).isEmpty {
            return own
        }
        return entry.text["en"] ?? NewsTextOut()
    }

    /// Entries this device has not opened the news list since.
    static func unseen(_ entries: [NewsEntryOut], seen: Set<String>) -> [NewsEntryOut] {
        entries.filter { !seen.contains($0.id) }
    }

    /// The one entry to show as a banner: the newest important one that was not dismissed.
    /// `entries` arrive newest first, so the first match is the newest.
    static func banner(_ entries: [NewsEntryOut], dismissed: Set<String>) -> NewsEntryOut? {
        entries.first { $0.important && !dismissed.contains($0.id) }
    }
}
