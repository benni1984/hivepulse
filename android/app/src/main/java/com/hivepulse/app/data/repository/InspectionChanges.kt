package com.hivepulse.app.data.repository

import com.google.gson.Gson
import com.google.gson.JsonElement
import com.google.gson.JsonNull
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.InspectionCreateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.local.CachedInspection
import com.hivepulse.app.data.local.OfflineDatabase
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.local.PendingChange
import com.hivepulse.app.data.local.isOffline
import kotlinx.coroutines.CancellationException
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import retrofit2.HttpException
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton

private val EDITABLE = listOf(
    "date", "queen_seen", "queen_color", "brood_frames", "honey_frames", "mood",
    "population_strength", "varroa_level", "swarm_cells_seen", "treatment_applied",
    "feeding_done", "feeding_type", "weight_kg", "notes",
)
private const val CUSTOM = "custom_fields"
private const val NOTES = "notes"
private const val NOTES_LIMIT = 2000
private const val CONFLICT = 409

private fun JsonObject.field(name: String): JsonElement = get(name) ?: JsonNull.INSTANCE

private fun JsonObject.custom(): JsonObject = get(CUSTOM) as? JsonObject ?: JsonObject()

/** What [mine] says differently from [base]; a cleared field is there with a null. */
fun changesBetween(base: JsonObject, mine: JsonObject): JsonObject = JsonObject().also { out ->
    EDITABLE.forEach { if (base.field(it) != mine.field(it)) out.add(it, mine.field(it)) }
    val before = base.custom()
    val after = mine.custom()
    if ((before.keySet() + after.keySet()).any { before.field(it) != after.field(it) }) out.add(CUSTOM, after)
}

fun applyChanges(base: JsonObject, changes: JsonObject): JsonObject =
    base.deepCopy().also { out -> changes.entrySet().forEach { out.add(it.key, it.value) } }

/** [conflict]: both sides changed the same field, so the person has to say which one counts. */
class MergedChanges(val changes: JsonObject, val conflict: Boolean)

/**
 * The edit made on [base], carried over to what the server has now ([current]). Different fields
 * merge, two texts in the notes are both kept, and the same field changed twice is a conflict.
 */
fun mergeChanges(base: JsonObject, changes: JsonObject, current: JsonObject): MergedChanges {
    val out = JsonObject()
    var conflict = false
    changes.entrySet().filter { it.key != CUSTOM }.forEach { (name, mine) ->
        val theirs = current.field(name)
        when {
            theirs == mine -> Unit
            theirs == base.field(name) -> out.add(name, mine)
            name == NOTES && !mine.isJsonNull -> {
                val both = if (theirs.isJsonNull) mine.asString else theirs.asString + "\n\n" + mine.asString
                if (both.length <= NOTES_LIMIT) {
                    out.addProperty(name, both)
                } else {
                    out.add(name, mine)
                    conflict = true
                }
            }
            else -> {
                out.add(name, mine)
                conflict = true
            }
        }
    }
    (changes.get(CUSTOM) as? JsonObject)?.let { mine ->
        val before = base.custom()
        val theirs = current.custom()
        val merged = theirs.deepCopy()
        (before.keySet() + mine.keySet()).forEach { key ->
            if (before.field(key) == mine.field(key)) return@forEach
            if (theirs.field(key) != before.field(key) && theirs.field(key) != mine.field(key)) conflict = true
            merged.add(key, mine.field(key))
        }
        if (merged != theirs) out.add(CUSTOM, merged)
    }
    return MergedChanges(out, conflict)
}

/** [queued]: it did not reach the server and goes up later. */
data class SavedChange(val inspection: InspectionOut, val queued: Boolean)

/**
 * Edits and deletions of inspections the server already has (#898). Like the new ones they are
 * written down before any network attempt and removed only once the server confirmed them.
 */
@Singleton
class InspectionChanges @Inject constructor(
    private val api: ApiService,
    private val storage: OfflineStorage,
    private val gson: Gson,
) {
    suspend fun count(): Int = storage.db().pendingChangeDao().all().size

    /** Null when this phone has no copy to compare with; the caller then asks the server itself. */
    suspend fun edit(id: String, request: InspectionCreateRequest): SavedChange? {
        val db = storage.db()
        val dao = db.pendingChangeDao()
        val earlier = dao.find(id)
        if (earlier?.deleted == true) return null
        val base = parse(earlier?.baseJson ?: db.cacheDao().inspection(id)?.json ?: return null)
        val changes = changesBetween(base, gson.toJsonTree(request).asJsonObject)
        if (changes.size() == 0) {
            dao.delete(id)
            return SavedChange(inspection(base), queued = false)
        }
        val entry = PendingChange(
            inspectionId = id,
            hiveId = base.get("hive_id").asString,
            deleted = false,
            baseJson = base.toString(),
            changesJson = changes.toString(),
            createdAt = earlier?.createdAt ?: System.currentTimeMillis(),
        )
        dao.put(entry)
        return try {
            SavedChange(send(db, entry)!!, queued = false)
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            val stored = dao.find(id) ?: entry
            val status = (e as? HttpException)?.code()
            when {
                stored.refusedStatus != null -> SavedChange(shown(base, stored), queued = false)
                e.isRefusal() -> {
                    // The form is still open and keeps what was typed, unless an earlier edit
                    // made without a connection would go with it.
                    if (earlier == null) {
                        dao.delete(id)
                        throw e
                    }
                    dao.put(stored.copy(refusedStatus = status))
                    SavedChange(shown(base, stored), queued = false)
                }
                else -> SavedChange(shown(base, stored), queued = true)
            }
        }
    }

    /** True: queued. False: gone on the server. Null: no copy here, the caller asks the server. */
    suspend fun delete(id: String): Boolean? {
        val db = storage.db()
        val dao = db.pendingChangeDao()
        val earlier = dao.find(id)
        val base = earlier?.baseJson ?: db.cacheDao().inspection(id)?.json ?: return null
        val entry = PendingChange(
            inspectionId = id,
            hiveId = parse(base).get("hive_id").asString,
            deleted = true,
            baseJson = base,
            changesJson = "{}",
            createdAt = earlier?.createdAt ?: System.currentTimeMillis(),
        )
        dao.put(entry)
        return try {
            send(db, entry)
            false
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            if (e.isRefusal()) {
                if (earlier == null) dao.delete(id) else dao.put(earlier)
                throw e
            }
            true
        }
    }

    /** What the server listed, with what is still waiting here laid over it. */
    suspend fun overlay(hiveId: String, items: List<InspectionOut>): List<InspectionOut> {
        val waiting = storage.db().pendingChangeDao().forHive(hiveId).associateBy { it.inspectionId }
        if (waiting.isEmpty()) return items
        return items.mapNotNull { item ->
            val change = waiting[item.id]
            when {
                change == null -> item
                // A deletion the server refused did not happen.
                change.deleted -> item.takeIf { change.refusedStatus != null }
                else -> inspection(applyChanges(gson.toJsonTree(item).asJsonObject, parse(change.changesJson)))
            }
        }
    }

    suspend fun refused(): List<RefusedInspection> =
        storage.db().pendingChangeDao().all().mapNotNull { change ->
            val status = change.refusedStatus ?: return@mapNotNull null
            RefusedInspection(
                clientId = CHANGE_PREFIX + change.inspectionId,
                hiveId = change.hiveId,
                status = status,
                inspection = shown(parse(change.baseJson), change),
                kind = if (change.deleted) ChangeKind.DELETE else ChangeKind.EDIT,
            )
        }

    /** The person's decision after a conflict: send it, over what the server has by now. */
    suspend fun retry(id: String): Boolean {
        val db = storage.db()
        val dao = db.pendingChangeDao()
        val entry = dao.find(id) ?: return true
        return try {
            send(db, entry)
            true
        } catch (e: Throwable) {
            if (e is CancellationException) throw e
            val stored = dao.find(id) ?: entry
            if (e.isRefusal() && (e as HttpException).code() != CONFLICT) {
                dao.put(stored.copy(refusedStatus = e.code()))
            }
            false
        }
    }

    suspend fun discard(id: String) = storage.db().pendingChangeDao().delete(id)

    /** Sends what is waiting and returns how many are worth another try. */
    suspend fun flush(): Int {
        val owner = storage.ownerId
        val db = storage.db()
        val dao = db.pendingChangeDao()
        for (entry in dao.all()) {
            if (storage.ownerId != owner) break
            // Sending a conflict again by itself would overwrite the other side: only on request.
            if (entry.refusedStatus == CONFLICT) continue
            try {
                send(db, entry)
            } catch (e: Throwable) {
                if (e is CancellationException) throw e
                val status = (e as? HttpException)?.code()
                if (e.isRefusal()) {
                    val stored = dao.find(entry.inspectionId) ?: continue
                    dao.put(stored.copy(refusedStatus = status))
                } else if (e.isOffline() || status == 401 || status == 429) {
                    break
                }
            }
        }
        return dao.all().count { it.refusedStatus == null }
    }

    /** Null for a deletion. A conflict is stored as such and thrown. */
    private suspend fun send(db: OfflineDatabase, entry: PendingChange): InspectionOut? {
        val dao = db.pendingChangeDao()
        val id = entry.inspectionId
        if (entry.deleted) {
            val response = api.deleteInspection(id)
            // 404: gone already, which is what was wanted.
            if (!response.isSuccessful && response.code() != 404) throw HttpException(response)
            runCatching { db.cacheDao().removeInspection(id) }
            dao.delete(id)
            return null
        }
        var base = parse(entry.baseJson)
        var changes = parse(entry.changesJson)
        repeat(ATTEMPTS) {
            val body = changes.deepCopy()
            base.get("version")?.takeUnless { it.isJsonNull }?.let { body.add("base_version", it) }
            try {
                val saved = api.patchInspection(id, body.toString().toRequestBody(JSON))
                keep(db, saved)
                dao.delete(id)
                return saved
            } catch (e: HttpException) {
                val current = e.conflictingObject() ?: throw e
                val merged = mergeChanges(base, changes, current)
                keep(db, inspection(current))
                base = current
                changes = merged.changes
                if (changes.size() == 0) {
                    dao.delete(id)
                    return inspection(current)
                }
                dao.put(
                    entry.copy(
                        baseJson = base.toString(),
                        changesJson = changes.toString(),
                        refusedStatus = CONFLICT.takeIf { merged.conflict },
                    )
                )
                if (merged.conflict) throw e
            }
        }
        // Somebody keeps editing it: try again later.
        throw IOException("inspection $id keeps changing")
    }

    private fun HttpException.conflictingObject(): JsonObject? {
        if (code() != CONFLICT) return null
        return runCatching {
            val detail = parse(response()!!.errorBody()!!.string()).getAsJsonObject("detail")
            detail.takeIf { it.get("code").asString == "VERSION_CONFLICT" }?.getAsJsonObject("current")
        }.getOrNull()
    }

    private suspend fun keep(db: OfflineDatabase, saved: InspectionOut) {
        runCatching {
            db.cacheDao().putInspections(
                listOf(
                    CachedInspection(saved.id, saved.hiveId, saved.date, gson.toJson(saved), System.currentTimeMillis())
                )
            )
        }
    }

    private fun parse(json: String): JsonObject = JsonParser.parseString(json).asJsonObject

    private fun inspection(tree: JsonObject): InspectionOut = gson.fromJson(tree, InspectionOut::class.java)

    private fun shown(base: JsonObject, change: PendingChange): InspectionOut =
        inspection(applyChanges(base, parse(change.changesJson)))

    companion object {
        const val CHANGE_PREFIX = "change:"
        private const val ATTEMPTS = 3
        private val JSON = "application/json; charset=utf-8".toMediaType()
    }
}
