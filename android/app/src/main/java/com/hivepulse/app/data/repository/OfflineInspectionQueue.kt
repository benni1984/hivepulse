package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.InspectionCreateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.local.CachedInspection
import com.hivepulse.app.data.local.PendingInspection
import com.hivepulse.app.data.local.PendingInspectionDao
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.local.isOffline
import kotlinx.coroutines.CancellationException
import retrofit2.HttpException
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap
import javax.inject.Inject
import javax.inject.Singleton

/** Prefix of the id a queued inspection carries until the server assigns a real one. */
const val PENDING_ID_PREFIX = "pending:"

fun InspectionOut.isPending(): Boolean = id.startsWith(PENDING_ID_PREFIX)

private fun Throwable.httpCode(): Int? = (this as? HttpException)?.code()

/** How a queued entry remembers that the server said no, in [PendingInspection.lastError]. */
private const val REFUSED_PREFIX = "refused:"

/** An entry the server does not accept as it is; the person decides what happens to it. */
data class RefusedInspection(
    val clientId: String,
    val hiveId: String,
    /** The server's HTTP status: 403 no write access, 404 the hive is gone, otherwise the entry itself. */
    val status: Int,
    val inspection: InspectionOut,
    val kind: ChangeKind = ChangeKind.NEW,
)

enum class ChangeKind { NEW, EDIT, DELETE }

/**
 * A real "no" from the server: sending the same thing again will not change the answer. An
 * expired session (401), a timeout (408), a rate limit (429) and every 5xx pass with time.
 */
internal fun Throwable.isRefusal(): Boolean =
    httpCode().let { it != null && it in 400..499 && it != 401 && it != 408 && it != 429 }

/**
 * Inspections recorded at the apiary without a connection.
 *
 * The queue is the reason an inspection is never lost: the entry is written before any
 * network attempt, carries a client_id so a retry cannot duplicate the visit on the
 * server, and is only removed once the server confirmed it. The one exception is a refusal of
 * the first attempt, which the person still looking at the form is told about.
 */
@Singleton
class OfflineInspectionQueue @Inject constructor(
    private val api: ApiService,
    private val storage: OfflineStorage,
    private val gson: Gson,
    private val changes: InspectionChanges,
) {
    private val dao get() = storage.db().pendingInspectionDao()

    /** Server ids of what went up while the app runs: a form or a list may still hold the old one. */
    private val uploaded = ConcurrentHashMap<String, String>()


    /** New inspections, edits and deletions alike: one outbox to the person waiting for it. */
    suspend fun count(): Int = dao.count() + changes.count()

    suspend fun pendingForHive(hiveId: String): List<InspectionOut> =
        dao.forHive(hiveId).filterNot { it.deleted }.map { it.asInspection() }

    /** Everything that waits, for any hive. */
    suspend fun allPending(): List<InspectionOut> = dao.all().filterNot { it.deleted }.map { it.asInspection() }

    suspend fun refused(): List<RefusedInspection> = dao.all().mapNotNull { entry ->
        val status = entry.lastError?.removePrefix(REFUSED_PREFIX)
            ?.takeIf { entry.lastError.startsWith(REFUSED_PREFIX) }?.toIntOrNull()
        status?.let { RefusedInspection(entry.clientId, entry.hiveId, it, entry.asInspection()) }
    } + changes.refused()

    /** Sends one entry again. True once the server has it; otherwise it stays where it is. */
    suspend fun retry(clientId: String): Boolean {
        if (clientId.startsWith(InspectionChanges.CHANGE_PREFIX)) {
            return changes.retry(clientId.removePrefix(InspectionChanges.CHANGE_PREFIX))
        }
        val dao = dao
        val entry = dao.all().firstOrNull { it.clientId == clientId } ?: return true
        return try {
            send(dao, entry)
            true
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            remember(dao, entry, e)
            false
        }
    }

    /** Changes a visit that still waits, and tries to send it. */
    suspend fun edit(clientId: String, request: InspectionCreateRequest): SavedChange {
        val dao = dao
        val entry = dao.find(clientId) ?: run {
            // It went up while the form was open: the change goes to the stored one.
            val id = checkNotNull(uploaded[clientId]) { "inspection is no longer waiting" }
            return checkNotNull(changes.edit(id, request)) { "inspection $id is not on this phone" }
        }
        val changed = entry.copy(
            requestJson = gson.toJson(request.copy(clientId = clientId)),
            lastError = null,
            edited = true,
        )
        dao.put(changed)
        retry(clientId)
        val left = dao.find(clientId)
        return SavedChange((left ?: changed).asInspection(), queued = left != null)
    }

    /** Only ever on the person's own word: the entry is nowhere else. */
    suspend fun discard(clientId: String) {
        if (clientId.startsWith(InspectionChanges.CHANGE_PREFIX)) {
            changes.discard(clientId.removePrefix(InspectionChanges.CHANGE_PREFIX))
            return
        }
        val dao = dao
        val entry = dao.find(clientId)
        when {
            entry == null -> uploaded[clientId]?.let { changes.delete(it) }
            // The server said no to it, so there is no copy anywhere else.
            entry.lastError?.startsWith(REFUSED_PREFIX) == true -> dao.delete(clientId)
            else -> {
                // An attempt whose answer got lost may have stored it: ask again, then delete.
                dao.put(entry.copy(deleted = true))
                retry(clientId)
            }
        }
    }

    private suspend fun send(dao: PendingInspectionDao, entry: PendingInspection) {
        val request = gson.fromJson(entry.requestJson, InspectionCreateRequest::class.java)
        val saved = api.createInspection(entry.hiveId, request)
        keep(saved)
        uploaded[entry.clientId] = saved.id
        val now = dao.find(entry.clientId)
        dao.delete(entry.clientId)
        // Changed or deleted since, or an earlier attempt had stored an older text: follow up.
        runCatching {
            when {
                now?.deleted == true -> changes.delete(saved.id)
                now?.edited == true ->
                    changes.edit(saved.id, gson.fromJson(now.requestJson, InspectionCreateRequest::class.java))
                else -> Unit
            }
        }
    }

    private suspend fun remember(dao: PendingInspectionDao, entry: PendingInspection, e: Throwable) {
        when {
            // Deleted by the person and not accepted by the server: gone on both sides.
            e.isRefusal() && dao.find(entry.clientId)?.deleted == true -> dao.delete(entry.clientId)
            e.isRefusal() -> dao.recordFailure(entry.clientId, REFUSED_PREFIX + e.httpCode())
            // A lost connection says nothing about the entry: what the server said before stands.
            entry.lastError?.startsWith(REFUSED_PREFIX) == true -> Unit
            else -> dao.recordFailure(entry.clientId, e.message)
        }
    }

    /** Stores the entry, then tries once. Returns the server's inspection or the queued one. */
    suspend fun submit(hiveId: String, request: InspectionCreateRequest): InspectionOut {
        val withId = request.copy(clientId = request.clientId ?: UUID.randomUUID().toString())
        val entry = PendingInspection(
            clientId = withId.clientId!!,
            hiveId = hiveId,
            requestJson = gson.toJson(withId),
            createdAt = System.currentTimeMillis(),
        )
        // The account may change while the request is out; the entry stays where it was written.
        val dao = dao
        dao.put(entry)
        return try {
            val saved = api.createInspection(hiveId, withId)
            keep(saved)
            dao.delete(entry.clientId)
            saved
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            if (e.isRefusal()) {
                // Validation, a deleted hive, no write access: the form is still open and keeps
                // what was typed, so say so there instead of queueing what cannot be sent.
                dao.delete(entry.clientId)
                throw e
            }
            entry.asInspection()
        }
    }

    /**
     * Sends everything that is waiting. Returns how many are worth another try, so the worker
     * can ask to be retried.
     *
     * Nothing is removed without the server's confirmation. An entry it refuses stays where it
     * is (it goes again with the next upload, in case access came back) and the ones behind it
     * still go; it is not counted, or the worker would retry for it for ever.
     */
    suspend fun flush(): Int {
        val owner = storage.ownerId
        val dao = dao
        var refused = 0
        for (entry in dao.all()) {
            // Somebody else signed in meanwhile: nothing of this account goes out under theirs.
            if (storage.ownerId != owner) break
            try {
                send(dao, entry)
            } catch (e: Throwable) {
                if (e is CancellationException) throw e
                remember(dao, entry, e)
                if (e.isRefusal()) {
                    refused++
                    continue
                }
                // No connection, no session, too many requests: the rest will not fare better.
                if (e.isOffline() || e.httpCode() == 401 || e.httpCode() == 429) break
            }
        }
        val waiting = (dao.count() - refused).coerceAtLeast(0)
        // After the new ones: an edit never depends on them, and they are what was lost before.
        return waiting + if (storage.ownerId == owner) changes.flush() else 0
    }

    /** So that an uploaded visit does not vanish from the list until the next sync. */
    private suspend fun keep(saved: InspectionOut) {
        // The upload counts even if the copy cannot be written; the next sync brings the row.
        runCatching {
            storage.db().cacheDao().putInspections(
                listOf(
                    CachedInspection(saved.id, saved.hiveId, saved.date, gson.toJson(saved), System.currentTimeMillis())
                )
            )
        }
    }

    private fun PendingInspection.asInspection(): InspectionOut {
        val request = gson.fromJson(requestJson, InspectionCreateRequest::class.java)
        return InspectionOut(
            id = PENDING_ID_PREFIX + clientId,
            hiveId = hiveId,
            date = request.date,
            queenSeen = request.queenSeen,
            queenColor = request.queenColor,
            broodFrames = request.broodFrames,
            honeyFrames = request.honeyFrames,
            mood = request.mood,
            populationStrength = request.populationStrength,
            varroaLevel = request.varroaLevel,
            varroaCount = null,
            swarmCellsSeen = request.swarmCellsSeen,
            treatmentApplied = request.treatmentApplied,
            feedingDone = request.feedingDone,
            feedingType = request.feedingType,
            weightKg = request.weightKg,
            notes = request.notes,
            customFields = request.customFields,
            clientId = clientId,
            createdAt = java.time.Instant.ofEpochMilli(createdAt).toString(),
        )
    }
}
