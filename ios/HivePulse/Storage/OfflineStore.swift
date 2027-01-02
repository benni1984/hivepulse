import Foundation
import GRDB

/// Local copies of what a beekeeper needs at the apiary, where there is often no signal: the
/// apiaries, their hives, the inspections already recorded, the custom field definitions and the
/// inspections still waiting to be uploaded.
///
/// One SQLite database per account (#882), so that nothing one beekeeper stored or queued can ever
/// be read or uploaded by the next one. The schema is the one the Android app has. The server stays
/// the source of truth for everything but the queue.
final class OfflineStore {

    static let shared = OfflineStore()

    private let directory: URL
    private let lock = NSRecursiveLock()
    private var open: (name: String, queue: DatabaseQueue)?
    private var changesOfData = 0
    private let encoder = JSONEncoder()
    private let decoder = JSONDecoder()

    init(directory: URL? = nil) {
        if let directory {
            self.directory = directory
        } else {
            let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            self.directory = base.appendingPathComponent("HivePulseOffline", isDirectory: true)
        }
        // Inspections carry dates the API encodes as the backend does; keep both ends in step.
        encoder.dateEncodingStrategy = .iso8601
        decoder.dateDecodingStrategy = .hivePulseBackend  // also parses what we encode (.iso8601)
        // Readable once the device was unlocked after a start, so that a sync in the background
        // works with a locked phone. Files created inside inherit this.
        let protection: [FileAttributeKey: Any] = [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication]
        try? FileManager.default.createDirectory(at: self.directory, withIntermediateDirectories: true,
                                                 attributes: protection)
        try? FileManager.default.setAttributes(protection, ofItemAtPath: self.directory.path)
        // Hive data must not end up in iCloud backups.
        var resourceValues = URLResourceValues()
        resourceValues.isExcludedFromBackup = true
        var cacheDirectory = self.directory
        try? cacheDirectory.setResourceValues(resourceValues)
    }

    /// Goes up with every sign-in and removal: what was read before belongs to somebody else, or to
    /// data that is gone.
    var generation: Int { lock.withLock { changesOfData } }

    // MARK: - Whose data this is

    /// The account signed in last, written beside the databases so the data and the name of its
    /// owner can only be lost together (#469).
    var owner: String? {
        lock.withLock {
            guard let data = try? Data(contentsOf: ownerFile) else { return nil }
            return try? decoder.decode(String.self, from: data)
        }
    }

    /// Called for every sign-in. What earlier versions stored as JSON files belongs to the account
    /// recorded so far, so it goes into that account's database first, even when somebody else is
    /// signing in now. With nobody recorded it goes to `userId`.
    ///
    /// The same account finds its data where it left it -- an inspection recorded with no signal
    /// exists nowhere else until it uploads, and an expired session must not cost it.
    func adopt(userId: String) {
        lock.withLock {
            changesOfData += 1
            let previous = owner
            if let previous, previous != userId { _ = try? database() }
            close()
            if previous == nil { moveDatabase(from: fileName(nil), to: fileName(userId)) }
            try? encoder.encode(userId).write(to: ownerFile, options: .atomic)
        }
    }

    /// Removes the signed-in account's data, queue included.
    func deleteCurrent() {
        lock.withLock {
            changesOfData += 1
            let name = fileName(owner)
            close()
            removeDatabase(name)
            // Files of an earlier version that were never imported are this account's too.
            for file in jsonFiles() where file != ownerFile {
                try? FileManager.default.removeItem(at: file)
            }
        }
    }

    // MARK: - Database

    private var ownerFile: URL { directory.appendingPathComponent("owner-user-id.json") }

    private func fileName(_ userId: String?) -> String {
        userId.map { "offline-\($0).db" } ?? "offline.db"
    }

    private func close() {
        try? open?.queue.close()
        open = nil
    }

    private func database() throws -> DatabaseQueue {
        try lock.withLock {
            let name = fileName(owner)
            let queue: DatabaseQueue
            if let open, open.name == name {
                queue = open.queue
            } else {
                close()
                queue = try openDatabase(name)
                open = (name, queue)
                importCache(into: queue)
            }
            // Tried on every access: a file that cannot be read now may be readable later.
            importQueue(into: queue)
            return queue
        }
    }

    private func openDatabase(_ name: String) throws -> DatabaseQueue {
        let url = directory.appendingPathComponent(name)
        do {
            return try migrated(DatabaseQueue(path: url.path))
        } catch let error as DatabaseError where error.resultCode == .SQLITE_NOTADB || error.resultCode == .SQLITE_CORRUPT {
            // Moved aside, not deleted: queued visits may still be in it.
            let aside = directory.appendingPathComponent("\(name).unreadable-\(UUID().uuidString)")
            try FileManager.default.moveItem(at: url, to: aside)
            return try migrated(DatabaseQueue(path: url.path))
        }
    }

    /// Migrations only ever add: the queue cannot be fetched again, so nothing is ever rebuilt.
    private func migrated(_ queue: DatabaseQueue) throws -> DatabaseQueue {
        var migrator = DatabaseMigrator()
        migrator.registerMigration("v1") { db in
            try db.execute(sql: """
                CREATE TABLE cached_apiaries (id TEXT PRIMARY KEY, json BLOB NOT NULL);
                CREATE TABLE cached_hives (id TEXT PRIMARY KEY, apiaryId TEXT NOT NULL, qrToken TEXT NOT NULL, json BLOB NOT NULL);
                CREATE TABLE cached_inspections (id TEXT PRIMARY KEY, hiveId TEXT NOT NULL, date TEXT NOT NULL, json BLOB NOT NULL);
                CREATE TABLE cached_field_definitions (id TEXT PRIMARY KEY, apiaryId TEXT, json BLOB NOT NULL);
                CREATE TABLE cached_treatments (id TEXT PRIMARY KEY, hiveId TEXT, apiaryId TEXT, json BLOB NOT NULL);
                CREATE TABLE cached_moves (id TEXT PRIMARY KEY, hiveId TEXT NOT NULL, json BLOB NOT NULL);
                CREATE TABLE cached_qr_tokens (token TEXT PRIMARY KEY);
                CREATE TABLE sync_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE pending_inspections (clientId TEXT PRIMARY KEY, hiveId TEXT NOT NULL, json BLOB NOT NULL, createdAt DOUBLE NOT NULL);
                """)
        }
        migrator.registerMigration("v2") { db in
            try db.execute(sql: """
                CREATE TABLE pending_changes (inspectionId TEXT PRIMARY KEY, json BLOB NOT NULL, createdAt DOUBLE NOT NULL);
                """)
        }
        try migrator.migrate(queue)
        return queue
    }

    private func moveDatabase(from: String, to: String) {
        let source = directory.appendingPathComponent(from)
        let target = directory.appendingPathComponent(to)
        guard FileManager.default.fileExists(atPath: source.path),
              !FileManager.default.fileExists(atPath: target.path) else { return }
        // The journal first: it belongs to the database and must not be left behind.
        for suffix in ["-journal", ""] {
            try? FileManager.default.moveItem(atPath: source.path + suffix, toPath: target.path + suffix)
        }
    }

    private func removeDatabase(_ name: String) {
        let path = directory.appendingPathComponent(name).path
        for suffix in ["", "-journal", "-wal", "-shm"] {
            try? FileManager.default.removeItem(atPath: path + suffix)
        }
    }

    // MARK: - Files of earlier versions

    private func jsonFiles() -> [URL] {
        let contents = (try? FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)) ?? []
        return contents.filter { $0.pathExtension == "json" }
    }

    private func legacy<T: Decodable>(_ type: T.Type, from url: URL) -> T? {
        guard let data = try? Data(contentsOf: url) else { return nil }
        return try? decoder.decode(type, from: data)
    }

    /// The queue exists nowhere else. Its file goes only after the rows are stored; one that reads
    /// but does not decode is moved aside, one that cannot be read stays for the next time.
    private func importQueue(into queue: DatabaseQueue) {
        let url = directory.appendingPathComponent("pending-inspections.json")
        guard FileManager.default.fileExists(atPath: url.path), let data = try? Data(contentsOf: url) else { return }
        do {
            let entries: [PendingInspection]
            do {
                entries = try decoder.decode([PendingInspection].self, from: data)
            } catch {
                let aside = directory.appendingPathComponent("pending-inspections.unreadable-\(UUID().uuidString).txt")
                try FileManager.default.moveItem(at: url, to: aside)
                return
            }
            try queue.write { db in
                for entry in entries { try self.insert(entry, db) }
            }
            try FileManager.default.removeItem(at: url)
        } catch {
            // Left where it is and tried again.
        }
    }

    /// The cache could be fetched again, but not at an apiary with no signal right after an update.
    private func importCache(into queue: DatabaseQueue) {
        for url in jsonFiles() {
            let key = url.deletingPathExtension().lastPathComponent
            do {
                try queue.write { db in
                    if key == "apiaries", let items = legacy([ApiaryOut].self, from: url) {
                        for item in items { try insert(item, db) }
                    } else if key == "hives-by-id", let items = legacy([String: HiveOut].self, from: url) {
                        for item in items.values { try insert(item, db) }
                    } else if key.hasPrefix("hives-"), let items = legacy([HiveOut].self, from: url) {
                        for item in items { try insert(item, db) }
                    } else if key.hasPrefix("inspections-"), let items = legacy([InspectionOut].self, from: url) {
                        for item in items { try insert(item, db) }
                    } else if key.hasPrefix("fields-"), let items = legacy([FieldDefinitionOut].self, from: url) {
                        let apiaryId = key == "fields-user" ? nil : String(key.dropFirst("fields-".count))
                        for item in items { try insert(item, apiaryId: apiaryId, db) }
                    }
                }
                if key != "pending-inspections" && url != ownerFile { try? FileManager.default.removeItem(at: url) }
            } catch {
                // A cache file that does not import is simply fetched again.
            }
        }
    }

    // MARK: - Rows

    private func insert(_ apiary: ApiaryOut, _ db: Database) throws {
        try db.execute(sql: "INSERT OR REPLACE INTO cached_apiaries (id, json) VALUES (?, ?)",
                       arguments: [apiary.id, try encoder.encode(apiary)])
    }

    private func insert(_ hive: HiveOut, _ db: Database) throws {
        try db.execute(sql: "INSERT OR REPLACE INTO cached_hives (id, apiaryId, qrToken, json) VALUES (?, ?, ?, ?)",
                       arguments: [hive.id, hive.apiaryId, hive.qrToken, try encoder.encode(hive)])
    }

    private func insert(_ inspection: InspectionOut, _ db: Database) throws {
        try db.execute(sql: "INSERT OR REPLACE INTO cached_inspections (id, hiveId, date, json) VALUES (?, ?, ?, ?)",
                       arguments: [inspection.id, inspection.hiveId, inspection.date, try encoder.encode(inspection)])
    }

    private func insert(_ definition: FieldDefinitionOut, apiaryId: String?, _ db: Database) throws {
        try db.execute(sql: "INSERT OR REPLACE INTO cached_field_definitions (id, apiaryId, json) VALUES (?, ?, ?)",
                       arguments: [definition.id, apiaryId, try encoder.encode(definition)])
    }

    private func insert(_ treatment: PlannedTreatmentOut, _ db: Database) throws {
        let target = treatment.target
        try db.execute(sql: "INSERT OR REPLACE INTO cached_treatments (id, hiveId, apiaryId, json) VALUES (?, ?, ?, ?)",
                       arguments: [treatment.id, target.type == "hive" ? target.id : nil,
                                   target.type == "apiary" ? target.id : nil, try encoder.encode(treatment)])
    }

    private func insert(_ move: HiveMoveOut, _ db: Database) throws {
        try db.execute(sql: "INSERT OR REPLACE INTO cached_moves (id, hiveId, json) VALUES (?, ?, ?)",
                       arguments: [move.id, move.hiveId, try encoder.encode(move)])
    }

    private func insert(_ entry: PendingInspection, _ db: Database) throws {
        try db.execute(sql: "INSERT OR REPLACE INTO pending_inspections (clientId, hiveId, json, createdAt) VALUES (?, ?, ?, ?)",
                       arguments: [entry.clientId, entry.hiveId, try encoder.encode(entry),
                                   entry.createdAt.timeIntervalSince1970])
    }

    private func rows<T: Decodable>(_ sql: String, _ arguments: StatementArguments = StatementArguments()) -> [T] {
        let blobs = try? database().read { db in try Data.fetchAll(db, sql: sql, arguments: arguments) }
        return (blobs ?? []).compactMap { try? decoder.decode(T.self, from: $0) }
    }

    /// A cache that cannot be written is fetched again, so a failure is not reported.
    private func change(_ work: (Database) throws -> Void) {
        try? database().write(work)
    }

    // MARK: - Cache

    func apiaries() -> [ApiaryOut] {
        rows("SELECT json FROM cached_apiaries ORDER BY rowid")
    }

    /// The list as the server gave it: what is missing from it is gone or no longer shared.
    func replaceApiaries(_ items: [ApiaryOut]) {
        change { db in
            try db.execute(sql: "DELETE FROM cached_apiaries")
            for item in items { try insert(item, db) }
        }
    }

    func hives(apiaryId: String) -> [HiveOut] {
        rows("SELECT json FROM cached_hives WHERE apiaryId = ? ORDER BY rowid", [apiaryId])
    }

    func replaceHives(_ items: [HiveOut], apiaryId: String) {
        change { db in
            try db.execute(sql: "DELETE FROM cached_hives WHERE apiaryId = ?", arguments: [apiaryId])
            for item in items { try insert(item, db) }
        }
    }

    func rememberHive(_ hive: HiveOut) {
        change { db in try insert(hive, db) }
    }

    func hive(id: String) -> HiveOut? {
        rows("SELECT json FROM cached_hives WHERE id = ?", [id]).first
    }

    /// Lets a scanned QR code find its hive while offline.
    func hive(qrToken: String) -> HiveOut? {
        rows("SELECT json FROM cached_hives WHERE qrToken = ?", [qrToken]).first
    }

    func inspections(hiveId: String) -> [InspectionOut] {
        rows("SELECT json FROM cached_inspections WHERE hiveId = ? ORDER BY date DESC, rowid", [hiveId])
    }

    /// One page of a hive's inspections; what the server no longer lists on it stays until a sync.
    func rememberInspections(_ items: [InspectionOut]) {
        change { db in for item in items { try insert(item, db) } }
    }

    /// `apiaryId == nil` are the user's own fields.
    func fieldDefinitions(apiaryId: String?) -> [FieldDefinitionOut] {
        rows("SELECT json FROM cached_field_definitions WHERE apiaryId IS ? ORDER BY rowid", [apiaryId])
    }

    func replaceFieldDefinitions(_ items: [FieldDefinitionOut], apiaryId: String?) {
        change { db in
            try db.execute(sql: "DELETE FROM cached_field_definitions WHERE apiaryId IS ?", arguments: [apiaryId])
            for item in items { try insert(item, apiaryId: apiaryId, db) }
        }
    }

    // MARK: - Sync

    /// Replaces the whole copy of the server's data with the pages of a snapshot, unless the
    /// account changed since `generation` was read. The queue is not among these tables.
    func replaceAll(_ pages: [SyncSnapshot], syncedAt: Date, ifGeneration generation: Int) -> Bool {
        lock.withLock {
            guard changesOfData == generation else { return false }
            do {
                try database().write { db in
                    for table in ["cached_apiaries", "cached_hives", "cached_inspections", "cached_treatments",
                                  "cached_field_definitions", "cached_moves", "cached_qr_tokens"] {
                        try db.execute(sql: "DELETE FROM \(table)")
                    }
                    for page in pages {
                        for item in page.apiaries { try insert(item, db) }
                        for item in page.hives { try insert(item, db) }
                        for item in page.inspections { try insert(item, db) }
                        for item in page.treatments { try insert(item, db) }
                        for item in page.fieldDefinitions { try insert(item, apiaryId: item.apiaryId, db) }
                        for item in page.moves { try insert(item, db) }
                        for token in page.qrTokens {
                            try db.execute(sql: "INSERT OR REPLACE INTO cached_qr_tokens (token) VALUES (?)",
                                           arguments: [token])
                        }
                    }
                    try db.execute(sql: "INSERT OR REPLACE INTO sync_meta (key, value) VALUES ('last_synced_at', ?)",
                                   arguments: [String(syncedAt.timeIntervalSince1970)])
                }
                return true
            } catch {
                return false
            }
        }
    }

    func lastSyncedAt() -> Date? {
        let value = try? database().read { db in
            try String.fetchOne(db, sql: "SELECT value FROM sync_meta WHERE key = 'last_synced_at'")
        }
        return value.flatMap { Double($0) }.map { Date(timeIntervalSince1970: $0) }
    }

    /// True when the screens can read from here without asking the server: a sync filled the copy
    /// once, and this phone has changed nothing since that the copy might not have (#882).
    func isCurrent(_ writes: WriteTracker) -> Bool {
        writes.reflected && lastSyncedAt() != nil
    }

    func apiary(id: String) -> ApiaryOut? {
        rows("SELECT json FROM cached_apiaries WHERE id = ?", [id]).first
    }

    func rememberApiary(_ apiary: ApiaryOut) {
        change { db in try insert(apiary, db) }
    }

    func forgetApiary(id: String) {
        change { db in try db.execute(sql: "DELETE FROM cached_apiaries WHERE id = ?", arguments: [id]) }
    }

    func forgetHive(id: String) {
        change { db in try db.execute(sql: "DELETE FROM cached_hives WHERE id = ?", arguments: [id]) }
    }

    func forgetInspection(id: String) {
        change { db in try db.execute(sql: "DELETE FROM cached_inspections WHERE id = ?", arguments: [id]) }
    }

    /// A printed sticker of this account that is on no hive yet.
    func isFreeToken(_ token: String) -> Bool {
        let found = try? database().read { db in
            try Int.fetchOne(db, sql: "SELECT COUNT(*) FROM cached_qr_tokens WHERE token = ?", arguments: [token])
        }
        return (found ?? 0) > 0
    }

    /// True once a sync filled the copy: what is missing from it then does not exist.
    var hasSynced: Bool { lastSyncedAt() != nil }

    func allHives() -> [HiveOut] { rows("SELECT json FROM cached_hives") }

    func allInspections() -> [InspectionOut] { rows("SELECT json FROM cached_inspections") }

    func treatments() -> [PlannedTreatmentOut] { rows("SELECT json FROM cached_treatments") }

    func rememberTreatment(_ treatment: PlannedTreatmentOut) {
        change { db in try insert(treatment, db) }
    }

    func forgetTreatment(id: String) {
        change { db in try db.execute(sql: "DELETE FROM cached_treatments WHERE id = ?", arguments: [id]) }
    }

    func moves() -> [HiveMoveOut] { rows("SELECT json FROM cached_moves") }

    func rememberMoves(_ items: [HiveMoveOut]) {
        change { db in for item in items { try insert(item, db) } }
    }

    /// The last home summary the server gave: it knows things the copy does not, such as the settings.
    func lastHome() -> HomeSummary? {
        let value = try? database().read { db in
            try String.fetchOne(db, sql: "SELECT value FROM sync_meta WHERE key = 'last_home'")
        }
        return value.flatMap { try? decoder.decode(HomeSummary.self, from: Data($0.utf8)) }
    }

    func rememberHome(_ home: HomeSummary) {
        guard let data = try? encoder.encode(home), let text = String(data: data, encoding: .utf8) else { return }
        change { db in
            try db.execute(sql: "INSERT OR REPLACE INTO sync_meta (key, value) VALUES ('last_home', ?)",
                           arguments: [text])
        }
    }

    /// For tests: makes the copy count as never synced.
    func forgetLastSync() {
        change { db in try db.execute(sql: "DELETE FROM sync_meta") }
    }

    /// For tests: the keys of a cache table, in the order the server gave them.
    func ids(in table: String) -> [String] {
        let column = table == "cached_qr_tokens" ? "token" : "id"
        let ids = try? database().read { db in
            try String.fetchAll(db, sql: "SELECT \(column) FROM \(table) ORDER BY rowid")
        }
        return ids ?? []
    }

    // MARK: - Edits and deletions that wait

    func allChanges() -> [PendingChange] {
        rows("SELECT json FROM pending_changes ORDER BY createdAt, rowid")
    }

    func pendingChange(_ id: String) -> PendingChange? {
        let found: [PendingChange] = rows("SELECT json FROM pending_changes WHERE inspectionId = ?", [id])
        return found.first
    }

    /// Reports a failure, unlike the cache: this is the only place the change exists.
    func saveChange(_ change: PendingChange) throws {
        let data = try encoder.encode(change)
        try database().write { db in
            try db.execute(sql: "INSERT OR REPLACE INTO pending_changes (inspectionId, json, createdAt) VALUES (?, ?, ?)",
                           arguments: [change.inspectionId, data, change.createdAt.timeIntervalSince1970])
        }
    }

    func removeChange(_ id: String) {
        self.change { db in try db.execute(sql: "DELETE FROM pending_changes WHERE inspectionId = ?", arguments: [id]) }
    }

    func inspectionJSON(id: String) -> Data? {
        let found: [InspectionOut] = rows("SELECT json FROM cached_inspections WHERE id = ?", [id])
        return found.first.flatMap { try? encoder.encode($0) }
    }

    func inspection(json: Data) -> InspectionOut? {
        try? decoder.decode(InspectionOut.self, from: json)
    }

    /// The inspection as it looks with the change applied.
    func shown(_ change: PendingChange) -> InspectionOut? {
        let applied = InspectionMerge.apply(InspectionMerge.object(change.changes),
                                            to: InspectionMerge.object(change.base))
        return inspection(json: InspectionMerge.data(applied))
    }

    /// What the server listed, with what is still waiting here laid over it.
    func overlay(_ items: [InspectionOut]) -> [InspectionOut] {
        let waiting = Dictionary(allChanges().map { ($0.inspectionId, $0) }) { _, last in last }
        if waiting.isEmpty { return items }
        return items.compactMap { item in
            guard let change = waiting[item.id] else { return item }
            // A deletion the server refused did not happen.
            if change.deleted { return change.refusedStatus == nil ? nil : item }
            guard let data = try? encoder.encode(item) else { return item }
            let applied = InspectionMerge.apply(InspectionMerge.object(change.changes),
                                                to: InspectionMerge.object(data))
            return inspection(json: InspectionMerge.data(applied)) ?? item
        }
    }

    // MARK: - The upload queue
    //
    // The queue cannot be fetched again, so unlike the cache every failure is reported.

    func pendingInspections() throws -> [PendingInspection] {
        let blobs = try database().read { db in
            try Data.fetchAll(db, sql: "SELECT json FROM pending_inspections ORDER BY createdAt, rowid")
        }
        return try blobs.map { try decoder.decode(PendingInspection.self, from: $0) }
    }

    func savePending(_ entry: PendingInspection) throws {
        try database().write { db in try insert(entry, db) }
    }

    func removePending(clientId: String) throws {
        try database().write { db in
            try db.execute(sql: "DELETE FROM pending_inspections WHERE clientId = ?", arguments: [clientId])
        }
    }
}

/// True for the failures that mean "no usable connection right now" — those are the ones
/// worth answering from the cache or queueing. An HTTP 404 or 401 is a real answer from
/// the server and must keep surfacing as an error.
extension Error {
    var isOffline: Bool {
        if let urlError = self as? URLError {
            switch urlError.code {
            case .notConnectedToInternet, .networkConnectionLost, .timedOut,
                 .cannotConnectToHost, .cannotFindHost, .dataNotAllowed,
                 .internationalRoamingOff, .secureConnectionFailed:
                return true
            default:
                return false
            }
        }
        // APIClient wraps URLSession transport failures in .network; an HTTP status never
        // lands there, so anything but a URLError in that case is a connection failure too.
        if let apiError = self as? APIError, case .network(let underlying) = apiError {
            guard let urlError = underlying as? URLError else { return true }
            return urlError.isOffline
        }
        return false
    }
}
