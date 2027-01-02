package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.OfflineCache
import io.mockk.*
import kotlinx.coroutines.test.runTest
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.*
import org.junit.Test
import retrofit2.Response
import java.io.IOException
import java.time.LocalDate

/** Treatments, move history and the home summary from the local copy (#882). */
class LocalReadRestTest {

    // Not relaxed: a request the test did not expect fails it.
    private val api = mockk<ApiService>()
    private val cache = mockk<OfflineCache>(relaxed = true)
    private val treatments = TreatmentRepository(api, cache)
    private val moves = MoveRepository(api, cache)
    private val queue = mockk<OfflineInspectionQueue>()
    private val home = HomeRepository(api, cache, queue)

    private fun current() = coEvery { cache.isCurrent() } returns true

    private fun treatment(id: String, due: String, done: String? = null, hive: String = "h1") = PlannedTreatmentOut(
        id = id, target = TreatmentTargetOut("hive", hive, "Berta"), apiaryName = "Meadow", product = "Oxalic",
        dueOn = due, note = null, doneOn = done, overdue = false, createdByName = null, createdAt = "2026-01-01",
    )

    private fun move(id: String, hiveId: String, on: String) = HiveMoveOut(
        id, hiveId, "Berta", on, null, null,
        MovePlaceOut("a1", "Meadow", null, null), MovePlaceOut("a2", "Heath", null, null), null, on,
    )

    @Test
    fun `open treatments of a hive come from the copy, earliest first, overdue as of today`() = runTest {
        current()
        val yesterday = LocalDate.now().minusDays(1).toString()
        val later = LocalDate.now().plusDays(3).toString()
        coEvery { cache.treatments() } returns listOf(
            treatment("later", later), treatment("late", yesterday),
            treatment("done", yesterday, done = yesterday), treatment("other", yesterday, hive = "h2"),
        )

        val open = treatments.open(hiveId = "h1")

        assertEquals(listOf("late", "later"), open.map { it.id })
        assertEquals(listOf(true, false), open.map { it.overdue })
        assertEquals(listOf("done"), treatments.done(hiveId = "h1").map { it.id })
        assertTrue(treatments.open(apiaryId = "a1").isEmpty())
    }

    @Test
    fun `without a connection the treatments come from a synced copy`() = runTest {
        coEvery { cache.isCurrent() } returns false
        coEvery { cache.hasSynced() } returns true
        coEvery { api.treatments("open", "h1", null) } throws IOException()
        coEvery { cache.treatments() } returns listOf(treatment("t1", "2026-06-01"))

        assertEquals(listOf("t1"), treatments.open(hiveId = "h1").map { it.id })
    }

    @Test(expected = IOException::class)
    fun `without a connection and without a sync there is nothing to show`() = runTest {
        coEvery { cache.isCurrent() } returns false
        coEvery { cache.hasSynced() } returns false
        coEvery { api.treatments("open", null, null) } throws IOException()

        treatments.open()
    }

    @Test
    fun `a change made online goes into the copy`() = runTest {
        val done = treatment("t1", "2026-06-01", done = "2026-06-01")
        coEvery { api.markTreatmentDone("t1", any()) } returns done
        coEvery { api.deleteTreatment("t1") } returns Response.success(Unit)

        treatments.markDone("t1")
        treatments.delete("t1")

        coVerify { cache.putTreatment(done) }
        coVerify { cache.removeTreatment("t1") }
    }

    @Test
    fun `a hive's moves come from the copy, newest first`() = runTest {
        current()
        coEvery { cache.hive("h1") } returns mockk()
        coEvery { cache.moves() } returns listOf(
            move("old", "h1", "2026-04-01"), move("new", "h1", "2026-06-01"), move("x", "h2", "2026-05-01"),
        )

        assertEquals(listOf("new", "old"), moves.movesFor("h1").map { it.id })
    }

    @Test
    fun `the overview has the hives of the own apiaries, within the dates`() = runTest {
        current()
        coEvery { cache.apiaries() } returns listOf(
            mockk { every { id } returns "mine"; every { access } returns "owner" },
            mockk { every { id } returns "theirs"; every { access } returns "shared" },
        )
        coEvery { cache.allHives() } returns listOf(
            mockk { every { id } returns "h1"; every { apiaryId } returns "mine" },
            mockk { every { id } returns "h2"; every { apiaryId } returns "theirs" },
        )
        coEvery { cache.moves() } returns listOf(
            move("early", "h1", "2026-03-01"), move("in", "h1", "2026-05-01"), move("shared", "h2", "2026-05-02"),
        )

        assertEquals(listOf("in"), moves.overview("2026-04-01", "2026-06-01").map { it.id })
    }

    @Test
    fun `the server's home summary is kept for the settings and the announcement`() = runTest {
        val answer = mockk<HomeSummaryOut>()
        coEvery { api.home() } returns answer

        assertSame(answer, home.home())
        coVerify { cache.putHome(answer) }
    }

    @Test
    fun `without a connection the home summary is worked out from the copy, waiting visits included`() = runTest {
        coEvery { api.home() } throws IOException()
        coEvery { cache.hasSynced() } returns true
        coEvery { cache.lastHome() } returns null
        coEvery { cache.apiaries() } returns emptyList()
        coEvery { cache.allHives() } returns emptyList()
        coEvery { cache.allInspections() } returns emptyList()
        coEvery { cache.treatments() } returns emptyList()
        coEvery { queue.allPending() } returns emptyList()

        assertEquals(0, home.home().hiveCount)
        coVerify { queue.allPending() }
    }

    @Test(expected = IOException::class)
    fun `before the first sync a lost connection stays an error`() = runTest {
        coEvery { api.home() } throws IOException()
        coEvery { cache.hasSynced() } returns false

        home.home()
    }

    @Test
    fun `a refusal is not answered from the copy`() = runTest {
        coEvery { api.home() } throws retrofit2.HttpException(Response.error<Any>(401, "".toResponseBody()))

        assertTrue(runCatching { home.home() }.isFailure)
        coVerify(exactly = 0) { cache.hasSynced() }
    }
}
