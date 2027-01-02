package com.hivepulse.app.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase

@Database(
    entities = [
        CachedApiary::class,
        CachedHive::class,
        CachedInspection::class,
        CachedFieldDefinition::class,
        PendingInspection::class,
        CachedTreatment::class,
        CachedMove::class,
        CachedQrToken::class,
        SyncMeta::class,
        PendingChange::class,
    ],
    version = 3,
    exportSchema = true,
)
abstract class OfflineDatabase : RoomDatabase() {
    abstract fun cacheDao(): CacheDao
    abstract fun pendingInspectionDao(): PendingInspectionDao
    abstract fun syncDao(): SyncDao
    abstract fun pendingChangeDao(): PendingChangeDao

    companion object {
        /**
         * The cache can always be refetched; a queued inspection cannot, so every schema change
         * gets a migration and there is no destructive fallback.
         */
        val MIGRATION_1_2 = object : Migration(1, 2) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL(
                    "CREATE TABLE IF NOT EXISTS `cached_treatments` (`id` TEXT NOT NULL, `hiveId` TEXT, " +
                        "`apiaryId` TEXT, `json` TEXT NOT NULL, `cachedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))"
                )
                db.execSQL(
                    "CREATE TABLE IF NOT EXISTS `cached_moves` (`id` TEXT NOT NULL, `hiveId` TEXT NOT NULL, " +
                        "`json` TEXT NOT NULL, `cachedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))"
                )
                db.execSQL("CREATE TABLE IF NOT EXISTS `cached_qr_tokens` (`token` TEXT NOT NULL, PRIMARY KEY(`token`))")
                db.execSQL("CREATE TABLE IF NOT EXISTS `sync_meta` (`key` TEXT NOT NULL, `value` TEXT NOT NULL, PRIMARY KEY(`key`))")
            }
        }

        val MIGRATION_2_3 = object : Migration(2, 3) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL(
                    "CREATE TABLE IF NOT EXISTS `pending_changes` (`inspectionId` TEXT NOT NULL, " +
                        "`hiveId` TEXT NOT NULL, `deleted` INTEGER NOT NULL, `baseJson` TEXT NOT NULL, " +
                        "`changesJson` TEXT NOT NULL, `createdAt` INTEGER NOT NULL, `refusedStatus` INTEGER, " +
                        "PRIMARY KEY(`inspectionId`))"
                )
                db.execSQL("ALTER TABLE `pending_inspections` ADD COLUMN `edited` INTEGER NOT NULL DEFAULT 0")
                db.execSQL("ALTER TABLE `pending_inspections` ADD COLUMN `deleted` INTEGER NOT NULL DEFAULT 0")
            }
        }

        fun build(context: Context, name: String): OfflineDatabase =
            Room.databaseBuilder(context, OfflineDatabase::class.java, name)
                .addMigrations(MIGRATION_1_2, MIGRATION_2_3)
                .build()
    }
}
