package com.hivepulse.app.data.local

import androidx.room.Entity
import androidx.room.PrimaryKey

/**
 * Local copies of what a beekeeper needs at the apiary, where there is often no signal:
 * the apiaries, their hives, the inspections already recorded and the custom field
 * definitions the inspection form renders.
 *
 * The server stays the source of truth — every successful request refreshes these rows,
 * and they are only read when the request fails.
 */
@Entity(tableName = "cached_apiaries")
data class CachedApiary(
    @PrimaryKey val id: String,
    val json: String,
    val cachedAt: Long,
)

@Entity(tableName = "cached_hives")
data class CachedHive(
    @PrimaryKey val id: String,
    val apiaryId: String,
    /** Lets a scanned QR code find its hive while offline. */
    val qrToken: String,
    val json: String,
    val cachedAt: Long,
)

@Entity(tableName = "cached_inspections")
data class CachedInspection(
    @PrimaryKey val id: String,
    val hiveId: String,
    val date: String,
    val json: String,
    val cachedAt: Long,
)

@Entity(tableName = "cached_field_definitions")
data class CachedFieldDefinition(
    @PrimaryKey val id: String,
    /** null for the user-wide definitions, otherwise the apiary they belong to. */
    val apiaryId: String?,
    val json: String,
    val cachedAt: Long,
)

/**
 * An inspection recorded without a connection. [clientId] goes to the server with every
 * attempt, so a retry after a timeout returns the stored inspection instead of creating
 * a second one.
 */
@Entity(tableName = "pending_inspections")
data class PendingInspection(
    @PrimaryKey val clientId: String,
    val hiveId: String,
    val requestJson: String,
    val createdAt: Long,
    val attempts: Int = 0,
    val lastError: String? = null,
    /** Changed after it was queued: an earlier attempt may have stored the older text. */
    @androidx.room.ColumnInfo(defaultValue = "0") val edited: Boolean = false,
    /** Deleted by the person. Kept until the server has no copy of it either. */
    @androidx.room.ColumnInfo(defaultValue = "0") val deleted: Boolean = false,
)

/**
 * An edit or a deletion of an inspection the server already has, not yet confirmed (#898).
 * [baseJson] is the inspection as the person saw it, [changesJson] the fields they changed.
 */
@Entity(tableName = "pending_changes")
data class PendingChange(
    @PrimaryKey val inspectionId: String,
    val hiveId: String,
    val deleted: Boolean,
    val baseJson: String,
    val changesJson: String,
    val createdAt: Long,
    val refusedStatus: Int? = null,
)

/** A planned treatment, of a hive or of an apiary. */
@Entity(tableName = "cached_treatments")
data class CachedTreatment(
    @PrimaryKey val id: String,
    val hiveId: String?,
    val apiaryId: String?,
    val json: String,
    val cachedAt: Long,
)

@Entity(tableName = "cached_moves")
data class CachedMove(
    @PrimaryKey val id: String,
    val hiveId: String,
    val json: String,
    val cachedAt: Long,
)

/** A printed sticker code of this account that is on no hive yet. */
@Entity(tableName = "cached_qr_tokens")
data class CachedQrToken(
    @PrimaryKey val token: String,
)

/** What is known about the local copy itself, such as when it was last synced. */
@Entity(tableName = "sync_meta")
data class SyncMeta(
    @PrimaryKey val key: String,
    val value: String,
)
