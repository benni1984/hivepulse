import XCTest
@testable import HivePulse

/// What the apps do with the news (#736). Android's `NewsLogicTest` holds the same cases.
final class NewsTests: XCTestCase {

    private func entry(_ id: String, important: Bool = false, de: String? = nil) -> NewsEntryOut {
        NewsEntryOut(id: id, date: "2026-12-10", tag: "fix", important: important, text: [
            "en": NewsTextOut(title: "Title \(id)", body: "Body"),
            "de": NewsTextOut(title: de ?? "Titel \(id)", body: "Text"),
        ])
    }

    func test_theTextComesInTheAppsLanguage() {
        XCTAssertEqual(NewsLogic.text(for: entry("a"), language: "de").title, "Titel a")
    }

    func test_aLanguageWithoutTextFallsBackToEnglish() {
        XCTAssertEqual(NewsLogic.text(for: entry("a"), language: "pl").title, "Title a")
        XCTAssertEqual(NewsLogic.text(for: entry("a", de: ""), language: "de").title, "Title a")
    }

    func test_onlyEntriesNotSeenAreUnseen() {
        let entries = [entry("a"), entry("b"), entry("c")]
        XCTAssertEqual(NewsLogic.unseen(entries, seen: ["b"]).map(\.id), ["a", "c"])
    }

    func test_theBannerIsTheNewestImportantEntryNotDismissed() {
        let entries = [entry("new", important: true), entry("mid"), entry("old", important: true)]
        XCTAssertEqual(NewsLogic.banner(entries, dismissed: [])?.id, "new")
        XCTAssertEqual(NewsLogic.banner(entries, dismissed: ["new"])?.id, "old")
    }

    func test_anOrdinaryEntryNeverBecomesABanner() {
        XCTAssertNil(NewsLogic.banner([entry("a"), entry("b")], dismissed: []))
        XCTAssertNil(NewsLogic.banner([entry("a", important: true)], dismissed: ["a"]))
    }

    func test_anEntryWithoutTheImportantFieldIsOrdinary() throws {
        let json = #"{"id":"x","date":"2026-12-10","tag":"fix","text":{"en":{"title":"T","body":"B"}}}"#
        let decoded = try JSONDecoder().decode(NewsEntryOut.self, from: Data(json.utf8))
        XCTAssertFalse(decoded.important)
    }

    // The first fetch on a device records what exists as read: no dot and no banner for history.
    @MainActor
    func test_theFirstFetchMarksTheExistingEntriesAsRead() async {
        struct Fixed: NewsServiceProtocol {
            let items: [NewsEntryOut]
            func news() async throws -> [NewsEntryOut] { items }
        }
        let name = "news-\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: name)!
        defaults.removePersistentDomain(forName: name)
        let store = OnboardingStore(defaults: defaults)
        let vm = NewsViewModel(service: Fixed(items: [entry("a", important: true)]), store: store)

        await vm.load()
        XCTAssertEqual(vm.unseenCount, 0)
        XCTAssertNil(vm.banner)

        // A later entry is news.
        let later = NewsViewModel(service: Fixed(items: [entry("b", important: true), entry("a", important: true)]), store: store)
        await later.load()
        XCTAssertEqual(later.unseenCount, 1)
        XCTAssertEqual(later.banner?.id, "b")
        later.dismissBanner("b")
        XCTAssertNil(later.banner)
    }
}
