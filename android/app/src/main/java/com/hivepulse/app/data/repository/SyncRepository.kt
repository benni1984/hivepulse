package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.SyncSnapshot
import com.hivepulse.app.data.local.*
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import javax.inject.Inject
import javax.inject.Singleton

/** Everything the server has for this account, read page by page. */
class LocalCopy(
    val apiaries: List<CachedApiary>,
    val hives: List<CachedHive>,
    val inspections: List<CachedInspection>,
    val treatments: List<CachedTreatment>,
    val fieldDefinitions: List<CachedFieldDefinition>,
    val moves: List<CachedMove>,
    val qrTokens: List<CachedQrToken>,
)

/**
 * Keeps the local database equal to the server (`GET /sync/snapshot`, #882). What the server no
 * longer lists was deleted or is no longer shared, so it goes here too. What has not been uploaded
 * lives in its own table and is never touched.
 */
@Singleton
class SyncRepository @Inject constructor(
    private val api: ApiService,
    private val storage: OfflineStorage,
    private val writes: WriteTracker,
    private val tokenStore: TokenStore,
    private val gson: Gson,
) {
    private val mutex = Mutex()

    private val _revision = MutableStateFlow(0)

    /** Counts up each time the local copy was replaced, for screens that show it. */
    val revision: StateFlow<Int> = _revision.asStateFlow()

    /** When the local copy was last replaced, in epoch milliseconds. */
    suspend fun lastSyncedAt(): Long? = storage.db().syncDao().meta(LAST_SYNCED)?.toLongOrNull()

    /** [sync], unless the copy is younger than [maxAgeMillis]. */
    suspend fun syncIfStale(maxAgeMillis: Long = MAX_AGE_MILLIS): Boolean {
        // Signed out there is nothing to ask for, and no database to open for it.
        if (tokenStore.accessToken == null) return false
        val last = lastSyncedAt()
        if (writes.reflected() && last != null &&
            System.currentTimeMillis() - last in 0 until maxAgeMillis
        ) return false
        return sync()
    }

    /**
     * True when the local copy was replaced. It never fails loudly: a sync that does not work
     * leaves the copy as it was, and the screens say for themselves what they could not load.
     */
    suspend fun sync(): Boolean = mutex.withLock {
        if (tokenStore.accessToken == null) return false
        try {
            repeat(ATTEMPTS) {
                // The account may change while the pages come in; nothing of one goes to another.
                val database = storage.db()
                val mark = writes.mark()
                val copy = read() ?: return false
                if (!writes.quietSince(mark)) return@repeat
                if (!storage.isCurrent(database)) return false
                database.syncDao().replace(
                    copy, SyncMeta(LAST_SYNCED, System.currentTimeMillis().toString())
                )
                writes.synced(mark)
                _revision.value++
                return true
            }
            false
        } catch (e: CancellationException) {
            throw e
        } catch (e: Throwable) {
            false
        }
    }

    private suspend fun read(): LocalCopy? {
        val pages = mutableListOf<SyncSnapshot>()
        var cursor: String? = null
        do {
            // A server that never stops handing out pages must not keep the phone reading for ever.
            if (pages.size >= MAX_PAGES) return null
            val page = api.syncSnapshot(cursor)
            pages += page
            cursor = page.nextCursor?.takeIf { it.isNotEmpty() }
        } while (cursor != null)
        return localCopy(pages, gson, System.currentTimeMillis())
    }

    companion object {
        const val LAST_SYNCED = "last_synced_at"
        const val MAX_AGE_MILLIS = 5 * 60 * 1000L
        private const val ATTEMPTS = 3
        private const val MAX_PAGES = 1000
    }
}

/** The pages of a snapshot as rows of the local database. */
fun localCopy(pages: List<SyncSnapshot>, gson: Gson, now: Long) = LocalCopy(
    apiaries = pages.flatMap { it.apiaries }.map { CachedApiary(it.id, gson.toJson(it), now) },
    hives = pages.flatMap { it.hives }
        .map { CachedHive(it.id, it.apiaryId, it.qrToken, gson.toJson(it), now) },
    inspections = pages.flatMap { it.inspections }
        .map { CachedInspection(it.id, it.hiveId, it.date, gson.toJson(it), now) },
    treatments = pages.flatMap { it.treatments }.map {
        CachedTreatment(
            id = it.id,
            hiveId = it.target.id.takeIf { _ -> it.target.type == "hive" },
            apiaryId = it.target.id.takeIf { _ -> it.target.type == "apiary" },
            json = gson.toJson(it),
            cachedAt = now,
        )
    },
    fieldDefinitions = pages.flatMap { it.fieldDefinitions }
        .map { CachedFieldDefinition(it.id, it.apiaryId, gson.toJson(it), now) },
    moves = pages.flatMap { it.moves }.map { CachedMove(it.id, it.hiveId, gson.toJson(it), now) },
    qrTokens = pages.flatMap { it.qrTokens }.map { CachedQrToken(it) },
)
