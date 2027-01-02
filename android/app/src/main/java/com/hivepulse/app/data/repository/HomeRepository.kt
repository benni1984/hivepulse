package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.HomeSummaryOut
import com.hivepulse.app.data.api.PlannedTreatmentOut
import com.hivepulse.app.data.api.SubscriptionOut
import com.hivepulse.app.data.api.TreatmentCreateRequest
import com.hivepulse.app.data.api.withServerMessage
import com.hivepulse.app.data.local.OfflineCache
import com.hivepulse.app.data.local.isOffline
import retrofit2.Response
import java.time.LocalDate
import javax.inject.Inject
import javax.inject.Singleton

/**
 * What is to be done and what is coming up. The server's answer wins; without a connection the
 * summary is worked out from the local copy (#882).
 */
@Singleton
class HomeRepository @Inject constructor(
    private val api: ApiService,
    private val cache: OfflineCache,
    private val queue: OfflineInspectionQueue,
) {
    suspend fun home(): HomeSummaryOut = try {
        withServerMessage { api.home() }.also { runCatching { cache.putHome(it) } }
    } catch (e: Throwable) {
        if (e.isOffline()) local() ?: throw e else throw e
    }

    /** Null until a sync filled the copy. */
    suspend fun local(today: LocalDate = LocalDate.now()): HomeSummaryOut? {
        if (!cache.hasSynced()) return null
        return homeFromCopy(
            apiaries = cache.apiaries(),
            hives = cache.allHives(),
            // A visit still waiting for upload was made all the same.
            inspections = cache.allInspections() + queue.allPending(),
            treatments = cache.treatments(),
            last = cache.lastHome(),
            today = today,
        )
    }
}

/** What the account is entitled to. Read in Settings so the delete dialog can name the right
 *  place to cancel (#494). */
@Singleton
class SubscriptionRepository @Inject constructor(private val api: ApiService) {
    suspend fun mine(): SubscriptionOut = withServerMessage { api.mySubscription() }

    /** After a purchase or a restore, so the unlock does not wait for the webhook (#17). */
    suspend fun sync(): SubscriptionOut = withServerMessage { api.syncSubscription() }
}

/**
 * The treatments planned for a hive or an apiary. A refusal carries the server's own message.
 * They are read from the local copy while it is current, and without a connection (#882).
 */
@Singleton
class TreatmentRepository @Inject constructor(
    private val api: ApiService,
    private val cache: OfflineCache,
) {

    suspend fun open(hiveId: String? = null, apiaryId: String? = null): List<PlannedTreatmentOut> =
        read("open", hiveId, apiaryId)

    suspend fun done(hiveId: String? = null, apiaryId: String? = null): List<PlannedTreatmentOut> =
        read("done", hiveId, apiaryId)

    private suspend fun read(status: String, hiveId: String?, apiaryId: String?): List<PlannedTreatmentOut> {
        if (cache.isCurrent()) return local(status, hiveId, apiaryId)
        return try {
            withServerMessage { api.treatments(status, hiveId, apiaryId) }
                .onEach { cache.putTreatment(it) }
        } catch (e: Throwable) {
            if (e.isOffline() && cache.hasSynced()) local(status, hiveId, apiaryId) else throw e
        }
    }

    private suspend fun local(status: String, hiveId: String?, apiaryId: String?): List<PlannedTreatmentOut> {
        val today = LocalDate.now().toString()
        val mine = cache.treatments().filter {
            (hiveId == null || (it.target.type == "hive" && it.target.id == hiveId)) &&
                (apiaryId == null || (it.target.type == "apiary" && it.target.id == apiaryId))
        }
        return if (status == "open") {
            mine.filter { it.doneOn == null }
                .sortedWith(compareBy<PlannedTreatmentOut> { it.dueOn }.thenBy { it.createdAt.orEmpty() })
                // Overdue is a matter of today, not of the day the copy was taken.
                .map { it.copy(overdue = it.dueOn < today) }
        } else {
            mine.filter { it.doneOn != null }
                .sortedWith(
                    compareByDescending<PlannedTreatmentOut> { it.doneOn }.thenByDescending { it.createdAt.orEmpty() }
                )
                .map { it.copy(overdue = false) }
        }
    }

    suspend fun create(request: TreatmentCreateRequest): PlannedTreatmentOut =
        withServerMessage { api.createTreatment(request) }.also { cache.putTreatment(it) }

    /** Marking something done sends the phone's day. Left out, the server falls back to its UTC day,
     *  which from about 22:00 in Europe is yesterday — the treatment would be filed a day early (#443). */
    suspend fun markDone(id: String): PlannedTreatmentOut =
        withServerMessage { api.markTreatmentDone(id, mapOf("done_on" to LocalDate.now().toString())) }
            .also { cache.putTreatment(it) }

    suspend fun reopen(id: String): PlannedTreatmentOut =
        withServerMessage { api.reopenTreatment(id) }.also { cache.putTreatment(it) }

    suspend fun delete(id: String) {
        val response: Response<Unit> = withServerMessage { api.deleteTreatment(id) }
        if (!response.isSuccessful) throw RuntimeException("HTTP ${response.code()}")
        cache.removeTreatment(id)
    }
}
