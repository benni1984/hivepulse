package com.hivepulse.app.local

import androidx.room.Room
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.hivepulse.app.data.local.*
import com.hivepulse.app.data.repository.LocalCopy
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class SyncDaoTest {

    private val database = Room.inMemoryDatabaseBuilder(
        InstrumentationRegistry.getInstrumentation().targetContext, OfflineDatabase::class.java,
    ).build()

    @After
    fun close() = database.close()

    @Test
    fun replacingTheCopyKeepsWhatWaitsForUpload() = runBlocking {
        database.cacheDao().putApiaries(listOf(CachedApiary("gone", "{}", 0)))
        database.pendingInspectionDao().put(PendingInspection("c1", "h1", "{}", 1))

        database.syncDao().replace(
            LocalCopy(
                listOf(CachedApiary("a1", "{}", 1)), listOf(CachedHive("h1", "a1", "QR1", "{}", 1)),
                emptyList(), emptyList(), emptyList(), emptyList(), listOf(CachedQrToken("FREE1")),
            ),
            SyncMeta("last_synced_at", "42"),
        )

        assertEquals(listOf("a1"), database.cacheDao().apiaries().map { it.id })
        assertEquals("h1", database.cacheDao().hiveByQrToken("QR1")?.id)
        assertEquals("42", database.syncDao().meta("last_synced_at"))
        assertEquals(1, database.pendingInspectionDao().count())
    }
}
