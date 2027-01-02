package com.hivepulse.app.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Transaction
import com.hivepulse.app.data.repository.LocalCopy

@Dao
interface CacheDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun putApiaries(items: List<CachedApiary>)

    @Query("DELETE FROM cached_apiaries WHERE id NOT IN (:ids)")
    suspend fun keepApiaries(ids: List<String>)

    @Query("SELECT * FROM cached_apiaries ORDER BY id")
    suspend fun apiaries(): List<CachedApiary>

    @Query("SELECT * FROM cached_apiaries WHERE id = :id")
    suspend fun apiary(id: String): CachedApiary?

    @Query("DELETE FROM cached_apiaries WHERE id = :id")
    suspend fun removeApiary(id: String)

    @Query("DELETE FROM cached_hives WHERE id = :id")
    suspend fun removeHive(id: String)

    @Query("DELETE FROM cached_inspections WHERE id = :id")
    suspend fun removeInspection(id: String)

    @Query("SELECT * FROM cached_hives")
    suspend fun allHives(): List<CachedHive>

    @Query("SELECT * FROM cached_inspections")
    suspend fun allInspections(): List<CachedInspection>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun putTreatments(items: List<CachedTreatment>)

    @Query("SELECT * FROM cached_treatments")
    suspend fun treatments(): List<CachedTreatment>

    @Query("DELETE FROM cached_treatments WHERE id = :id")
    suspend fun removeTreatment(id: String)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun putMoves(items: List<CachedMove>)

    @Query("SELECT * FROM cached_moves")
    suspend fun moves(): List<CachedMove>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun setMeta(item: SyncMeta)

    @Query("SELECT COUNT(*) FROM cached_qr_tokens WHERE token = :token")
    suspend fun freeTokens(token: String): Int

    @Query("SELECT value FROM sync_meta WHERE `key` = :key")
    suspend fun meta(key: String): String?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun putHives(items: List<CachedHive>)

    @Query("SELECT * FROM cached_hives WHERE apiaryId = :apiaryId ORDER BY id")
    suspend fun hivesForApiary(apiaryId: String): List<CachedHive>

    @Query("SELECT * FROM cached_hives WHERE id = :id")
    suspend fun hive(id: String): CachedHive?

    @Query("SELECT * FROM cached_hives WHERE qrToken = :token")
    suspend fun hiveByQrToken(token: String): CachedHive?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun putInspections(items: List<CachedInspection>)

    @Query("SELECT * FROM cached_inspections WHERE hiveId = :hiveId ORDER BY date DESC")
    suspend fun inspectionsForHive(hiveId: String): List<CachedInspection>

    @Query("SELECT * FROM cached_inspections WHERE id = :id")
    suspend fun inspection(id: String): CachedInspection?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun putFieldDefinitions(items: List<CachedFieldDefinition>)

    @Query("SELECT * FROM cached_field_definitions WHERE apiaryId IS :apiaryId ORDER BY id")
    suspend fun fieldDefinitions(apiaryId: String?): List<CachedFieldDefinition>

}

@Dao
interface PendingInspectionDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun put(item: PendingInspection)

    @Query("SELECT * FROM pending_inspections ORDER BY createdAt")
    suspend fun all(): List<PendingInspection>

    @Query("SELECT * FROM pending_inspections WHERE hiveId = :hiveId ORDER BY createdAt")
    suspend fun forHive(hiveId: String): List<PendingInspection>

    @Query("SELECT * FROM pending_inspections WHERE clientId = :clientId")
    suspend fun find(clientId: String): PendingInspection?

    @Query("SELECT COUNT(*) FROM pending_inspections")
    suspend fun count(): Int

    @Query("DELETE FROM pending_inspections WHERE clientId = :clientId")
    suspend fun delete(clientId: String)

    @Query("UPDATE pending_inspections SET attempts = attempts + 1, lastError = :error WHERE clientId = :clientId")
    suspend fun recordFailure(clientId: String, error: String?)
}

@Dao
interface PendingChangeDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun put(item: PendingChange)

    @Query("SELECT * FROM pending_changes ORDER BY createdAt")
    suspend fun all(): List<PendingChange>

    @Query("SELECT * FROM pending_changes WHERE hiveId = :hiveId")
    suspend fun forHive(hiveId: String): List<PendingChange>

    @Query("SELECT * FROM pending_changes WHERE inspectionId = :id")
    suspend fun find(id: String): PendingChange?

    @Query("DELETE FROM pending_changes WHERE inspectionId = :id")
    suspend fun delete(id: String)
}

/** Replaces the copy of the server's data as a whole. The queue is not among these tables. */
@Dao
interface SyncDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertApiaries(items: List<CachedApiary>)

    @Query("DELETE FROM cached_apiaries")
    suspend fun clearApiaries()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertHives(items: List<CachedHive>)

    @Query("DELETE FROM cached_hives")
    suspend fun clearHives()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertInspections(items: List<CachedInspection>)

    @Query("DELETE FROM cached_inspections")
    suspend fun clearInspections()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTreatments(items: List<CachedTreatment>)

    @Query("DELETE FROM cached_treatments")
    suspend fun clearTreatments()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertFieldDefinitions(items: List<CachedFieldDefinition>)

    @Query("DELETE FROM cached_field_definitions")
    suspend fun clearFieldDefinitions()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertMoves(items: List<CachedMove>)

    @Query("DELETE FROM cached_moves")
    suspend fun clearMoves()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertQrTokens(items: List<CachedQrToken>)

    @Query("DELETE FROM cached_qr_tokens")
    suspend fun clearQrTokens()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun setMeta(item: SyncMeta)

    @Query("SELECT value FROM sync_meta WHERE `key` = :key")
    suspend fun meta(key: String): String?

    @Transaction
    suspend fun replace(copy: LocalCopy, synced: SyncMeta) {
        clearApiaries()
        insertApiaries(copy.apiaries)
        clearHives()
        insertHives(copy.hives)
        clearInspections()
        insertInspections(copy.inspections)
        clearTreatments()
        insertTreatments(copy.treatments)
        clearFieldDefinitions()
        insertFieldDefinitions(copy.fieldDefinitions)
        clearMoves()
        insertMoves(copy.moves)
        clearQrTokens()
        insertQrTokens(copy.qrTokens)
        setMeta(synced)
    }
}
