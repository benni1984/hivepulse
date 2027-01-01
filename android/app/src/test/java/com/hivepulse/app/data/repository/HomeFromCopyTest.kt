package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.google.gson.annotations.SerializedName
import com.hivepulse.app.data.api.*
import org.junit.Assert.*
import org.junit.Test
import java.time.LocalDate

private data class Expected(
    @SerializedName("apiary_count") val apiaryCount: Int = 0,
    @SerializedName("hive_count") val hiveCount: Int = 0,
    @SerializedName("overdue_count") val overdueCount: Int = 0,
    @SerializedName("due_soon_count") val dueSoonCount: Int = 0,
    val next: List<List<Any?>> = emptyList(),
    val ok: Int = 0,
    val watch: Int = 0,
    val alert: Int = 0,
    val unknown: Int = 0,
    val attention: List<List<Any?>> = emptyList(),
    @SerializedName("open_count") val openCount: Int = 0,
    @SerializedName("treatments_overdue") val treatmentsOverdue: Int = 0,
    val upcoming: List<List<Any?>> = emptyList(),
)

private data class HomeCase(
    val name: String = "",
    val today: String = "",
    @SerializedName("interval_days") val intervalDays: Int = 0,
    val apiaries: List<ApiaryOut> = emptyList(),
    val hives: List<HiveOut> = emptyList(),
    val inspections: List<InspectionOut> = emptyList(),
    val treatments: List<PlannedTreatmentOut> = emptyList(),
    val expected: Expected = Expected(),
)

private data class HomeCases(val cases: List<HomeCase> = emptyList())

/** The same cases the iPhone runs and the server answers (`backend/tests/test_home_fixtures.py`). */
class HomeFromCopyTest {

    private val gson = Gson()

    private fun cases(): List<HomeCase> = gson.fromJson(
        javaClass.getResourceAsStream("/home/cases.json")!!.reader(), HomeCases::class.java,
    ).cases

    private fun summary(intervalDays: Int, today: String, inSeason: Boolean = true, ad: HomeAdOut? = null) =
        HomeSummaryOut(
            today = today, inSeason = inSeason, apiaryCount = 0, hiveCount = 0,
            inspections = HomeInspectionsOut(intervalDays, 0, 0, emptyList()),
            health = HomeHealthOut(0, 0, 0, 0, emptyList()),
            treatments = HomeTreatmentsOut(0, 0, emptyList()),
            ad = ad,
        )

    private fun compute(case: HomeCase, last: HomeSummaryOut?) = homeFromCopy(
        case.apiaries, case.hives, case.inspections, case.treatments, last, LocalDate.parse(case.today),
    )

    /** Numbers read from JSON into `Any` are doubles. */
    private fun List<List<Any?>>.plain() = map { row -> row.map { if (it is Double) it.toInt() else it } }

    @Test
    fun `the shared cases`() {
        val cases = cases()
        assertTrue(cases.isNotEmpty())
        for (case in cases) {
            val home = compute(case, summary(case.intervalDays, case.today))
            val got = Expected(
                apiaryCount = home.apiaryCount,
                hiveCount = home.hiveCount,
                overdueCount = home.inspections.overdueCount,
                dueSoonCount = home.inspections.dueSoonCount,
                next = home.inspections.next.map { listOf(it.hiveId, it.dueOn, it.overdueDays, it.lastInspectionOn) },
                ok = home.health.ok,
                watch = home.health.watch,
                alert = home.health.alert,
                unknown = home.health.unknown,
                attention = home.health.attention.map { listOf(it.hiveId, it.status, it.reasons) },
                openCount = home.treatments.openCount,
                treatmentsOverdue = home.treatments.overdueCount,
                upcoming = home.treatments.upcoming.map { listOf(it.id, it.overdue) },
            )
            assertEquals(case.name, case.expected.copy(
                next = case.expected.next.plain(), attention = case.expected.attention.plain(),
            ), got)
        }
    }

    @Test
    fun `the interval and the announcement come from the last answer of the server`() {
        val case = cases().first { it.name == "due hives" }
        val ad = HomeAdOut("x", "Ad", "Title", "Body", null)

        val home = compute(case, summary(30, case.today, inSeason = false, ad = ad))

        assertEquals(30, home.inspections.intervalDays)
        assertEquals(0, home.inspections.overdueCount)
        assertFalse(home.inSeason)
        assertEquals(ad, home.ad)
    }

    @Test
    fun `a season that was over last month is not said to be over now`() {
        val case = cases().first()

        assertTrue(compute(case, summary(7, "2026-05-30", inSeason = false)).inSeason)
    }

    @Test
    fun `a phone that never had an answer uses the default interval`() {
        val case = cases().first { it.name == "due hives" }

        assertEquals(7, compute(case, null).inspections.intervalDays)
    }
}
