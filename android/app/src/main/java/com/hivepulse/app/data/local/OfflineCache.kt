package com.hivepulse.app.data.local

import com.google.gson.Gson
import com.hivepulse.app.data.api.ApiaryOut
import com.hivepulse.app.data.api.FieldDefinitionOut
import com.hivepulse.app.data.api.HiveMoveOut
import com.hivepulse.app.data.api.HiveOut
import com.hivepulse.app.data.api.HomeSummaryOut
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.api.PlannedTreatmentOut
import com.hivepulse.app.data.repository.SyncRepository
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Reads and writes the local copies the repositories fall back to.
 *
 * Objects are stored as the JSON the API returned: the cache then needs no schema change
 * when a DTO gains a field, which matters because a schema change would have to migrate
 * the queued inspections living in the same database.
 */
@Singleton
class OfflineCache @Inject constructor(
    private val storage: OfflineStorage,
    private val gson: Gson,
    private val writes: WriteTracker,
) {
    private val dao get() = storage.db().cacheDao()

    private fun now() = System.currentTimeMillis()

    /**
     * True when the screens can read from here without asking the server: a sync filled the copy
     * once, and this phone has changed nothing since that the copy might not have (#882).
     */
    suspend fun isCurrent(): Boolean = writes.reflected() && dao.meta(SyncRepository.LAST_SYNCED) != null

    /** True once a sync filled the copy: what is missing from it then does not exist. */
    suspend fun hasSynced(): Boolean = dao.meta(SyncRepository.LAST_SYNCED) != null

    suspend fun allHives(): List<HiveOut> = dao.allHives().map { gson.fromJson(it.json, HiveOut::class.java) }

    suspend fun allInspections(): List<InspectionOut> =
        dao.allInspections().map { gson.fromJson(it.json, InspectionOut::class.java) }

    suspend fun treatments(): List<PlannedTreatmentOut> =
        dao.treatments().map { gson.fromJson(it.json, PlannedTreatmentOut::class.java) }

    suspend fun putTreatment(item: PlannedTreatmentOut) = dao.putTreatments(
        listOf(
            CachedTreatment(
                id = item.id,
                hiveId = item.target.id.takeIf { item.target.type == "hive" },
                apiaryId = item.target.id.takeIf { item.target.type == "apiary" },
                json = gson.toJson(item),
                cachedAt = now(),
            )
        )
    )

    suspend fun removeTreatment(id: String) = dao.removeTreatment(id)

    suspend fun moves(): List<HiveMoveOut> = dao.moves().map { gson.fromJson(it.json, HiveMoveOut::class.java) }

    suspend fun putMoves(items: List<HiveMoveOut>) =
        dao.putMoves(items.map { CachedMove(it.id, it.hiveId, gson.toJson(it), now()) })

    /** The last home summary the server gave: it knows things the copy does not, such as the settings. */
    suspend fun lastHome(): HomeSummaryOut? =
        dao.meta(LAST_HOME)?.let { gson.fromJson(it, HomeSummaryOut::class.java) }

    suspend fun putHome(home: HomeSummaryOut) = dao.setMeta(SyncMeta(LAST_HOME, gson.toJson(home)))

    suspend fun removeApiary(id: String) = dao.removeApiary(id)

    suspend fun removeHive(id: String) = dao.removeHive(id)

    suspend fun removeInspection(id: String) = dao.removeInspection(id)

    /** A printed sticker of this account that is on no hive yet. */
    suspend fun isFreeToken(token: String): Boolean = dao.freeTokens(token) > 0

    suspend fun putApiaries(items: List<ApiaryOut>) =
        dao.putApiaries(items.map { CachedApiary(it.id, gson.toJson(it), now()) })

    /** Drops the copies of apiaries the server no longer lists: deleted, or no longer shared. */
    suspend fun keepApiaries(ids: List<String>) = dao.keepApiaries(ids)

    suspend fun apiaries(): List<ApiaryOut> =
        dao.apiaries().map { gson.fromJson(it.json, ApiaryOut::class.java) }

    suspend fun apiary(id: String): ApiaryOut? =
        dao.apiary(id)?.let { gson.fromJson(it.json, ApiaryOut::class.java) }

    suspend fun putHives(apiaryId: String, items: List<HiveOut>) =
        dao.putHives(items.map { CachedHive(it.id, apiaryId, it.qrToken, gson.toJson(it), now()) })

    suspend fun putHive(hive: HiveOut) =
        dao.putHives(listOf(CachedHive(hive.id, hive.apiaryId, hive.qrToken, gson.toJson(hive), now())))

    suspend fun hiveByQrToken(token: String): HiveOut? =
        dao.hiveByQrToken(token)?.let { gson.fromJson(it.json, HiveOut::class.java) }

    suspend fun hivesForApiary(apiaryId: String): List<HiveOut> =
        dao.hivesForApiary(apiaryId).map { gson.fromJson(it.json, HiveOut::class.java) }

    suspend fun hive(id: String): HiveOut? =
        dao.hive(id)?.let { gson.fromJson(it.json, HiveOut::class.java) }

    suspend fun putInspections(hiveId: String, items: List<InspectionOut>) =
        dao.putInspections(items.map { CachedInspection(it.id, hiveId, it.date, gson.toJson(it), now()) })

    suspend fun inspectionsForHive(hiveId: String): List<InspectionOut> =
        dao.inspectionsForHive(hiveId).map { gson.fromJson(it.json, InspectionOut::class.java) }

    suspend fun putFieldDefinitions(apiaryId: String?, items: List<FieldDefinitionOut>) =
        dao.putFieldDefinitions(items.map { CachedFieldDefinition(it.id, apiaryId, gson.toJson(it), now()) })

    suspend fun fieldDefinitions(apiaryId: String?): List<FieldDefinitionOut> =
        dao.fieldDefinitions(apiaryId).map { gson.fromJson(it.json, FieldDefinitionOut::class.java) }

    private companion object {
        const val LAST_HOME = "last_home"
    }
}

/**
 * True for the failures that mean "no usable connection right now" — those are the ones
 * worth answering from the cache or queueing. An HTTP 404 or 401 is a real answer from
 * the server and must keep surfacing as an error.
 */
fun Throwable.isOffline(): Boolean =
    this is IOException || cause is IOException
