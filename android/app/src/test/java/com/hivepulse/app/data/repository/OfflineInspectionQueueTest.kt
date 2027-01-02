package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.InspectionCreateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.local.PendingInspection
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.local.PendingInspectionDao
import io.mockk.*
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.runTest
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

/**
 * An inspection recorded at the apiary must never be lost, must never be stored twice,
 * and a rejection from the server must not disappear into the queue.
 */
@OptIn(ExperimentalCoroutinesApi::class)
class OfflineInspectionQueueTest {

    private val api = mockk<ApiService>()
    private val dao = mockk<PendingInspectionDao>(relaxed = true)
    private var account = "u1"
    private val storage = mockk<OfflineStorage> {
        every { db().pendingInspectionDao() } returns dao
        every { ownerId } answers { account }
    }
    private val gson = Gson()
    private val changes = mockk<InspectionChanges>(relaxed = true)
    private lateinit var queue: OfflineInspectionQueue

    private val request = InspectionCreateRequest(
        date = "2026-04-23", queenSeen = true, queenColor = null, broodFrames = 5,
        honeyFrames = 2, mood = "calm", populationStrength = 3, varroaLevel = 1,
        swarmCellsSeen = false, treatmentApplied = null, feedingDone = false,
        feedingType = null, weightKg = null, notes = "Ruhig",
    )

    private fun saved(id: String = "i1", clientId: String? = null) = InspectionOut(
        id = id, hiveId = "h1", date = "2026-04-23", queenSeen = true, queenColor = null,
        broodFrames = 5, honeyFrames = 2, mood = "calm", populationStrength = 3,
        varroaLevel = 1, varroaCount = null, swarmCellsSeen = false, treatmentApplied = null,
        feedingDone = false, feedingType = null, weightKg = null, notes = "Ruhig",
        customFields = emptyMap(), clientId = clientId, createdAt = "2026-04-23T10:00:00",
    )

    @Before
    fun setUp() {
        queue = OfflineInspectionQueue(api, storage, gson, changes)
    }

    @After
    fun tearDown() = clearAllMocks()

    @Test
    fun `online save reaches the server and leaves nothing queued`() = runTest {
        val sent = slot<InspectionCreateRequest>()
        coEvery { api.createInspection("h1", capture(sent)) } returns saved()

        val result = queue.submit("h1", request)

        assertEquals("i1", result.id)
        assertFalse(result.isPending())
        assertNotNull("a client_id is always sent", sent.captured.clientId)
        coVerify { dao.delete(sent.captured.clientId!!) }
    }

    @Test
    fun `without a connection the visit is queued and returned as pending`() = runTest {
        coEvery { api.createInspection(any(), any()) } throws IOException("no network")
        val stored = slot<PendingInspection>()
        coEvery { dao.put(capture(stored)) } just Runs

        val result = queue.submit("h1", request)

        assertTrue(result.isPending())
        assertEquals("2026-04-23", result.date)
        assertEquals(5, result.broodFrames)
        assertEquals("h1", stored.captured.hiveId)
        coVerify(exactly = 0) { dao.delete(any()) }
    }

    @Test
    fun `a rejection from the server is reported, not queued`() = runTest {
        val http = HttpException(Response.error<Any>(422, okhttp3.ResponseBody.create(null, "bad")))
        coEvery { api.createInspection(any(), any()) } throws http
        val stored = slot<PendingInspection>()
        coEvery { dao.put(capture(stored)) } just Runs

        try {
            queue.submit("h1", request)
            fail("expected the HTTP error to surface")
        } catch (e: HttpException) {
            assertEquals(422, e.code())
        }
        coVerify { dao.delete(stored.captured.clientId) }
    }

    @Test
    fun `flush uploads every queued visit with its original client_id`() = runTest {
        val entries = listOf(
            PendingInspection("c1", "h1", gson.toJson(request.copy(clientId = "c1")), 1L),
            PendingInspection("c2", "h2", gson.toJson(request.copy(clientId = "c2")), 2L),
        )
        coEvery { dao.all() } returns entries
        coEvery { dao.count() } returns 0
        val sent = mutableListOf<InspectionCreateRequest>()
        coEvery { api.createInspection(any(), capture(sent)) } returns saved()

        assertEquals(0, queue.flush())

        assertEquals(listOf("c1", "c2"), sent.map { it.clientId })
        coVerify { dao.delete("c1") }
        coVerify { dao.delete("c2") }
    }

    @Test
    fun `flush stops at the first offline failure and keeps the entry`() = runTest {
        val entries = listOf(
            PendingInspection("c1", "h1", gson.toJson(request.copy(clientId = "c1")), 1L),
            PendingInspection("c2", "h2", gson.toJson(request.copy(clientId = "c2")), 2L),
        )
        coEvery { dao.all() } returns entries
        coEvery { dao.count() } returns 2
        coEvery { api.createInspection(any(), any()) } throws IOException("still offline")

        assertEquals(2, queue.flush())

        coVerify(exactly = 1) { api.createInspection(any(), any()) }
        coVerify { dao.recordFailure("c1", any()) }
        coVerify(exactly = 0) { dao.delete(any()) }
    }

    private fun httpError(code: Int) =
        HttpException(Response.error<Any>(code, okhttp3.ResponseBody.create(null, "x")))

    private fun entry(id: String, hive: String = "h1") =
        PendingInspection(id, hive, gson.toJson(request.copy(clientId = id)), 1L)

    @Test
    fun `flush never deletes an entry the server did not confirm`() = runTest {
        for (code in listOf(400, 401, 403, 404, 408, 409, 422, 429, 500, 503)) {
            clearMocks(api, dao)
            coEvery { dao.all() } returns listOf(entry("c1"))
            coEvery { dao.count() } returns 1
            coEvery { api.createInspection(any(), any()) } throws httpError(code)

            queue.flush()

            coVerify(exactly = 0) { dao.delete(any()) }
            coVerify { dao.recordFailure("c1", any()) }
        }
    }

    @Test
    fun `an entry the server refuses does not block the ones behind it`() = runTest {
        coEvery { dao.all() } returns listOf(entry("c1", "gone"), entry("c2"))
        coEvery { dao.count() } returns 1
        coEvery { api.createInspection("gone", any()) } throws httpError(404)
        coEvery { api.createInspection("h1", any()) } returns saved()

        // Nothing left that waiting would help: the worker must not retry for ever.
        assertEquals(0, queue.flush())

        coVerify { dao.delete("c2") }
        coVerify(exactly = 0) { dao.delete("c1") }
    }

    @Test
    fun `a server error on one entry does not block the others and is retried`() = runTest {
        coEvery { dao.all() } returns listOf(entry("c1", "broken"), entry("c2"))
        coEvery { dao.count() } returns 1
        coEvery { api.createInspection("broken", any()) } throws httpError(500)
        coEvery { api.createInspection("h1", any()) } returns saved()

        assertEquals(1, queue.flush())

        coVerify { dao.delete("c2") }
    }

    @Test
    fun `an expired session or a rate limit stops the flush and keeps everything`() = runTest {
        for (code in listOf(401, 429)) {
            clearMocks(api, dao)
            coEvery { dao.all() } returns listOf(entry("c1"), entry("c2"))
            coEvery { dao.count() } returns 2
            coEvery { api.createInspection(any(), any()) } throws httpError(code)

            assertEquals(2, queue.flush())

            coVerify(exactly = 1) { api.createInspection(any(), any()) }
            coVerify(exactly = 0) { dao.delete(any()) }
        }
    }

    @Test
    fun `a first attempt that fails for now leaves the visit queued`() = runTest {
        for (code in listOf(401, 429, 500, 503)) {
            clearMocks(api, dao)
            coEvery { api.createInspection(any(), any()) } throws httpError(code)

            val result = queue.submit("h1", request)

            assertTrue("HTTP $code", result.isPending())
            coVerify(exactly = 0) { dao.delete(any()) }
        }
    }

    @Test
    fun `an unexpected error on the first attempt keeps the visit`() = runTest {
        // Unknown is not a refusal: the server may or may not have it, and client_id makes a
        // second send harmless.
        coEvery { api.createInspection(any(), any()) } throws RuntimeException("unreadable answer")

        assertTrue(queue.submit("h1", request).isPending())

        coVerify(exactly = 0) { dao.delete(any()) }
    }

    @Test
    fun `a queued visit shows up in the hive's list`() = runTest {
        coEvery { dao.forHive("h1") } returns listOf(
            PendingInspection("c1", "h1", gson.toJson(request.copy(clientId = "c1")), 1L)
        )
        val pending = queue.pendingForHive("h1")
        assertEquals(1, pending.size)
        assertTrue(pending[0].isPending())
        assertEquals("c1", pending[0].clientId)
    }
    @Test
    fun `nothing more goes out once somebody else signed in`() = runTest {
        val entries = listOf("c1", "c2").map { PendingInspection(it, "h1", gson.toJson(request), 0) }
        coEvery { dao.all() } returns entries
        coEvery { api.createInspection(any(), any()) } answers {
            account = "u2"
            saved()
        }

        queue.flush()

        coVerify(exactly = 1) { api.createInspection(any(), any()) }
    }

    @Test
    fun `a refused entry is listed with the server's status`() = runTest {
        coEvery { dao.all() } returns listOf(
            entry("c1").copy(lastError = "refused:403"),
            entry("c2").copy(lastError = "HTTP 500 "),
            entry("c3"),
        )

        val refused = queue.refused()

        assertEquals(listOf("c1"), refused.map { it.clientId })
        assertEquals(403, refused[0].status)
        assertEquals("Ruhig", refused[0].inspection.notes)
    }

    @Test
    fun `a refusal is written down so that it can be shown`() = runTest {
        coEvery { dao.all() } returns listOf(entry("c1"))
        coEvery { api.createInspection(any(), any()) } throws httpError(404)

        queue.flush()

        coVerify { dao.recordFailure("c1", "refused:404") }
    }

    @Test
    fun `a lost connection does not take back what the server said`() = runTest {
        coEvery { dao.all() } returns listOf(entry("c1").copy(lastError = "refused:403"))
        coEvery { api.createInspection(any(), any()) } throws IOException("offline")

        queue.flush()

        coVerify(exactly = 0) { dao.recordFailure(any(), any()) }
    }

    @Test
    fun `sending again removes the entry once the server takes it`() = runTest {
        coEvery { dao.all() } returns listOf(entry("c1").copy(lastError = "refused:403"))
        coEvery { api.createInspection("h1", any()) } returns saved()

        assertTrue(queue.retry("c1"))

        coVerify { dao.delete("c1") }
    }

    @Test
    fun `sending again keeps a refused entry`() = runTest {
        coEvery { dao.all() } returns listOf(entry("c1"))
        coEvery { api.createInspection(any(), any()) } throws httpError(422)

        assertEquals(false, queue.retry("c1"))

        coVerify { dao.recordFailure("c1", "refused:422") }
        coVerify(exactly = 0) { dao.delete(any()) }
    }

    @Test
    fun `discarding removes only that entry`() = runTest {
        coEvery { dao.find("c1") } returns entry("c1").copy(lastError = "refused:403")
        queue.discard("c1")

        coVerify(exactly = 1) { dao.delete("c1") }
    }

    private fun waiting(edited: Boolean = false) =
        PendingInspection("c1", "h1", gson.toJson(request.copy(clientId = "c1")), 1L, edited = edited)

    @Test
    fun `a waiting visit can be changed and goes up with the new values`() = runTest {
        var entry: PendingInspection? = waiting()
        coEvery { dao.find("c1") } answers { entry }
        coEvery { dao.all() } answers { listOfNotNull(entry) }
        coEvery { dao.put(any()) } answers { entry = firstArg() }
        coEvery { api.createInspection(any(), any()) } throws IOException("offline")

        val result = queue.edit("c1", request.copy(notes = "Neu"))

        assertTrue(result.queued)
        assertEquals("Neu", result.inspection.notes)
        assertTrue(entry!!.edited)
    }

    @Test
    fun `an edited visit that an earlier attempt had stored is corrected afterwards`() = runTest {
        coEvery { dao.find("c1") } returns waiting(edited = true)
        coEvery { dao.all() } returns listOf(waiting(edited = true))
        coEvery { api.createInspection("h1", any()) } returns saved(clientId = "c1")

        queue.flush()

        coVerify { changes.edit("i1", any()) }
    }

    @Test
    fun `a waiting visit deleted without a connection stays hidden until the server has none`() = runTest {
        var entry: PendingInspection? = waiting()
        coEvery { dao.find("c1") } answers { entry }
        coEvery { dao.all() } answers { listOfNotNull(entry) }
        coEvery { dao.put(any()) } answers { entry = firstArg() }
        coEvery { dao.delete("c1") } answers { entry = null }
        coEvery { dao.forHive("h1") } answers { listOfNotNull(entry) }
        coEvery { api.createInspection(any(), any()) } throws IOException("offline")

        queue.discard("c1")
        assertTrue(queue.pendingForHive("h1").isEmpty())
        assertNotNull(entry)

        // An earlier attempt may have stored it: the server answers with it, and it is deleted.
        coEvery { api.createInspection(any(), any()) } returns saved(clientId = "c1")
        queue.flush()

        coVerify { changes.delete("i1") }
        assertNull(entry)
    }
}
