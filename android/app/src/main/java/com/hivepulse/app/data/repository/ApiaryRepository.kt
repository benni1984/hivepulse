package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.OfflineCache
import com.hivepulse.app.data.local.isOffline
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class ApiaryRepository @Inject constructor(
    private val api: ApiService,
    private val cache: OfflineCache,
) {

    /** What the phone already has, to show while [list] is on its way (#866). */
    suspend fun cached(): List<ApiaryOut> = cache.apiaries().sortedBy { it.createdAt }

    /** From the local copy when it is current, so nothing waits for the network (#882). */
    suspend fun list(): List<ApiaryOut> = if (cache.isCurrent()) cached() else fetchList()

    /** Network first; the cached list is what keeps the app usable at the apiary. */
    private suspend fun fetchList(): List<ApiaryOut> = try {
        val response = api.listApiaries()
        cache.putApiaries(response.items)
        // Only a complete answer says what is gone.
        if (response.total <= response.items.size) cache.keepApiaries(response.items.map { it.id })
        response.items
    } catch (e: Throwable) {
        if (e.isOffline()) cache.apiaries().ifEmpty { throw e } else throw e
    }

    suspend fun get(id: String): ApiaryOut =
        (if (cache.isCurrent()) cache.apiary(id) else null) ?: fetch(id)

    private suspend fun fetch(id: String): ApiaryOut = try {
        api.getApiary(id).also { cache.putApiaries(listOf(it)) }
    } catch (e: Throwable) {
        if (e.isOffline()) cache.apiary(id) ?: throw e else throw e
    }

    suspend fun create(name: String, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Boolean = false): ApiaryOut =
        api.createApiary(ApiaryCreate(name, description, latitude, longitude, address, isPublic))
            .also { cache.putApiaries(listOf(it)) }

    suspend fun update(id: String, name: String, description: String?, latitude: Double?, longitude: Double?, address: String?, isPublic: Boolean = false): ApiaryOut =
        api.updateApiary(id, ApiaryCreate(name, description, latitude, longitude, address, isPublic))
            .also { cache.putApiaries(listOf(it)) }

    suspend fun delete(id: String) {
        val response = api.deleteApiary(id)
        if (!response.isSuccessful) {
            throw RuntimeException(if (response.code() == 409) "has_hives" else "delete_failed_${response.code()}")
        }
        cache.removeApiary(id)
    }

    suspend fun fieldDefinitions(apiaryId: String): List<FieldDefinitionOut> =
        if (cache.isCurrent()) cache.fieldDefinitions(apiaryId) else fetchFieldDefinitions(apiaryId)

    private suspend fun fetchFieldDefinitions(apiaryId: String): List<FieldDefinitionOut> = try {
        api.listApiaryFieldDefinitions(apiaryId).also { cache.putFieldDefinitions(apiaryId, it) }
    } catch (e: Throwable) {
        if (e.isOffline()) cache.fieldDefinitions(apiaryId) else throw e
    }

    suspend fun createFieldDefinition(apiaryId: String, body: FieldDefinitionCreate): FieldDefinitionOut =
        api.createApiaryFieldDefinition(apiaryId, body)
}
