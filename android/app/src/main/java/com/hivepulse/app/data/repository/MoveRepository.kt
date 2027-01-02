package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.HiveMoveOut
import com.hivepulse.app.data.api.isOwner
import com.hivepulse.app.data.api.MoveCreateRequest
import com.hivepulse.app.data.api.MoveResultOut
import com.hivepulse.app.data.api.withServerMessage
import com.hivepulse.app.data.local.OfflineCache
import com.hivepulse.app.data.local.isOffline
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Moving hives between apiaries, and the history of it.
 *
 * A move needs a connection: unlike an inspection it is not queued while offline. A refusal carries the
 * server's own message, which is already in the user's language. The history is read from the local
 * copy while it is current, and without a connection (#882).
 */
@Singleton
class MoveRepository @Inject constructor(
    private val api: ApiService,
    private val cache: OfflineCache,
) {

    suspend fun move(request: MoveCreateRequest): MoveResultOut =
        withServerMessage { api.moveHives(request) }.also { keep(it) }

    private suspend fun keep(result: MoveResultOut) {
        // The move counts even if the copy cannot be written; the next sync brings it.
        runCatching {
            cache.putMoves(result.moves)
            cache.putApiaries(listOf(result.apiary))
            result.moves.forEach { move ->
                cache.hive(move.hiveId)?.let { cache.putHive(it.copy(apiaryId = result.apiary.id)) }
            }
        }
    }

    suspend fun movesFor(hiveId: String): List<HiveMoveOut> {
        suspend fun local() = cache.moves().filter { it.hiveId == hiveId }.newestFirst()
        // A hive the copy does not know may be newer than the last sync: ask for it.
        if (cache.isCurrent() && cache.hive(hiveId) != null) return local()
        return try {
            withServerMessage { api.hiveMoves(hiveId) }.also { cache.putMoves(it) }
        } catch (e: Throwable) {
            if (e.isOffline() && cache.hasSynced()) local() else throw e
        }
    }

    suspend fun overview(from: String?, to: String?): List<HiveMoveOut> {
        if (cache.isCurrent()) return localOverview(from, to)
        return try {
            withServerMessage { api.movesOverview(from, to) }.also { cache.putMoves(it) }
        } catch (e: Throwable) {
            if (e.isOffline() && cache.hasSynced()) localOverview(from, to) else throw e
        }
    }

    /** As the server does it: the hives in the caller's own apiaries, not the shared ones. */
    private suspend fun localOverview(from: String?, to: String?): List<HiveMoveOut> {
        val own = cache.apiaries().filter { it.isOwner }.map { it.id }.toSet()
        val hives = cache.allHives().filter { it.apiaryId in own }.map { it.id }.toSet()
        return cache.moves()
            .filter { it.hiveId in hives }
            .filter { (from == null || it.movedOn >= from) && (to == null || it.movedOn <= to) }
            .newestFirst()
    }

    private fun List<HiveMoveOut>.newestFirst() =
        sortedWith(compareByDescending<HiveMoveOut> { it.movedOn }.thenByDescending { it.createdAt })
}
