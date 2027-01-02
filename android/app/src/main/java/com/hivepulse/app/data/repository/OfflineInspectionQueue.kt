package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.InspectionCreateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.local.CachedInspection
import com.hivepulse.app.data.local.PendingInspection
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.local.isOffline
import kotlinx.coroutines.CancellationException
import retrofit2.HttpException
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

/** Prefix of the id a queued inspection carries until the server assigns a real one. */
const val PENDING_ID_PREFIX = "pending:"

fun InspectionOut.isPending(): Boolean = id.startsWith(PENDING_ID_PREFIX)

private fun Throwable.httpCode(): Int? = (this as? HttpException)?.code()

/**
 * A real "no" from the server: sending the same thing again will not change the answer. An
 * expired session (401), a timeout (408), a rate limit (429) and every 5xx pass with time.
 */
private fun Throwable.isRefusal(): Boolean =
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
) {
    private val dao get() = storage.db().pendingInspectionDao()

    suspend fun count(): Int = dao.count()

    suspend fun pendingForHive(hiveId: String): List<InspectionOut> =
        dao.forHive(hiveId).map { it.asInspection() }

    /** Everything that waits, for any hive. */
    suspend fun allPending(): List<InspectionOut> = dao.all().map { it.asInspection() }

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
                val request = gson.fromJson(entry.requestJson, InspectionCreateRequest::class.java)
                keep(api.createInspection(entry.hiveId, request))
                dao.delete(entry.clientId)
            } catch (e: Throwable) {
                if (e is CancellationException) throw e
                dao.recordFailure(entry.clientId, e.message)
                if (e.isRefusal()) {
                    refused++
                    continue
                }
                // No connection, no session, too many requests: the rest will not fare better.
                if (e.isOffline() || e.httpCode() == 401 || e.httpCode() == 429) break
            }
        }
        return (dao.count() - refused).coerceAtLeast(0)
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
