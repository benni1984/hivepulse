package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import java.time.LocalDate

/** The server's numbers (`backend/app/routers/home.py`). */
private const val DUE_SOON_DAYS = 3L
private const val UPCOMING_TREATMENT_DAYS = 30L
private const val SHOWN = 5
/** The server's default, for a phone that never had an answer from it. */
private const val DEFAULT_INTERVAL_DAYS = 7

/**
 * The home summary worked out from the local copy, by the rules of `GET /home` (#882). The shared
 * cases in `home/cases.json` hold this, the iPhone's version and the server to one answer.
 *
 * The copy holds neither the reminder settings nor the announcement, so those come from [last],
 * the latest answer of the server.
 */
fun homeFromCopy(
    apiaries: List<ApiaryOut>,
    hives: List<HiveOut>,
    inspections: List<InspectionOut>,
    treatments: List<PlannedTreatmentOut>,
    last: HomeSummaryOut?,
    today: LocalDate,
): HomeSummaryOut {
    val interval = last?.inspections?.intervalDays ?: DEFAULT_INTERVAL_DAYS
    val apiaryNames = apiaries.associate { it.id to it.name }
    val visible = hives.filter { it.apiaryId in apiaryNames }
    val latest = inspections.groupBy { it.hiveId }.mapValues { (_, own) ->
        own.maxWith(compareBy<InspectionOut> { it.date.take(10) }.thenBy { it.createdAt })
    }

    val due = visible.map { hive ->
        val lastOn = latest[hive.id]?.date?.take(10)
        // A hive that was never inspected is due that many days after it was created.
        val basis = day(lastOn) ?: day(hive.createdAt) ?: today
        val dueOn = basis.plusDays(interval.toLong())
        HomeInspectionOut(
            hiveId = hive.id,
            hiveName = hive.name,
            apiaryName = apiaryNames.getValue(hive.apiaryId),
            lastInspectionOn = lastOn,
            dueOn = dueOn.toString(),
            overdueDays = (today.toEpochDay() - dueOn.toEpochDay()).coerceAtLeast(0).toInt(),
        )
    }.sortedWith(compareBy<HomeInspectionOut> { it.dueOn }.thenBy { it.hiveName.lowercase() })

    val counts = mutableMapOf("ok" to 0, "watch" to 0, "alert" to 0, "unknown" to 0)
    val attention = mutableListOf<HomeAttentionOut>()
    for (hive in visible) {
        val (status, reasons) = healthOf(latest[hive.id])
        counts[status] = counts.getValue(status) + 1
        if (status == "alert" || status == "watch") {
            attention += HomeAttentionOut(hive.id, hive.name, apiaryNames.getValue(hive.apiaryId), status, reasons)
        }
    }
    attention.sortWith(compareBy<HomeAttentionOut> { it.status != "alert" }.thenBy { it.hiveName.lowercase() })

    val todayText = today.toString()
    val open = treatments.filter { it.doneOn == null }
    val upcomingUntil = today.plusDays(UPCOMING_TREATMENT_DAYS).toString()
    val upcoming = open.filter { it.dueOn <= upcomingUntil }
        .sortedWith(compareBy<PlannedTreatmentOut> { it.dueOn }.thenBy { it.createdAt.orEmpty() })
        .take(SHOWN)
        .map { it.copy(overdue = it.dueOn < todayText) }

    val soonUntil = today.plusDays(DUE_SOON_DAYS).toString()
    return HomeSummaryOut(
        today = todayText,
        // A season that was over last month may have begun: say nothing rather than something old.
        inSeason = last == null || last.today.take(7) != todayText.take(7) || last.inSeason,
        apiaryCount = apiaries.size,
        hiveCount = visible.size,
        inspections = HomeInspectionsOut(
            intervalDays = interval,
            overdueCount = due.count { it.dueOn < todayText },
            dueSoonCount = due.count { it.dueOn >= todayText && it.dueOn <= soonUntil },
            next = due.take(SHOWN),
        ),
        health = HomeHealthOut(
            ok = counts.getValue("ok"),
            watch = counts.getValue("watch"),
            alert = counts.getValue("alert"),
            unknown = counts.getValue("unknown"),
            attention = attention.take(SHOWN),
        ),
        treatments = HomeTreatmentsOut(
            openCount = open.size,
            overdueCount = open.count { it.dueOn < todayText },
            upcoming = upcoming,
        ),
        ad = last?.ad,
    )
}

private fun day(value: String?): LocalDate? = value?.let { runCatching { LocalDate.parse(it.take(10)) }.getOrNull() }

/** Status and reasons of a hive from its latest inspection; no inspection at all is `unknown`. */
private fun healthOf(latest: InspectionOut?): Pair<String, List<String>> {
    if (latest == null) return "unknown" to emptyList()
    val alert = mutableListOf<String>()
    val watch = mutableListOf<String>()
    val varroa = latest.varroaLevel
    if (varroa != null && varroa >= 3) alert += "varroa_high"
    if (latest.swarmCellsSeen == true) alert += "swarm_cells"
    if (latest.mood == "aggressive") alert += "aggressive"
    if (varroa == 2) watch += "varroa_medium"
    if (latest.mood == "nervous") watch += "nervous"
    if (latest.queenSeen == false) watch += "queen_not_seen"
    return when {
        alert.isNotEmpty() -> "alert" to alert + watch
        watch.isNotEmpty() -> "watch" to watch
        else -> "ok" to emptyList()
    }
}
