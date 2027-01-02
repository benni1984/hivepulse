import Foundation

/// The home summary worked out from the local copy, by the rules of `GET /home`
/// (`backend/app/routers/home.py`, #882). The shared cases in `home_cases.json` hold this, the
/// Android version and the server to one answer.
///
/// The copy holds neither the reminder settings nor the announcement, so those come from `last`,
/// the latest answer of the server.
enum HomeFromCopy {

    private static let dueSoonDays = 3
    private static let upcomingTreatmentDays = 30
    private static let shown = 5
    /// The server's default, for a phone that never had an answer from it.
    private static let defaultIntervalDays = 7

    /// Days as the server writes them. In UTC, so that adding days never meets a clock change and
    /// a timestamp gives the day the server would take from it.
    private static let days: DateFormatter = {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.timeZone = TimeZone(identifier: "UTC")
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter
    }()

    private static func shift(_ day: String, by count: Int) -> String {
        guard let date = days.date(from: day) else { return day }
        return days.string(from: date.addingTimeInterval(TimeInterval(count * 86_400)))
    }

    private static func daysLate(_ dueOn: String, _ today: String) -> Int {
        guard let due = days.date(from: dueOn), let now = days.date(from: today) else { return 0 }
        return max(Int((now.timeIntervalSince(due) / 86_400).rounded()), 0)
    }

    static func summary(apiaries: [ApiaryOut], hives: [HiveOut], inspections: [InspectionOut],
                        treatments: [PlannedTreatmentOut], last: HomeSummary?, today: String) -> HomeSummary {
        let interval = last?.inspections.intervalDays ?? defaultIntervalDays
        let apiaryNames = Dictionary(apiaries.map { ($0.id, $0.name) }, uniquingKeysWith: { first, _ in first })
        let visible = hives.filter { apiaryNames[$0.apiaryId] != nil }
        let latest = Dictionary(grouping: inspections, by: \.hiveId).compactMapValues { own in
            own.max { (String($0.date.prefix(10)), $0.createdAt) < (String($1.date.prefix(10)), $1.createdAt) }
        }

        let due = visible.map { hive -> HomeInspectionItem in
            let lastOn = latest[hive.id].map { String($0.date.prefix(10)) }
            // A hive that was never inspected is due that many days after it was created.
            let dueOn = shift(lastOn ?? days.string(from: hive.createdAt), by: interval)
            return HomeInspectionItem(
                hiveId: hive.id, hiveName: hive.name, apiaryName: apiaryNames[hive.apiaryId] ?? "",
                lastInspectionOn: lastOn, dueOn: dueOn, overdueDays: daysLate(dueOn, today))
        }.sorted { ($0.dueOn, $0.hiveName.lowercased()) < ($1.dueOn, $1.hiveName.lowercased()) }

        var counts = ["ok": 0, "watch": 0, "alert": 0, "unknown": 0]
        var attention: [HomeAttentionItem] = []
        for hive in visible {
            let (status, reasons) = health(of: latest[hive.id])
            counts[status, default: 0] += 1
            if status == "alert" || status == "watch" {
                attention.append(HomeAttentionItem(
                    hiveId: hive.id, hiveName: hive.name, apiaryName: apiaryNames[hive.apiaryId] ?? "",
                    status: status, reasons: reasons))
            }
        }
        attention.sort {
            ($0.status == "alert" ? 0 : 1, $0.hiveName.lowercased())
                < ($1.status == "alert" ? 0 : 1, $1.hiveName.lowercased())
        }

        let open = treatments.filter { $0.doneOn == nil }
        let upcomingUntil = shift(today, by: upcomingTreatmentDays)
        let upcoming = open.filter { $0.dueOn <= upcomingUntil }
            .sorted { ($0.dueOn, $0.createdAt) < ($1.dueOn, $1.createdAt) }
            .prefix(shown)
            .map { $0.asOf(today) }

        let soonUntil = shift(today, by: dueSoonDays)
        // A season that was over last month may have begun: say nothing rather than something old.
        let inSeason = last.map { $0.today.prefix(7) != today.prefix(7) || $0.inSeason } ?? true
        return HomeSummary(
            today: today,
            inSeason: inSeason,
            apiaryCount: apiaries.count,
            hiveCount: visible.count,
            inspections: HomeInspections(
                intervalDays: interval,
                overdueCount: due.filter { $0.dueOn < today }.count,
                dueSoonCount: due.filter { $0.dueOn >= today && $0.dueOn <= soonUntil }.count,
                next: Array(due.prefix(shown))),
            health: HomeHealth(
                ok: counts["ok"] ?? 0, watch: counts["watch"] ?? 0, alert: counts["alert"] ?? 0,
                unknown: counts["unknown"] ?? 0, attention: Array(attention.prefix(shown))),
            treatments: HomeTreatments(
                openCount: open.count,
                overdueCount: open.filter { $0.dueOn < today }.count,
                upcoming: upcoming),
            ad: last?.ad)
    }

    /// Status and reasons of a hive from its latest inspection; no inspection at all is `unknown`.
    private static func health(of latest: InspectionOut?) -> (String, [String]) {
        guard let latest else { return ("unknown", []) }
        var alert: [String] = []
        var watch: [String] = []
        if let varroa = latest.varroaLevel, varroa >= 3 { alert.append("varroa_high") }
        if latest.swarmCellsSeen == true { alert.append("swarm_cells") }
        if latest.mood == "aggressive" { alert.append("aggressive") }
        if latest.varroaLevel == 2 { watch.append("varroa_medium") }
        if latest.mood == "nervous" { watch.append("nervous") }
        if latest.queenSeen == false { watch.append("queen_not_seen") }
        if !alert.isEmpty { return ("alert", alert + watch) }
        if !watch.isEmpty { return ("watch", watch) }
        return ("ok", [])
    }
}

extension PlannedTreatmentOut {
    /// Overdue is a matter of today, not of the day the copy was taken.
    func asOf(_ today: String) -> PlannedTreatmentOut {
        PlannedTreatmentOut(
            id: id, target: target, apiaryName: apiaryName, product: product, dueOn: dueOn, note: note,
            amount: amount, withdrawalDays: withdrawalDays, doneOn: doneOn, hiveCountTreated: hiveCountTreated,
            overdue: doneOn == nil && dueOn < today, createdByName: createdByName, createdAt: createdAt)
    }
}

extension HiveOut {
    /// The hive as it is after a move.
    func moved(to apiary: String) -> HiveOut {
        HiveOut(
            id: id, qrToken: qrToken, apiaryId: apiary, name: name, hiveType: hiveType, latitude: latitude,
            longitude: longitude, acquisitionDate: acquisitionDate, notes: notes, customFields: customFields,
            initializedAt: initializedAt, lastInspectionAt: lastInspectionAt, createdAt: createdAt, access: access)
    }
}
