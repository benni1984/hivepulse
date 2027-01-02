package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.OfflineCache
import com.hivepulse.app.data.local.WriteTracker
import io.mockk.*
import kotlinx.coroutines.test.runTest
import org.junit.Assert.*
import org.junit.Test

/** With a current local copy the screens read from it and ask the server nothing (#882). */
class LocalReadTest {

    // Not relaxed: a request the test did not expect fails it.
    private val api = mockk<ApiService>()
    private val cache = mockk<OfflineCache>(relaxed = true)
    private val queue = mockk<OfflineInspectionQueue>(relaxed = true)
    private val apiaries = ApiaryRepository(api, cache)
    private val hives = HiveRepository(api, cache)
    private val inspections = InspectionRepository(api, cache, queue, mockk<InspectionChanges>(relaxed = true) {
        coEvery { overlay(any(), any()) } answers { secondArg() }
    })

    private fun current() = coEvery { cache.isCurrent() } returns true

    private fun apiary(id: String, created: String) = mockk<ApiaryOut> {
        every { this@mockk.id } returns id
        every { createdAt } returns created
    }

    private fun hive(id: String, created: String) = mockk<HiveOut> {
        every { this@mockk.id } returns id
        every { createdAt } returns created
    }

    @Test
    fun `the apiaries come from the copy, oldest first`() = runTest {
        current()
        coEvery { cache.apiaries() } returns listOf(apiary("b", "2026-02-01"), apiary("a", "2026-01-01"))

        assertEquals(listOf("a", "b"), apiaries.list().map { it.id })
    }

    @Test
    fun `an apiary with no hives is an empty list, not a request`() = runTest {
        current()
        coEvery { cache.hivesForApiary("a1") } returns emptyList()

        assertTrue(hives.listForApiary("a1").isEmpty())
    }

    @Test
    fun `a hive the copy does not know is asked for`() = runTest {
        current()
        val fresh = hive("new", "2026-01-01")
        coEvery { cache.hive("new") } returns null
        coEvery { api.getHive("new") } returns fresh

        assertSame(fresh, hives.get("new"))
        coVerify { cache.putHive(fresh) }
    }

    @Test
    fun `inspections are the queued ones followed by the stored ones`() = runTest {
        current()
        val queued = mockk<InspectionOut>()
        val stored = mockk<InspectionOut>()
        coEvery { cache.hive("h1") } returns hive("h1", "2026-01-01")
        coEvery { queue.pendingForHive("h1") } returns listOf(queued)
        coEvery { cache.inspectionsForHive("h1") } returns listOf(stored)

        val page = inspections.list("h1")

        assertEquals(listOf(queued, stored), page.items)
        assertEquals(1, page.pages)
    }

    @Test
    fun `a scanned hive and a free sticker need no connection`() = runTest {
        current()
        coEvery { cache.hiveByQrToken("used") } returns hive("h1", "2026-01-01")
        coEvery { cache.hiveByQrToken("free") } returns null
        coEvery { cache.isFreeToken("free") } returns true

        assertTrue(hives.resolveQR("used") is QRScanResult.Linked)
        assertEquals(QRScanResult.Unlinked("free"), hives.resolveQR("free"))
    }

    @Test
    fun `without a current copy the server is asked first`() = runTest {
        coEvery { cache.isCurrent() } returns false
        coEvery { api.listApiaryFieldDefinitions("a1") } returns emptyList()

        apiaries.fieldDefinitions("a1")

        coVerify { api.listApiaryFieldDefinitions("a1") }
    }

    @Test
    fun `a deleted hive leaves the copy`() = runTest {
        coEvery { api.deleteHive("h1") } returns mockk(relaxed = true)

        hives.delete("h1")

        coVerify { cache.removeHive("h1") }
    }

    @Test
    fun `a change is not reflected until a sync read past it`() {
        val writes = WriteTracker()
        assertTrue(writes.reflected())

        writes.begin()
        assertFalse(writes.reflected())
        writes.end()
        assertFalse(writes.reflected())

        writes.synced(writes.mark())
        assertTrue(writes.reflected())
    }
}
