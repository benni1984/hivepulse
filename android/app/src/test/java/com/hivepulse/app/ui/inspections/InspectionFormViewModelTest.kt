package com.hivepulse.app.ui.inspections

import androidx.lifecycle.SavedStateHandle
import com.hivepulse.app.data.api.InspectionCreateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.repository.SavedChange
import com.hivepulse.app.data.repository.ApiaryRepository
import com.hivepulse.app.data.repository.HiveRepository
import com.hivepulse.app.data.repository.InspectionRepository
import io.mockk.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.*
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import com.hivepulse.app.data.sync.SyncScheduler

@OptIn(ExperimentalCoroutinesApi::class)
class InspectionFormViewModelTest {

    private val repo = mockk<InspectionRepository>()
    private val hiveRepo = mockk<HiveRepository>()
    private val apiaryRepo = mockk<ApiaryRepository>()
    private val syncScheduler = mockk<SyncScheduler>(relaxed = true)

    @Before
    fun setUp() {
        Dispatchers.setMain(UnconfinedTestDispatcher())
        coEvery { repo.listFieldDefinitions() } returns emptyList()
        coEvery { hiveRepo.get(any()) } returns com.hivepulse.app.data.api.HiveOut(
            id = "h1", qrToken = "token", apiaryId = "a1", name = "Hive 1",
            hiveType = "langstroth", latitude = null, longitude = null,
            acquisitionDate = null, notes = null, customFields = emptyMap(),
            initializedAt = "2024-01-01", lastInspectionAt = null, createdAt = "2024-01-01"
        )
        coEvery { apiaryRepo.fieldDefinitions(any()) } returns emptyList()
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
        clearAllMocks()
    }

    @Test
    fun `save creates new inspection when inspectionId is absent`() = runTest {
        val vm = vmForNew()
        coEvery { repo.create("h1", any()) } returns inspection("i1")

        vm.save(request())

        assertTrue(vm.state.value.saved)
        assertFalse(vm.state.value.isLoading)
    }

    @Test
    fun `save updates existing inspection when inspectionId is present`() = runTest {
        val vm = vmForEdit("i1")
        coEvery { repo.update("i1", any()) } returns SavedChange(inspection("i1"), queued = false)

        vm.save(request())

        assertTrue(vm.state.value.saved)
        coVerify { repo.update("i1", any()) }
        coVerify(exactly = 0) { repo.create(any(), any()) }
    }

    @Test
    fun `save failure sets error message`() = runTest {
        val vm = vmForNew()
        coEvery { repo.create(any(), any()) } throws RuntimeException("validation error")

        vm.save(request())

        assertEquals("validation error", vm.state.value.error)
        assertFalse(vm.state.value.saved)
        assertFalse(vm.state.value.isLoading)
    }

    @Test
    fun `clearError removes error from state`() = runTest {
        val vm = vmForNew()
        coEvery { repo.create(any(), any()) } throws RuntimeException("err")
        vm.save(request())
        assertNotNull(vm.state.value.error)

        vm.clearError()

        assertNull(vm.state.value.error)
    }

    @Test
    fun `hiveId is read from saved state`() {
        val vm = vmForNew()
        assertEquals("h1", vm.hiveId)
    }

    @Test
    fun `inspectionId is null when empty string is provided`() {
        val vm = vmForNew()
        assertNull(vm.inspectionId)
    }

    @Test
    fun `inspectionId is set when non-empty string is provided`() {
        val vm = vmForEdit("i42")
        assertEquals("i42", vm.inspectionId)
    }

    @Test
    fun `a new inspection loads the earlier visits for its second page`() = runTest {
        coEvery { repo.list("h1") } returns
            com.hivepulse.app.data.api.PaginatedResponse(listOf(inspection("i2"), inspection("i1")), 2, 1, 1)

        val vm = vmForNew()

        assertEquals(listOf("i2", "i1"), vm.state.value.history.map { it.id })
    }

    @Test
    fun `editing a visit loads no history and does not ask for it`() = runTest {
        val vm = vmForEdit("i1")

        assertTrue(vm.state.value.history.isEmpty())
        coVerify(exactly = 0) { repo.list(any(), any()) }
    }

    @Test
    fun `a history that cannot be loaded leaves the form as it was`() = runTest {
        coEvery { repo.list("h1") } throws RuntimeException("no route")

        val vm = vmForNew()

        assertTrue(vm.state.value.history.isEmpty())
        assertNull(vm.state.value.error)
    }

    @Test
    fun `saving keeps what the form cannot show`() {
        val stored = inspection("i1").copy(
            broodFrames = 0, feedingDone = true, feedingType = "Honigwaben",
            customFields = mapOf("Alt" to "x"),
        )
        val sent = InspectionCreateRequest(
            date = stored.date, queenSeen = null, queenColor = null, broodFrames = null, honeyFrames = null,
            mood = null, populationStrength = null, varroaLevel = null, swarmCellsSeen = null,
            treatmentApplied = null, feedingDone = true, feedingType = null, weightKg = null, notes = null,
            customFields = mapOf("Neu" to "y"),
        ).keeping(stored, shown = setOf("Neu"))

        assertEquals(0, sent.broodFrames)
        assertEquals("Honigwaben", sent.feedingType)
        assertEquals(mapOf("Alt" to "x", "Neu" to "y"), sent.customFields)
        assertEquals("3", formText(3.0))
        assertEquals("30.5", formText(30.5))
    }

    private fun vmForNew() = InspectionFormViewModel(
        SavedStateHandle(mapOf("hiveId" to "h1", "inspectionId" to "")), repo, hiveRepo, apiaryRepo, syncScheduler
    )

    private fun vmForEdit(inspectionId: String) = InspectionFormViewModel(
        SavedStateHandle(mapOf("hiveId" to "h1", "inspectionId" to inspectionId)), repo, hiveRepo, apiaryRepo, syncScheduler
    )

    private fun request() = InspectionCreateRequest(
        date = "2024-06-01", queenSeen = true, queenColor = "yellow",
        broodFrames = 5, honeyFrames = 3, mood = "calm",
        populationStrength = 3, varroaLevel = 1, swarmCellsSeen = false,
        treatmentApplied = null, feedingDone = false, feedingType = null,
        weightKg = 45.5, notes = "Looks good"
    )

    private fun inspection(id: String) = InspectionOut(
        id = id, hiveId = "h1", date = "2024-06-01", queenSeen = true,
        queenColor = "yellow", broodFrames = 5, honeyFrames = 3, mood = "calm",
        populationStrength = 3, varroaLevel = 1, varroaCount = null, swarmCellsSeen = false,
        treatmentApplied = null, feedingDone = false, feedingType = null,
        weightKg = 45.5, notes = "Looks good", customFields = emptyMap(),
        createdAt = "2024-06-01"
    )
}
