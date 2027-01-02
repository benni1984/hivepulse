package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.google.gson.JsonParser
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.InspectionCreateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.local.CachedInspection
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.local.PendingChange
import com.hivepulse.app.data.local.PendingChangeDao
import io.mockk.*
import kotlinx.coroutines.test.runTest
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody
import okhttp3.ResponseBody.Companion.toResponseBody
import okio.Buffer
import org.junit.Assert.*
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

/** An edit made without a connection must arrive, and must not silently overwrite anybody (#898). */
class InspectionChangesTest {

    private val gson = Gson()
    private val waiting = mutableMapOf<String, PendingChange>()
    private val changesDao = object : PendingChangeDao {
        override suspend fun put(item: PendingChange) { waiting[item.inspectionId] = item }
        override suspend fun all() = waiting.values.toList()
        override suspend fun forHive(hiveId: String) = waiting.values.filter { it.hiveId == hiveId }
        override suspend fun find(id: String) = waiting[id]
        override suspend fun delete(id: String) { waiting.remove(id) }
    }
    private val stored = InspectionOut(
        id = "i1", hiveId = "h1", date = "2026-04-23", queenSeen = true, queenColor = null,
        broodFrames = 5, honeyFrames = 2, mood = "calm", populationStrength = 3,
        varroaLevel = 1, varroaCount = null, swarmCellsSeen = false, treatmentApplied = null,
        feedingDone = false, feedingType = null, weightKg = 30.5, notes = "Ruhig",
        customFields = emptyMap(), clientId = null, createdAt = "2026-04-23T10:00:00", version = 1,
    )
    private val api = mockk<ApiService>()
    private val storage = mockk<OfflineStorage> {
        every { ownerId } returns "u1"
        every { db().pendingChangeDao() } returns changesDao
        every { db().cacheDao() } returns mockk(relaxed = true) {
            coEvery { inspection("i1") } returns CachedInspection("i1", "h1", stored.date, gson.toJson(stored), 0)
        }
    }
    private val changes = InspectionChanges(api, storage, gson)

    private val request = InspectionCreateRequest(
        date = "2026-04-23", queenSeen = true, queenColor = null, broodFrames = 7,
        honeyFrames = 2, mood = "calm", populationStrength = 3, varroaLevel = 1,
        swarmCellsSeen = false, treatmentApplied = null, feedingDone = false,
        feedingType = null, weightKg = null, notes = "Ruhig",
    )

    private fun RequestBody.text() = Buffer().also { writeTo(it) }.readUtf8()

    private fun conflict(current: InspectionOut) = HttpException(
        Response.error<Any>(
            409,
            """{"detail":{"code":"VERSION_CONFLICT","message":"x","current":${gson.toJson(current)}}}"""
                .toResponseBody("application/json".toMediaType()),
        )
    )

    @Test
    fun `only the changed fields are sent, a cleared one as null`() = runTest {
        val body = slot<RequestBody>()
        coEvery { api.patchInspection("i1", capture(body)) } returns stored.copy(broodFrames = 7)

        assertFalse(changes.edit("i1", request)!!.queued)

        assertEquals(
            JsonParser.parseString("""{"brood_frames":7,"weight_kg":null,"base_version":1}"""),
            JsonParser.parseString(body.captured.text()),
        )
        assertTrue(waiting.isEmpty())
    }

    @Test
    fun `without a connection the edit waits and the list shows it`() = runTest {
        coEvery { api.patchInspection(any(), any()) } throws IOException("offline")

        val saved = changes.edit("i1", request)!!

        assertTrue(saved.queued)
        assertEquals(7, saved.inspection.broodFrames)
        assertEquals(7, changes.overlay("h1", listOf(stored)).single().broodFrames)
        assertEquals(1, changes.flush())
    }

    @Test
    fun `a different field changed elsewhere is merged and sent again`() = runTest {
        val bodies = mutableListOf<RequestBody>()
        coEvery { api.patchInspection("i1", capture(bodies)) } throws
            conflict(stored.copy(mood = "nervous", version = 2)) andThen stored.copy(version = 3)

        changes.edit("i1", request)

        assertEquals(2, JsonParser.parseString(bodies.last().text()).asJsonObject.get("base_version").asInt)
        assertTrue(waiting.isEmpty())
    }

    @Test
    fun `the same field changed elsewhere waits for the person`() = runTest {
        coEvery { api.patchInspection("i1", any()) } throws conflict(stored.copy(broodFrames = 9, version = 2))

        val saved = changes.edit("i1", request)!!

        assertFalse(saved.queued)
        assertEquals(409, changes.refused().single().status)
        // Not by itself: that would overwrite the other side.
        assertEquals(0, changes.flush())
        coVerify(exactly = 1) { api.patchInspection(any(), any()) }
    }

    @Test
    fun `sending a conflict again puts the own value over the newer version`() = runTest {
        coEvery { api.patchInspection("i1", any()) } throws conflict(stored.copy(broodFrames = 9, version = 2))
        changes.edit("i1", request)
        val body = slot<RequestBody>()
        coEvery { api.patchInspection("i1", capture(body)) } returns stored.copy(version = 3)

        assertTrue(changes.retry("i1"))

        val sent = JsonParser.parseString(body.captured.text()).asJsonObject
        assertEquals(7, sent.get("brood_frames").asInt)
        assertEquals(2, sent.get("base_version").asInt)
    }

    @Test
    fun `a deletion without a connection hides the visit and goes up later`() = runTest {
        coEvery { api.deleteInspection("i1") } throws IOException("offline")
        assertEquals(true, changes.delete("i1"))
        assertTrue(changes.overlay("h1", listOf(stored)).isEmpty())

        coEvery { api.deleteInspection("i1") } returns
            Response.error(404, "".toResponseBody("application/json".toMediaType()))
        assertEquals(0, changes.flush())
        assertTrue(waiting.isEmpty())
    }

    @Test
    fun `the merge cases shared with the iPhone`() {
        val cases = javaClass.getResource("/sync/merge_cases.json")!!.readText()
        JsonParser.parseString(cases).asJsonArray.map { it.asJsonObject }.forEach { case ->
            val merged = mergeChanges(
                case.getAsJsonObject("base"), case.getAsJsonObject("changes"), case.getAsJsonObject("current"),
            )
            val name = case.get("name").asString
            assertEquals(name, case.getAsJsonObject("expect"), merged.changes)
            assertEquals(name, case.get("conflict").asBoolean, merged.conflict)
        }
    }
}
