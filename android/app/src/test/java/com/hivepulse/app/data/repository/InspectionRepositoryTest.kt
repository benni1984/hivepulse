package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import io.mockk.*
import kotlinx.coroutines.test.runTest
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import com.hivepulse.app.data.local.OfflineCache

class InspectionRepositoryTest {

    private val api = mockk<ApiService>()
    private val cache = mockk<OfflineCache>(relaxed = true)
    private val queue = mockk<OfflineInspectionQueue>(relaxed = true)
    private val changes = mockk<InspectionChanges>(relaxed = true) {
        coEvery { overlay(any(), any()) } answers { secondArg() }
        coEvery { edit(any(), any()) } returns null
        coEvery { delete(any()) } returns null
    }
    private lateinit var repo: InspectionRepository

    @Before
    fun setUp() {
        repo = InspectionRepository(api, cache, queue, changes)
    }

    @After
    fun tearDown() = clearAllMocks()

    @Test
    fun `list returns paginated response from api`() = runTest {
        val paginated = PaginatedResponse(listOf(inspection("i1")), 1, 1, 1)
        coEvery { api.listInspections("h1", 1) } returns paginated

        val result = repo.list("h1")

        assertEquals(paginated, result)
    }

    @Test
    fun `list passes page parameter to api`() = runTest {
        val paginated = PaginatedResponse(emptyList<InspectionOut>(), 0, 2, 1)
        coEvery { api.listInspections("h1", 2) } returns paginated

        repo.list("h1", page = 2)

        coVerify { api.listInspections("h1", 2) }
    }

    @Test
    fun `create goes through the offline queue so a visit is never lost`() = runTest {
        // The queue stores the visit before any network attempt and returns either the
        // server's inspection or the queued one — the repository must not bypass it.
        val req = request()
        val created = inspection("i2")
        coEvery { queue.submit("h1", req) } returns created

        val result = repo.create("h1", req)

        assertEquals(created, result)
        coVerify { queue.submit("h1", req) }
        coVerify(exactly = 0) { api.createInspection(any(), any()) }
    }

    @Test
    fun `update calls api and returns updated inspection`() = runTest {
        val req = request()
        val updated = inspection("i1")
        coEvery { api.updateInspection("i1", req) } returns updated

        val result = repo.update("i1", req).inspection

        assertEquals(updated, result)
    }

    @Test
    fun `delete calls api deleteInspection`() = runTest {
        coEvery { api.deleteInspection("i1") } returns mockk(relaxed = true)

        repo.delete("i1")

        coVerify { api.deleteInspection("i1") }
    }

    private fun request() = InspectionCreateRequest(
        date = "2024-06-01", queenSeen = null, queenColor = null,
        broodFrames = null, honeyFrames = null, mood = null,
        populationStrength = null, varroaLevel = null, swarmCellsSeen = null,
        treatmentApplied = null, feedingDone = null, feedingType = null,
        weightKg = null, notes = null
    )

    private fun inspection(id: String) = InspectionOut(
        id = id, hiveId = "h1", date = "2024-06-01", queenSeen = null,
        queenColor = null, broodFrames = null, honeyFrames = null, mood = null,
        populationStrength = null, varroaCount = null, swarmCellsSeen = null,
        treatmentApplied = null, feedingDone = null, feedingType = null,
        weightKg = null, notes = null, customFields = emptyMap(), createdAt = "2024-06-01"
    )
}
