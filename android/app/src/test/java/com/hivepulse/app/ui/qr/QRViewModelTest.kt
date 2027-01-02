package com.hivepulse.app.ui.qr

import androidx.lifecycle.SavedStateHandle
import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.repository.ExportRepository
import com.hivepulse.app.data.repository.SavedDownload
import com.hivepulse.app.data.repository.HiveRepository
import com.hivepulse.app.data.repository.QrBatchRepository
import io.mockk.*
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.*
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class QRViewModelTest {

    private val hiveRepo   = mockk<HiveRepository>()
    private val batchRepo  = mockk<QrBatchRepository>()
    private val exportRepo = mockk<ExportRepository>()

    @Before fun setUp()    { Dispatchers.setMain(UnconfinedTestDispatcher()) }
    @After  fun tearDown() { Dispatchers.resetMain(); clearAllMocks() }

    // ── QRScanViewModel ──────────────────────────────────────────────────────

    @Test
    fun `resolve calls onLinked with hive id when result is Linked`() = runTest {
        coEvery { hiveRepo.resolveQR("token-abc") } returns QRScanResult.Linked(hive())
        val vm = QRScanViewModel(hiveRepo)
        var linkedId = ""

        vm.resolve("token-abc", onLinked = { linkedId = it }, onUnlinked = {})

        assertEquals("h1", linkedId)
        assertFalse(vm.state.value.isLoading)
        assertNull(vm.state.value.error)
    }

    @Test
    fun `resolve calls onUnlinked with token when result is Unlinked`() = runTest {
        coEvery { hiveRepo.resolveQR("new-token") } returns QRScanResult.Unlinked("new-token")
        val vm = QRScanViewModel(hiveRepo)
        var unlinkedToken = ""

        vm.resolve("new-token", onLinked = {}, onUnlinked = { unlinkedToken = it })

        assertEquals("new-token", unlinkedToken)
        assertFalse(vm.state.value.isLoading)
    }

    @Test
    fun `resolve failure sets error`() = runTest {
        coEvery { hiveRepo.resolveQR(any()) } throws RuntimeException("Token not found")
        val vm = QRScanViewModel(hiveRepo)

        vm.resolve("bad-token", onLinked = {}, onUnlinked = {})

        assertEquals("Token not found", vm.state.value.error)
        assertFalse(vm.state.value.isLoading)
    }

    @Test
    fun `resolve marks a 404 as an unknown code instead of showing the status line`() = runTest {
        val notFound = retrofit2.HttpException(
            retrofit2.Response.error<Any>(404, "{}".toResponseBody(null))
        )
        coEvery { hiveRepo.resolveQR(any()) } throws notFound
        val vm = QRScanViewModel(hiveRepo)

        vm.resolve("bad-token", onLinked = {}, onUnlinked = {})

        assertTrue(vm.state.value.unknownCode)
        assertNull(vm.state.value.error)
        assertFalse(vm.state.value.isLoading)

        vm.clearError()
        assertFalse(vm.state.value.unknownCode)
    }

    @Test
    fun `QRScanViewModel clearError removes error from state`() = runTest {
        coEvery { hiveRepo.resolveQR(any()) } throws RuntimeException("err")
        val vm = QRScanViewModel(hiveRepo)
        vm.resolve("x", {}, {})

        vm.clearError()

        assertNull(vm.state.value.error)
    }

    // ── QRBatchListViewModel ─────────────────────────────────────────────────

    @Test
    fun `QRBatchListViewModel init loads batches on construction`() = runTest {
        val batches = listOf(batchSummary("b1"), batchSummary("b2"))
        coEvery { batchRepo.list() } returns batches

        val vm = QRBatchListViewModel(batchRepo)

        assertEquals(batches, vm.state.value.batches)
        assertFalse(vm.state.value.isLoading)
    }

    @Test
    fun `QRBatchListViewModel load failure sets error`() = runTest {
        coEvery { batchRepo.list() } throws RuntimeException("Server error")

        val vm = QRBatchListViewModel(batchRepo)

        assertEquals("Server error", vm.state.value.error)
        assertTrue(vm.state.value.batches.isEmpty())
    }

    @Test
    fun `create prepends new batch summary to list`() = runTest {
        val existing = batchSummary("b1")
        coEvery { batchRepo.list() } returns listOf(existing)
        coEvery { batchRepo.create(5) } returns batchOut("b2")
        val vm = QRBatchListViewModel(batchRepo)

        vm.create(5)

        assertEquals("b2", vm.state.value.batches.first().id)
        assertEquals(2, vm.state.value.batches.size)
        assertFalse(vm.state.value.isCreating)
    }

    @Test
    fun `create failure sets error`() = runTest {
        coEvery { batchRepo.list() } returns emptyList()
        coEvery { batchRepo.create(any()) } throws RuntimeException("limit reached")
        val vm = QRBatchListViewModel(batchRepo)

        vm.create(10)

        assertEquals("limit reached", vm.state.value.error)
        assertFalse(vm.state.value.isCreating)
    }

    @Test
    fun `a batch with a code on a hive cannot be deleted`() = runTest {
        coEvery { batchRepo.list() } returns emptyList()
        val vm = QRBatchListViewModel(batchRepo)

        assertFalse(vm.canDelete(QrBatchSummary("b1", 5, "2024-01-01", 2)))
        assertTrue(vm.canDelete(QrBatchSummary("b2", 5, "2024-01-01", 0)))
    }

    @Test
    fun `delete removes the batch from the list`() = runTest {
        val unused = QrBatchSummary("b1", 5, "2024-01-01", 0)
        val inUse  = QrBatchSummary("b2", 5, "2024-01-01", 3)
        coEvery { batchRepo.list() } returns listOf(unused, inUse)
        coEvery { batchRepo.delete("b1") } just Runs
        val vm = QRBatchListViewModel(batchRepo)

        vm.delete(unused)

        assertEquals(listOf("b2"), vm.state.value.batches.map { it.id })
        assertNull(vm.state.value.error)
        assertFalse(vm.state.value.batchInUse)
    }

    @Test
    fun `delete never asks the server about a batch in use`() = runTest {
        val inUse = QrBatchSummary("b1", 5, "2024-01-01", 1)
        coEvery { batchRepo.list() } returns listOf(inUse)
        val vm = QRBatchListViewModel(batchRepo)

        vm.delete(inUse)

        coVerify(exactly = 0) { batchRepo.delete(any()) }
        assertEquals(1, vm.state.value.batches.size)
    }

    @Test
    fun `a refusal from the server keeps the batch and sets batchInUse`() = runTest {
        val unused = QrBatchSummary("b1", 5, "2024-01-01", 0)
        coEvery { batchRepo.list() } returns listOf(unused)
        coEvery { batchRepo.delete("b1") } throws RuntimeException("in_use")
        val vm = QRBatchListViewModel(batchRepo)

        vm.delete(unused)

        assertEquals(1, vm.state.value.batches.size)
        assertTrue(vm.state.value.batchInUse)
        assertNull(vm.state.value.error)
    }

    @Test
    fun `any other delete failure becomes the error and keeps the batch`() = runTest {
        val unused = QrBatchSummary("b1", 5, "2024-01-01", 0)
        coEvery { batchRepo.list() } returns listOf(unused)
        coEvery { batchRepo.delete("b1") } throws RuntimeException("delete_failed_500")
        val vm = QRBatchListViewModel(batchRepo)

        vm.delete(unused)

        assertEquals("delete_failed_500", vm.state.value.error)
        assertFalse(vm.state.value.batchInUse)
        assertEquals(1, vm.state.value.batches.size)
    }

    @Test
    fun `clearError also clears batchInUse`() = runTest {
        val unused = QrBatchSummary("b1", 5, "2024-01-01", 0)
        coEvery { batchRepo.list() } returns listOf(unused)
        coEvery { batchRepo.delete("b1") } throws RuntimeException("in_use")
        val vm = QRBatchListViewModel(batchRepo)
        vm.delete(unused)

        vm.clearError()

        assertFalse(vm.state.value.batchInUse)
    }

    @Test
    fun `QRBatchListViewModel clearError removes error from state`() = runTest {
        coEvery { batchRepo.list() } throws RuntimeException("err")
        val vm = QRBatchListViewModel(batchRepo)

        vm.clearError()

        assertNull(vm.state.value.error)
    }

    // ── QRBatchDetailViewModel ───────────────────────────────────────────────

    @Test
    fun `QRBatchDetailViewModel init loads batch by id`() = runTest {
        val batch = batchOut("b1")
        coEvery { batchRepo.get("b1") } returns batch
        val vm = QRBatchDetailViewModel(SavedStateHandle(mapOf("batchId" to "b1")), batchRepo, exportRepo)

        assertEquals(batch, vm.state.value.batch)
        assertFalse(vm.state.value.isLoading)
    }

    @Test
    fun `QRBatchDetailViewModel load failure sets error`() = runTest {
        coEvery { batchRepo.get("b1") } throws RuntimeException("not found")
        val vm = QRBatchDetailViewModel(SavedStateHandle(mapOf("batchId" to "b1")), batchRepo, exportRepo)

        assertEquals("not found", vm.state.value.error)
        assertNull(vm.state.value.batch)
    }

    @Test
    fun `downloadPdf saves the file and exposes it for the confirmation`() = runTest {
        coEvery { batchRepo.get("b1") } returns batchOut("b1")
        val saved = SavedDownload("HivePulse_QR_batch_b1.pdf", "content://media/external/downloads/1")
        coEvery { exportRepo.downloadQrBatchPdf("b1") } returns saved
        val vm = QRBatchDetailViewModel(SavedStateHandle(mapOf("batchId" to "b1")), batchRepo, exportRepo)

        vm.downloadPdf()

        assertEquals(saved, vm.state.value.downloaded)
        assertFalse(vm.state.value.isDownloading)
        assertNull(vm.state.value.error)
    }

    @Test
    fun `downloadPdf failure sets error instead of failing silently`() = runTest {
        coEvery { batchRepo.get("b1") } returns batchOut("b1")
        coEvery { exportRepo.downloadQrBatchPdf("b1") } throws RuntimeException("HTTP 500")
        val vm = QRBatchDetailViewModel(SavedStateHandle(mapOf("batchId" to "b1")), batchRepo, exportRepo)

        vm.downloadPdf()

        assertEquals("HTTP 500", vm.state.value.error)
        assertNull(vm.state.value.downloaded)
        assertFalse(vm.state.value.isDownloading)
    }

    @Test
    fun `downloadPdf ignores repeated taps while a download is running`() = runTest {
        coEvery { batchRepo.get("b1") } returns batchOut("b1")
        val gate = CompletableDeferred<Unit>()
        coEvery { exportRepo.downloadQrBatchPdf("b1") } coAnswers { gate.await(); SavedDownload("f.pdf", null) }
        val vm = QRBatchDetailViewModel(SavedStateHandle(mapOf("batchId" to "b1")), batchRepo, exportRepo)

        vm.downloadPdf()
        vm.downloadPdf()
        vm.downloadPdf()
        assertTrue(vm.state.value.isDownloading)

        gate.complete(Unit)

        coVerify(exactly = 1) { exportRepo.downloadQrBatchPdf("b1") }
        assertFalse(vm.state.value.isDownloading)
        assertNotNull(vm.state.value.downloaded)
    }

    @Test
    fun `clearDownloaded resets the saved file`() = runTest {
        coEvery { batchRepo.get("b1") } returns batchOut("b1")
        coEvery { exportRepo.downloadQrBatchPdf("b1") } returns SavedDownload("f.pdf", null)
        val vm = QRBatchDetailViewModel(SavedStateHandle(mapOf("batchId" to "b1")), batchRepo, exportRepo)
        vm.downloadPdf()

        vm.clearDownloaded()

        assertNull(vm.state.value.downloaded)
    }

    @Test
    fun `QRBatchDetailViewModel clearError removes error from state`() = runTest {
        coEvery { batchRepo.get("b1") } throws RuntimeException("err")
        val vm = QRBatchDetailViewModel(SavedStateHandle(mapOf("batchId" to "b1")), batchRepo, exportRepo)

        vm.clearError()

        assertNull(vm.state.value.error)
    }

    // ── Helpers ──────────────────────────────────────────────────────────────

    private fun hive() = HiveOut(
        id = "h1", qrToken = "token-abc", apiaryId = "a1",
        name = "Hive 1", hiveType = "Langstroth",
        latitude = null, longitude = null,
        acquisitionDate = null, notes = null,
        customFields = emptyMap(),
        initializedAt = "2024-01-01T00:00:00",
        lastInspectionAt = null,
        createdAt = "2024-01-01T00:00:00"
    )

    private fun batchSummary(id: String) = QrBatchSummary(id, 5, "2024-01-01", 0)
    private fun batchOut(id: String)     = QrBatchOut(id, 5, "2024-01-01", emptyList())
}
