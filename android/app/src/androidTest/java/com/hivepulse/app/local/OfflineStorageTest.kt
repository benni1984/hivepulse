package com.hivepulse.app.local

import androidx.room.testing.MigrationTestHelper
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.hivepulse.app.data.local.OfflineDatabase
import com.hivepulse.app.data.local.OfflineOwner
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.local.PendingInspection
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * A queued inspection exists nowhere but in this database, so neither an update of the app nor
 * another account signing in may cost it (#882).
 */
@RunWith(AndroidJUnit4::class)
class OfflineStorageTest {

    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val owner = OfflineOwner(context)
    private var previousOwner: String? = null

    @get:Rule
    val helper = MigrationTestHelper(InstrumentationRegistry.getInstrumentation(), OfflineDatabase::class.java)

    private val names = listOf(
        OfflineStorage.SHARED_FILE, OfflineStorage.fileName("test-a"), OfflineStorage.fileName("test-b"),
        "migration-test.db",
    )

    @Before
    fun setUp() {
        previousOwner = owner.userId
        owner.userId = null
        names.forEach { context.deleteDatabase(it) }
    }

    @After
    fun tearDown() {
        names.forEach { context.deleteDatabase(it) }
        owner.userId = previousOwner
    }

    /** The database as the released app left it, with one inspection waiting. */
    private fun versionOne(name: String) {
        helper.createDatabase(name, 1).use {
            it.execSQL(
                "INSERT INTO pending_inspections (clientId, hiveId, requestJson, createdAt, attempts) " +
                    "VALUES ('c1', 'h1', '{}', 1, 0)"
            )
        }
    }

    @Test
    fun theMigrationKeepsTheQueuedInspection() {
        versionOne("migration-test.db")

        helper.runMigrationsAndValidate("migration-test.db", 3, true, OfflineDatabase.MIGRATION_1_2, OfflineDatabase.MIGRATION_2_3).use { db ->
            db.query("SELECT clientId FROM pending_inspections").use {
                it.moveToFirst()
                assertEquals("c1", it.getString(0))
            }
        }
    }

    private fun queued(storage: OfflineStorage) = runBlocking {
        storage.db().pendingInspectionDao().all().map { it.clientId }
    }

    @Test
    fun theSharedDatabaseGoesToTheAccountThatFilledItEvenIfAnotherSignsIn() {
        versionOne(OfflineStorage.SHARED_FILE)
        owner.userId = "test-a"
        val storage = OfflineStorage(context, owner)

        storage.switchTo("test-b")

        assertEquals(emptyList<String>(), queued(storage))
        assertFalse(context.getDatabasePath(OfflineStorage.SHARED_FILE).exists())
        storage.switchTo("test-a")
        assertEquals(listOf("c1"), queued(storage))
    }

    @Test
    fun dataFromBeforeAnyOwnerWasRecordedBelongsToWhoeverSignsIn() {
        versionOne(OfflineStorage.SHARED_FILE)
        val storage = OfflineStorage(context, owner)

        storage.switchTo("test-a")

        assertEquals(listOf("c1"), queued(storage))
    }

    @Test
    fun deletingRemovesOnlyTheSignedInAccount() {
        val storage = OfflineStorage(context, owner)
        listOf("test-a", "test-b").forEach {
            storage.switchTo(it)
            runBlocking { storage.db().pendingInspectionDao().put(PendingInspection(it, "h1", "{}", 1)) }
        }

        storage.delete()

        assertEquals(emptyList<String>(), queued(storage))
        storage.switchTo("test-a")
        assertEquals(listOf("test-a"), queued(storage))
    }
}
