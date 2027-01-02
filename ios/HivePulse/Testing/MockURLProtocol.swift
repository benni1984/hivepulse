#if DEBUG
import Foundation

final class MockURLProtocol: URLProtocol {
    private static let lock = NSLock()
    private static var handlers: [(pattern: String, status: Int, body: Data)] = []

    /// Simulates "no connection" for writes while reads keep working — what a beekeeper has
    /// at the apiary after the lists were loaded at home.
    static var failWritesAsOffline = false

    static func configure(_ entries: [(String, Int, String)]) {
        lock.lock()
        defer { lock.unlock() }
        handlers = entries.map { ($0.0, $0.1, Data($0.2.utf8)) }
    }

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }

    override func startLoading() {
        let url = request.url?.absoluteString ?? ""
        // A percent-encoded "?" or "&" means the client pushed a query string into the path. The real
        // backend answers 404 for that, so mirror it instead of matching a handler by substring — that
        // mismatch hid the broken list URLs from every UI test.
        if url.contains("%3F") || url.contains("%26") {
            let response = HTTPURLResponse(url: request.url!, statusCode: 404, httpVersion: "HTTP/1.1",
                                           headerFields: ["Content-Type": "application/json"])!
            client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
            client?.urlProtocol(self, didLoad: Data(#"{"detail":"Not Found"}"#.utf8))
            client?.urlProtocolDidFinishLoading(self)
            return
        }
        if Self.failWritesAsOffline, request.httpMethod != "GET" {
            client?.urlProtocol(self, didFailWithError: URLError(.notConnectedToInternet))
            return
        }
        Self.lock.lock()
        let match = Self.handlers.first { url.contains($0.pattern) }
        Self.lock.unlock()
        let (_, status, body) = match ?? ("", 200, Data("{}".utf8))
        let response = HTTPURLResponse(
            url: request.url!, statusCode: status,
            httpVersion: "HTTP/1.1",
            headerFields: ["Content-Type": "application/json"]
        )!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: body)
        client?.urlProtocolDidFinishLoading(self)
    }

    override func stopLoading() {}
}

// MARK: - Canned handler sets

extension MockURLProtocol {

    // Authenticated screens, all lists empty.
    /// Nothing bought, and this deployment may sell. Both halves matter: without the flag the
    /// paywall shows no prices, which is the default and correct everywhere else (#17).
    static let sellingSubscriptionJSON = """
    {"status":"none","store_managed":false,"store_checkout_enabled":true,"hives_used":0,"hive_limit":10}
    """

    static let authenticatedHandlers: [(String, Int, String)] = [
        ("subscriptions/me",  200, sellingSubscriptionJSON),
        // The hornet tracker asks as soon as it opens; "{}" is a decode error on the screen (#839).
        ("hornets/stats",     200, hornetStatsJSON),
        ("hives/by-qr/tok-free", 200, qrUnlinkedJSON),   // before "hives"
        ("hives/by-qr/tok-h1",   200, qrLinkedHiveJSON),
        ("stats/overview",   200, overviewJSON),
        ("inspections",      200, emptyList),
        ("hives",            200, emptyList),
        ("field-definitions",200, "[]"),
        ("users/me/region",200, regionJSON),
        ("users/me/reminder",200, reminderJSON),   // must come before "users/me"
        ("users/me",         200, userJSON),
        ("qr-batches",       200, emptyList),
        ("apiaries",         200, emptyList),
        ("auth/refresh",     200, accessTokenJSON),
    ]

    // Authenticated screens, one apiary containing one hive (for deep-navigation tests).
    static let apiaryWithHiveHandlers: [(String, Int, String)] = [
        ("hives/by-qr/tok-gone", 404, "{}"),              // a code nobody knows (#894)
        ("hives/by-qr/tok-free", 200, qrUnlinkedJSON),   // before "hives"
        ("hives/by-qr/tok-h1",   200, qrLinkedHiveJSON),
        ("stats/overview",                 200, overviewJSON),
        ("hives/h-1/inspections",          200, emptyList),
        ("apiaries/a-1/hives",             200, hiveListJSON),
        ("apiaries/a-1/field-definitions", 200, "[]"),
        ("hives/h-1",                      200, hiveJSON),
        ("apiaries/a-1",                   200, apiaryJSON),
        ("field-definitions",              200, "[]"),
        ("users/me/region",              200, regionJSON),
        ("users/me/reminder",              200, reminderJSON),  // before "users/me"
        ("users/me",                       200, userJSON),
        ("qr-batches",                     200, emptyList),
        ("apiaries",                       200, apiaryListJSON),
        ("auth/refresh",                   200, accessTokenJSON),
    ]

    // Authenticated supporter — same as authenticatedHandlers but user has is_supporter: true.
    /// What `GET /subscriptions/me` answers for an account that pays. `store_managed` is true
    /// because Apple sold it, which is also what tells the app it cannot cancel it itself.
    static let activeSubscriptionJSON = """
    {"status":"active","source":"apple","store_managed":true}
    """

    static let authenticatedSupporterHandlers: [(String, Int, String)] = [
        ("stats/community-heatmap", 200, communityHeatmapJSON),
        // The four community figures above the map; without an answer they are dashes.
        ("public/stats",     200, publicStatsJSON),
        // A supporter account has a subscription. Without this the paywall asked, got
        // nothing, and offered to sell a second one to somebody who already pays (#17).
        ("subscriptions/me",  200, activeSubscriptionJSON),
        ("inspections",      200, emptyList),
        ("hives",            200, emptyList),
        ("field-definitions",200, "[]"),
        ("users/me/region",200, regionJSON),
        ("users/me/reminder",200, reminderJSON),   // must come before "users/me"
        ("users/me",         200, supporterUserJSON),
        ("qr-batches",       200, emptyList),
        ("apiaries",         200, emptyList),
        ("auth/refresh",     200, accessTokenJSON),
    ]

    // Unauthenticated tests that need a working mock server (Register / Login success paths).
    /// A session the server no longer accepts: every call answers 401, and so does the refresh
    /// the client tries in response. That is what a refresh token looks like once it is past its
    /// thirty days.
    ///
    /// Before #467 this left the app sitting on an empty apiary list with the server's sentence
    /// about credentials in an alert, still apparently signed in. It must return to sign-in.
    static let expiredSessionHandlers: [(String, Int, String)] = [
        ("auth/refresh", 401, tokenInvalidJSON),
        ("users/me",     401, tokenInvalidJSON),
        ("apiaries",     401, tokenInvalidJSON),
        // Answered so the sign-in form appears at once instead of after its own timeout: the
        // test is about arriving there, not about how long the providers call waits.
        ("auth/providers", 200, #"{"apple": false, "google": false}"#),
    ]

    static let tokenInvalidJSON = """
    {"detail":{"code":"TOKEN_INVALID","message":"Could not validate credentials."}}
    """

    static let unauthenticatedHandlers: [(String, Int, String)] = [
        ("auth/register", 200, tokenResponseJSON),
        ("auth/login",    200, tokenResponseJSON),
        ("users/me",      200, userJSON),
        ("apiaries",      200, emptyList),
    ]

    // The day at a glance, for the apiary list (-mockHomeSummary). Not part of the default set: the summary
    // repeats the apiary and hive names, which would make "Meadow" ambiguous in every other UI test.
    static let homeSummaryHandlers: [(String, Int, String)] = [
        ("home", 200, homeJSON),
    ]

    // The pages behind the newer tools (-mockNewTools): where a hive has stood, treatments, working together.
    static let newToolsHandlers: [(String, Int, String)] = [
        ("calendar",             200, calendarJSON),
        ("hives/moves/overview", 200, "[]"),
        ("hives/h-1/moves",      200, "[]"),   // before "hives/h-1"
        ("treatments",           200, "[]"),
        ("shares/incoming",      200, "[]"),
        ("shares",               200, "[]"),
    ]

    // Filled pages for the store listing (-mockStoreData, on top of -mockNewTools): three journeys on the
    // map of moves and three planned treatments, two to do and one done. Dates sit around the calendar's "today".
    static let storeDataHandlers: [(String, Int, String)] = [
        ("hives/moves/overview", 200, storeMovesJSON),
        ("treatments",           200, storeTreatmentsJSON),
        // The "Last visit" card on the hive page (#656) shows the newest of these.
        ("hives/h-1/inspections", 200, storeInspectionsJSON),
    ]

    private static let storeInspectionsJSON = """
    {"items":[
      {"id":"i-2","hive_id":"h-1","date":"2026-09-17","queen_seen":true,"queen_color":"blue","brood_frames":8,
       "honey_frames":5,"mood":"calm","population_strength":3,"varroa_level":0,"varroa_count":1,
       "swarm_cells_seen":false,"treatment_applied":null,"feeding_done":false,"feeding_type":null,"weight_kg":null,
       "notes":"Queen seen, solid brood pattern. Honey supers filling well.","custom_fields":{},"client_id":null,
       "created_at":"2026-09-17T08:00:00.123456","created_by_name":"Tester"},
      {"id":"i-1","hive_id":"h-1","date":"2026-09-03","queen_seen":true,"queen_color":"blue","brood_frames":7,
       "honey_frames":4,"mood":"calm","population_strength":3,"varroa_level":0,"varroa_count":2,
       "swarm_cells_seen":false,"treatment_applied":null,"feeding_done":false,"feeding_type":null,"weight_kg":null,
       "notes":"Colony in good shape.","custom_fields":{},"client_id":null,
       "created_at":"2026-09-03T08:00:00.123456","created_by_name":"Tester"}],
     "total":2,"page":1,"per_page":50,"pages":1}
    """

    private static let storeMovesJSON = """
    [{"id":"m-1","hive_id":"h-1","hive_name":"Hive Alpha","moved_on":"2026-09-14","forage":"rapeseed","note":null,
      "from":{"apiary_id":"a-2","name":"Orchard","latitude":47.3769,"longitude":8.5417},
      "to":{"apiary_id":"a-1","name":"Meadow","latitude":48.1351,"longitude":11.5820},
      "created_by_name":"Tester","created_at":"2026-09-14T08:00:00.123456"},
     {"id":"m-2","hive_id":"h-2","hive_name":"Hive Beta","moved_on":"2026-08-20","forage":"acacia","note":null,
      "from":{"apiary_id":"a-1","name":"Meadow","latitude":48.1351,"longitude":11.5820},
      "to":{"apiary_id":"a-3","name":"Forest edge","latitude":47.8095,"longitude":13.0550},
      "created_by_name":"Tester","created_at":"2026-08-20T08:00:00.123456"},
     {"id":"m-3","hive_id":"h-3","hive_name":"Hive Gamma","moved_on":"2026-09-28","forage":"rapeseed","note":null,
      "from":{"apiary_id":"a-4","name":"Heath","latitude":50.9333,"longitude":6.95},
      "to":{"apiary_id":"a-1","name":"Meadow","latitude":48.1351,"longitude":11.5820},
      "created_by_name":"Tester","created_at":"2026-09-28T08:00:00.123456"}]
    """

    private static let storeTreatmentsJSON = """
    [{"id":"t-1","target":{"type":"apiary","id":"a-1","name":"Meadow"},"apiary_name":"Meadow","product":"Oxalic acid trickling",
      "due_on":"2026-10-13","note":null,"done_on":null,"overdue":false,"created_by_name":"Tester","created_at":"2026-10-01T08:00:00.123456"},
     {"id":"t-2","target":{"type":"hive","id":"h-1","name":"Hive Alpha"},"apiary_name":"Meadow","product":"Formic acid",
      "due_on":"2026-10-25","note":null,"done_on":null,"overdue":false,"created_by_name":"Tester","created_at":"2026-10-01T08:00:00.123456"},
     {"id":"t-3","target":{"type":"apiary","id":"a-2","name":"Orchard"},"apiary_name":"Orchard","product":"Oxalic acid trickling",
      "due_on":"2026-08-30","note":null,"done_on":"2026-09-01","overdue":false,"created_by_name":"Tester","created_at":"2026-08-20T08:00:00.123456"}]
    """

    private static let regionJSON = """
    {"country":null,"postal_code":null,"latitude":null,"longitude":null,"adjust_days":0,"shift_days":0,
     "source":"default","located":true}
    """

    // The beekeeper's year around "today" (2026-10-07), with something running now, a repeated task and a honey.
    private static let calendarJSON = """
    {"region":{"country":"DE","postal_code":"69123","latitude":49.4,"longitude":8.7,"adjust_days":0,"shift_days":2,
               "source":"postal_code","located":true},
     "today":"2026-10-07","start":"2026-09-01","end":"2027-01-29",
     "entries":[
      {"key":"winter-feeding","category":"feeding","title":"Feed for the winter","body":"Feed sugar syrup in a few large rations while it is still warm.",
       "start":"2026-08-01","end":"2026-09-25","interval_days":null,"honey":null,"active":false},
      {"key":"winter-prep","category":"winter","title":"Make the hives winter-proof","body":"Fit the mouse guard and a reduced entrance, and leave the colonies in peace.",
       "start":"2026-10-01","end":"2026-11-20","interval_days":null,"honey":null,"active":true},
      {"key":"oxalic-acid","category":"varroa","title":"Winter treatment in the brood-free time","body":"After some days of hard frost, once, as approved.",
       "start":"2026-11-25","end":"2026-12-31","interval_days":null,"honey":null,"active":false},
      {"key":"candy-feeding","category":"feeding","title":"Feed candy if the stores run low","body":"Lift the hive at the back: a light colony needs help now.",
       "start":"2027-02-01","end":"2027-03-10","interval_days":null,"honey":null,"active":false},
      {"key":"swarm-control","category":"swarm","title":"Swarm control: look for queen cells","body":"Check every colony weekly, at the latest every 9 days.",
       "start":"2027-04-22","end":"2027-07-02","interval_days":9,"honey":null,"active":false},
      {"key":"harvest-rapeseed","category":"harvest","title":"Rapeseed honey: extract at once","body":"Rapeseed honey sets hard within days.",
       "start":"2027-05-17","end":"2027-06-07","interval_days":null,"honey":"rapeseed","active":false}]}
    """

    private static let homeJSON = """
    {"today":"2026-10-07","in_season":true,"apiary_count":1,"hive_count":1,
     "inspections":{"interval_days":14,"overdue_count":0,"due_soon_count":1,"next":[
       {"hive_id":"h-1","hive_name":"Hive Alpha","apiary_name":"Meadow","last_inspection_on":null,"due_on":"2026-10-09","overdue_days":0}]},
     "health":{"ok":0,"watch":0,"alert":0,"unknown":1,"attention":[]},
     "treatments":{"open_count":1,"overdue_count":0,"upcoming":[
       {"id":"t-1","target":{"type":"hive","id":"h-1","name":"Hive Alpha"},"apiary_name":"Meadow","product":"Oxalic acid",
        "due_on":"2026-10-20","note":null,"done_on":null,"overdue":false,"created_by_name":"Tester","created_at":"2026-10-01T08:00:00.000000"}]},
     "ad":null}
    """

    // Authenticated with one QR batch ("b-1") whose PDF can be downloaded.
    static let qrBatchHandlers: [(String, Int, String)] = [
        ("hives/by-qr/tok-free", 200, qrUnlinkedJSON),   // before "hives"
        ("hives/by-qr/tok-h1",   200, qrLinkedHiveJSON),
        ("qr-batches/b-1/pdf", 200, minimalPDF),        // before "qr-batches/b-1"
        ("qr-batches/b-1",     200, qrBatchJSON),       // before "qr-batches"
        ("qr-batches",         200, qrBatchListJSON),
        ("field-definitions",  200, "[]"),
        ("users/me/region",  200, regionJSON),
        ("users/me/reminder",  200, reminderJSON),      // before "users/me"
        ("users/me",           200, userJSON),
        ("apiaries",           200, emptyList),
        ("auth/refresh",       200, accessTokenJSON),
    ]

    // MARK: - Canned JSON

    // QR scan: an unlinked token, and a token already linked to a hive
    static let qrUnlinkedJSON = """
    {"status":"unlinked","token":"tok-free"}
    """

    static let qrLinkedHiveJSON = hiveJSON

    static let qrBatchJSON = """
    {"id":"b-1","count":2,"created_at":"2026-09-01T10:00:00.123456","tokens":[{"token":"tok-aaaa","linked_hive_id":null},{"token":"tok-bbbb","linked_hive_id":"h-1"}]}
    """

    static let qrBatchListJSON = """
    {"items":[{"id":"b-1","count":2,"created_at":"2026-09-01T10:00:00.123456","linked_count":1}],"total":1,"page":1,"per_page":20,"pages":1}
    """

    static let minimalPDF = """
    %PDF-1.4
    1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
    2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
    3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]>>endobj
    trailer<</Root 1 0 R>>
    %%EOF
    """

    static let userJSON = """
    {"id":"u-1","email":"tester@example.com","name":"Test User","locale":"en","created_at":"2024-01-01T00:00:00.123456","is_admin":false,"is_supporter":false}
    """

    // Two neighbouring 0.5° cells in central Germany: a healthy one (west) and a struggling one (east).
    static let communityHeatmapJSON = """
    {"type":"FeatureCollection","features":[{"type":"Feature","geometry":{"type":"Polygon","coordinates":[[[9.5,51.0],[10.0,51.0],[10.0,51.5],[9.5,51.5],[9.5,51.0]]]},"properties":{"avg_varroa":1.2,"mood_score":82,"avg_brood":6.1,"swarm_pct":5,"apiary_count":4,"inspection_count":21}},{"type":"Feature","geometry":{"type":"Polygon","coordinates":[[[10.0,51.0],[10.5,51.0],[10.5,51.5],[10.0,51.5],[10.0,51.0]]]},"properties":{"avg_varroa":5.8,"mood_score":35,"avg_brood":null,"swarm_pct":40,"apiary_count":2,"inspection_count":9}}]}
    """

    static let hornetStatsJSON = """
    {"total_caught":128,"total_nests":14,"destroyed_nests":9,"pending_sightings":3,"confirmed_sightings":22,"total_traps":17}
    """

    static let publicStatsJSON = """
    {"avg_varroa_count":2.1,"mood_distribution":{"calm":34,"nervous":48,"aggressive":18},"avg_brood_frames":5.0,
     "avg_inspection_interval_days":17.0,"apiary_count":42,"hive_count":180,"inspection_count":960}
    """

    static let supporterUserJSON = """
    {"id":"u-1","email":"tester@example.com","name":"Test Supporter","locale":"en","created_at":"2024-01-01T00:00:00.123456","is_admin":false,"is_supporter":true}
    """

    static let reminderJSON = """
    {"reminder_enabled":true,"reminder_interval_days":7,"reminder_season_start":4,"reminder_season_end":8,"push_token_apns":null,"push_token_fcm":null,"reminder_email_enabled":false}
    """

    private static let accessTokenJSON = """
    {"access_token":"ui-test-token"}
    """

    private static let tokenResponseJSON = """
    {"access_token":"ui-test-token","refresh_token":"ui-test-refresh","user":{"id":"u-1","email":"tester@example.com","name":"Test User","locale":"en","created_at":"2024-01-01T00:00:00.123456","is_admin":false,"is_supporter":false}}
    """

    private static let emptyList = """
    {"items":[],"total":0,"page":1,"per_page":50,"pages":1}
    """

    static let overviewJSON = """
    {"period":{"from":"2025-09-15","to":"2026-09-15","preset":"365d"},"apiary_count":1,"hive_count":1,"inspections_total":12,"per_apiary":[{"apiary_id":"a-1","apiary_name":"Meadow","hive_count":1,"inspections_total":12}]}
    """

    private static let apiaryJSON = """
    {"id":"a-1","name":"Meadow","description":null,"latitude":null,"longitude":null,"address":null,"hive_count":1,"created_at":"2024-01-01T00:00:00.123456"}
    """

    private static let apiaryListJSON = """
    {"items":[{"id":"a-1","name":"Meadow","description":null,"latitude":null,"longitude":null,"address":null,"hive_count":1,"created_at":"2024-01-01T00:00:00.123456"}],"total":1,"page":1,"per_page":50,"pages":1}
    """

    private static let hiveJSON = """
    {"id":"h-1","qr_token":"tok-h1","apiary_id":"a-1","name":"Hive Alpha","hive_type":"langstroth","latitude":null,"longitude":null,"acquisition_date":null,"notes":null,"custom_fields":{},"initialized_at":"2024-01-01T00:00:00.123456","last_inspection_at":null,"created_at":"2024-01-01T00:00:00.123456"}
    """

    private static let hiveListJSON = """
    {"items":[{"id":"h-1","qr_token":"tok-h1","apiary_id":"a-1","name":"Hive Alpha","hive_type":"langstroth","latitude":null,"longitude":null,"acquisition_date":null,"notes":null,"custom_fields":{},"initialized_at":"2024-01-01T00:00:00.123456","last_inspection_at":null,"created_at":"2024-01-01T00:00:00.123456"}],"total":1,"page":1,"per_page":50,"pages":1}
    """
}
#endif
