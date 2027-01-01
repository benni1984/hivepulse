package com.hivepulse.app.data.local

import android.content.Context
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

/**
 * The local database of the account that is signed in: one file per account, so that nothing one
 * beekeeper stored or queued can ever be read or uploaded by the next one (#882).
 *
 * Everything asks [db] each time instead of keeping a DAO, because the account can change while
 * the app runs.
 */
@Singleton
class OfflineStorage @Inject constructor(
    @ApplicationContext private val context: Context,
    private val owner: OfflineOwner,
) {
    private val open = mutableMapOf<String, OfflineDatabase>()

    /** Null before anybody signed in on an install that never recorded an owner. */
    val ownerId: String? get() = owner.userId

    @Synchronized
    fun db(): OfflineDatabase {
        val userId = owner.userId
        val name = fileName(userId)
        return open.getOrPut(name) {
            if (userId != null) adoptSharedFile(name)
            OfflineDatabase.build(context, name)
        }
    }

    /** False once [database] was deleted or another account signed in. */
    @Synchronized
    fun isCurrent(database: OfflineDatabase): Boolean = open[fileName(owner.userId)] === database

    /**
     * Called for every sign-in. The single database of earlier versions holds what the account
     * recorded so far queued or cached, so it goes to that account first, even when somebody
     * else is signing in now. With nobody recorded it goes to [userId].
     */
    @Synchronized
    fun switchTo(userId: String) {
        owner.userId?.let { if (it != userId) adoptSharedFile(fileName(it)) }
        owner.userId = userId
    }

    /** Removes the signed-in account's database, queue included. */
    @Synchronized
    fun delete() {
        val name = fileName(owner.userId)
        // An install that signs out before its database was ever opened still has the shared file.
        if (owner.userId != null) adoptSharedFile(name)
        open.remove(name)?.close()
        context.deleteDatabase(name)
    }

    private fun adoptSharedFile(name: String) {
        val shared = context.getDatabasePath(SHARED_FILE)
        val target = context.getDatabasePath(name)
        if (!shared.exists() || target.exists()) return
        // It was opened under its old name if the app ran signed in without an owner.
        open.remove(SHARED_FILE)?.close()
        // The write-ahead log may hold the newest entries, so it moves first: a move that stops
        // half way is finished the next time, because the main file is still under the old name.
        for (suffix in listOf("-wal", "-shm", "")) {
            val from = shared.resolveSibling(shared.name + suffix)
            if (from.exists()) from.renameTo(target.resolveSibling(target.name + suffix))
        }
    }

    companion object {
        /** The one database for everybody that versions up to 1.x used. */
        const val SHARED_FILE = "hivepulse-offline.db"

        fun fileName(userId: String?): String = if (userId == null) SHARED_FILE else "offline-$userId.db"
    }
}
