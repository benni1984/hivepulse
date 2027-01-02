package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.OfflineCache
import com.hivepulse.app.data.local.isOffline
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class InspectionRepository @Inject constructor(
    private val api: ApiService,
    private val cache: OfflineCache,
    private val queue: OfflineInspectionQueue,
    private val changes: InspectionChanges,
) {

    /**
     * The list a beekeeper sees at the hive: what the server knows, plus what is still
     * waiting to be uploaded — an inspection recorded minutes ago must not disappear.
     */
    suspend fun list(hiveId: String, page: Int = 1): PaginatedResponse<InspectionOut> {
        val pending = if (page == 1) queue.pendingForHive(hiveId) else emptyList()
        // A hive the copy does not know may be newer than the last sync: ask for it.
        if (page == 1 && cache.isCurrent() && cache.hive(hiveId) != null) {
            val items = pending + changes.overlay(hiveId, cache.inspectionsForHive(hiveId))
            return PaginatedResponse(items = items, total = items.size, page = 1, pages = 1)
        }
        return try {
            val response = api.listInspections(hiveId, page)
            cache.putInspections(hiveId, response.items)
            val known = changes.overlay(hiveId, response.items)
            response.copy(
                items = pending + known,
                total = response.total + pending.size - (response.items.size - known.size),
            )
        } catch (e: Throwable) {
            if (!e.isOffline()) throw e
            val cached = cache.inspectionsForHive(hiveId)
            if (cached.isEmpty() && pending.isEmpty()) throw e
            val items = pending + changes.overlay(hiveId, cached)
            PaginatedResponse(items = items, total = items.size, page = 1, pages = 1)
        }
    }

    /** Never fails for a missing connection: the visit is queued and uploaded later. */
    suspend fun create(hiveId: String, request: InspectionCreateRequest): InspectionOut =
        queue.submit(hiveId, request)

    /** One inspection as the hive page shows it, for the form that edits it. */
    suspend fun find(hiveId: String, id: String): InspectionOut? =
        list(hiveId).items.firstOrNull { it.id == id }

    /** Without a connection the edit waits in the outbox (#898). */
    suspend fun update(id: String, request: InspectionCreateRequest): SavedChange =
        if (id.startsWith(PENDING_ID_PREFIX)) queue.edit(id.removePrefix(PENDING_ID_PREFIX), request)
        else changes.edit(id, request)
            ?: SavedChange(api.updateInspection(id, request), queued = false)
                .also { cache.putInspections(it.inspection.hiveId, listOf(it.inspection)) }

    /** True when the deletion waits for a connection. */
    suspend fun delete(id: String): Boolean {
        if (id.startsWith(PENDING_ID_PREFIX)) {
            queue.discard(id.removePrefix(PENDING_ID_PREFIX))
            return false
        }
        changes.delete(id)?.let { return it }
        api.deleteInspection(id)
        cache.removeInspection(id)
        return false
    }

    suspend fun listFieldDefinitions(): List<FieldDefinitionOut> =
        if (cache.isCurrent()) cache.fieldDefinitions(null) else fetchFieldDefinitions()

    private suspend fun fetchFieldDefinitions(): List<FieldDefinitionOut> = try {
        api.listFieldDefinitions().also { cache.putFieldDefinitions(null, it) }
    } catch (e: Throwable) {
        if (e.isOffline()) cache.fieldDefinitions(null) else throw e
    }
}
