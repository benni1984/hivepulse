package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.google.gson.annotations.SerializedName
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.SyncSnapshot
import com.hivepulse.app.data.local.*
import io.mockk.*
import kotlinx.coroutines.test.runTest
import org.junit.Assert.*
import org.junit.Test
import java.io.IOException

private data class Rows(
    val apiaries: List<String> = emptyList(),
    val hives: List<String> = emptyList(),
    val inspections: List<String> = emptyList(),
    val treatments: List<String> = emptyList(),
    @SerializedName("field_definitions") val fieldDefinitions: List<String> = emptyList(),
    val moves: List<String> = emptyList(),
    @SerializedName("qr_tokens") val qrTokens: List<String> = emptyList(),
)

private data class Case(
    val name: String = "",
    val before: Rows = Rows(),
    val pages: List<SyncSnapshot> = emptyList(),
    @SerializedName("disturbed_readings") val disturbedReadings: Int = 0,
    @SerializedName("failing_page") val failingPage: Int? = null,
    val synced: Boolean = false,
    val expected: Rows = Rows(),
)

private data class Cases(val cases: List<Case> = emptyList())

/** The tables of the local copy, without a database. */
private class FakeSyncDao : SyncDao {
    val apiaries = mutableListOf<CachedApiary>()
    val hives = mutableListOf<CachedHive>()
    val inspections = mutableListOf<CachedInspection>()
    val treatments = mutableListOf<CachedTreatment>()
    val fields = mutableListOf<CachedFieldDefinition>()
    val moves = mutableListOf<CachedMove>()
    val tokens = mutableListOf<CachedQrToken>()
    val meta = mutableMapOf<String, String>()

    override suspend fun insertApiaries(items: List<CachedApiary>) { apiaries += items }
    override suspend fun clearApiaries() = apiaries.clear()
    override suspend fun insertHives(items: List<CachedHive>) { hives += items }
    override suspend fun clearHives() = hives.clear()
    override suspend fun insertInspections(items: List<CachedInspection>) { inspections += items }
    override suspend fun clearInspections() = inspections.clear()
    override suspend fun insertTreatments(items: List<CachedTreatment>) { treatments += items }
    override suspend fun clearTreatments() = treatments.clear()
    override suspend fun insertFieldDefinitions(items: List<CachedFieldDefinition>) { fields += items }
    override suspend fun clearFieldDefinitions() = fields.clear()
    override suspend fun insertMoves(items: List<CachedMove>) { moves += items }
    override suspend fun clearMoves() = moves.clear()
    override suspend fun insertQrTokens(items: List<CachedQrToken>) { tokens += items }
    override suspend fun clearQrTokens() = tokens.clear()
    override suspend fun setMeta(item: SyncMeta) { meta[item.key] = item.value }
    override suspend fun meta(key: String): String? = meta[key]

    fun rows() = Rows(
        apiaries.map { it.id }, hives.map { it.id }, inspections.map { it.id }, treatments.map { it.id },
        fields.map { it.id }, moves.map { it.id }, tokens.map { it.token },
    )
}

class SyncRepositoryTest {

    private val gson = Gson()
    private val api = mockk<ApiService>()
    private val storage = mockk<OfflineStorage>()
    private val database = mockk<OfflineDatabase>()
    private val tokenStore = mockk<TokenStore>()
    private val writes = WriteTracker()
    private val dao = FakeSyncDao()

    private val repo = SyncRepository(api, storage, writes, tokenStore, gson).also {
        every { storage.db() } returns database
        every { storage.isCurrent(database) } returns true
        every { database.syncDao() } returns dao
        every { tokenStore.accessToken } returns "token"
    }

    private fun cases(): List<Case> = gson.fromJson(
        javaClass.getResourceAsStream("/sync/cases.json")!!.reader(), Cases::class.java,
    ).cases

    private fun serve(case: Case) {
        var disturbed = 0
        coEvery { api.syncSnapshot(any()) } answers {
            val cursor = firstArg<String?>()
            val index = if (cursor == null) 0 else case.pages.indexOfFirst { it.nextCursor == cursor } + 1
            if (index == case.failingPage) throw IOException("gone")
            if (index == 0 && disturbed < case.disturbedReadings) {
                disturbed++
                writes.begin()
                writes.end()
            }
            case.pages[index]
        }
    }

    @Test
    fun `the shared cases`() = runTest {
        val all = cases()
        assertTrue(all.isNotEmpty())
        for (case in all) {
            dao.meta.clear()
            dao.replace(
                localCopy(emptyList(), gson, 0),
                SyncMeta("seed", "x"),
            )
            dao.insertApiaries(case.before.apiaries.map { CachedApiary(it, "{}", 0) })
            dao.insertHives(case.before.hives.map { CachedHive(it, "a", "q", "{}", 0) })
            dao.insertInspections(case.before.inspections.map { CachedInspection(it, "h", "2026-01-01", "{}", 0) })
            serve(case)

            assertEquals(case.name, case.synced, repo.sync())
            assertEquals(case.name, case.expected, dao.rows())
            assertEquals(case.name, case.synced, repo.lastSyncedAt() != null)
        }
    }

    @Test
    fun `treatments and field definitions keep what they belong to`() = runTest {
        serve(cases().first())

        repo.sync()

        assertEquals(listOf("h1", null), dao.treatments.map { it.hiveId })
        assertEquals(listOf(null, "a1"), dao.treatments.map { it.apiaryId })
        assertEquals(listOf(null, "a1"), dao.fields.map { it.apiaryId })
        assertEquals("QR1", dao.hives.single().qrToken)
    }

    @Test
    fun `nobody signed in asks nothing`() = runTest {
        every { tokenStore.accessToken } returns null

        assertFalse(repo.sync())

        coVerify(exactly = 0) { api.syncSnapshot(any()) }
    }

    @Test
    fun `nothing is written once the account changed`() = runTest {
        serve(cases().first())
        every { storage.isCurrent(database) } returns false

        assertFalse(repo.sync())

        assertTrue(dao.apiaries.isEmpty())
    }

    @Test
    fun `a fresh copy is not read again`() = runTest {
        serve(cases().first())

        assertTrue(repo.syncIfStale())
        assertFalse(repo.syncIfStale())

        coVerify(exactly = 2) { api.syncSnapshot(any()) }
    }
}
