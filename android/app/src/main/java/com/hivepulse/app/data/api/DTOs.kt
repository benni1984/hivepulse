package com.hivepulse.app.data.api

import com.google.gson.annotations.SerializedName

// MARK: - Auth
data class RegisterRequest(val email: String, val password: String, val name: String, val locale: String)
data class LoginRequest(val email: String, val password: String)
data class RefreshRequest(@SerializedName("refresh_token") val refreshToken: String)
data class LogoutRequest(@SerializedName("refresh_token") val refreshToken: String)
data class ForgotPasswordRequest(val email: String)

data class SocialSignInRequest(
    val provider: String,
    @SerializedName("id_token") val idToken: String,
    val name: String? = null,
)

data class SignInProvider(@SerializedName("client_id") val clientId: String?)
data class SignInProviders(val google: SignInProvider?, val apple: SignInProvider?)

data class TokenResponse(
    @SerializedName("access_token")  val accessToken: String,
    @SerializedName("refresh_token") val refreshToken: String,
    val user: UserOut
)
data class AccessTokenResponse(@SerializedName("access_token") val accessToken: String)

// MARK: - User
data class UserOut(
    val id: String,
    val email: String,
    val name: String,
    val locale: String,
    @SerializedName("created_at")  val createdAt: String,
    @SerializedName("is_admin")    val isAdmin: Boolean = false,
    @SerializedName("is_supporter") val isSupporter: Boolean = false,
    /** False for an account made through Apple or Google, which never had a password. Nullable
     *  because Gson ignores Kotlin defaults: a response without the field must not read as
     *  "no password". */
    @SerializedName("has_password") val hasPassword: Boolean? = null,
) {
    /** Settings shows "Change password" only where there is something to change. */
    val canChangePassword: Boolean get() = hasPassword != false
}
data class UserUpdateRequest(val name: String?, val locale: String?)
data class PasswordChangeRequest(
    val password: String,
    @SerializedName("current_password") val currentPassword: String
)
data class ReminderSettingsOut(
    @SerializedName("reminder_enabled")       val reminderEnabled: Boolean,
    @SerializedName("reminder_interval_days") val reminderIntervalDays: Int,
    @SerializedName("reminder_season_start")  val reminderSeasonStart: Int,
    @SerializedName("reminder_season_end")    val reminderSeasonEnd: Int,
    @SerializedName("push_token_apns")        val pushTokenApns: String?,
    @SerializedName("push_token_fcm")         val pushTokenFcm: String?,
    @SerializedName("reminder_email_enabled") val reminderEmailEnabled: Boolean = false
)
data class ReminderSettingsUpdate(
    @SerializedName("reminder_enabled")       val reminderEnabled: Boolean?,
    @SerializedName("reminder_interval_days") val reminderIntervalDays: Int?,
    @SerializedName("reminder_season_start")  val reminderSeasonStart: Int?,
    @SerializedName("reminder_season_end")    val reminderSeasonEnd: Int?,
    @SerializedName("reminder_email_enabled") val reminderEmailEnabled: Boolean? = null
)
data class PushTokenRegister(
    val platform: String,
    val token: String
)

// MARK: - Field Definitions
data class FieldDefinitionOut(
    val id: String,
    val scope: String,
    @SerializedName("apiary_id")  val apiaryId: String?,
    val target: String,
    val name: String,
    val type: String,
    val options: List<String>,
    val required: Boolean,
    @SerializedName("sort_order") val sortOrder: Int
)
data class FieldDefinitionCreate(
    val target: String, val name: String, val type: String,
    val options: List<String>, val required: Boolean,
    @SerializedName("sort_order") val sortOrder: Int
)
/** PUT body — null fields are omitted by Gson, so the backend leaves them unchanged (exclude_unset). */
data class FieldDefinitionUpdate(
    val name: String? = null,
    val options: List<String>? = null,
    val required: Boolean? = null
)

// MARK: - Apiaries
data class ApiaryOut(
    val id: String,
    val name: String,
    val description: String?,
    val latitude: Double?,
    val longitude: Double?,
    val address: String?,
    @SerializedName("hive_count") val hiveCount: Int,
    @SerializedName("is_public") val isPublic: Boolean = false,
    @SerializedName("created_at") val createdAt: String,
    /** owner, shared or partial. Null from a server that only ever returned the caller's own apiaries. */
    val access: String? = null,
    /** Whose apiary it is, when it is not the caller's. */
    @SerializedName("owner_name") val ownerName: String? = null,
)
val ApiaryOut.isOwner: Boolean get() = access == null || access == "owner"
/** Somebody who was given single hives can work on those, but not on the apiary around them. */
val ApiaryOut.canEdit: Boolean get() = access != "partial"

data class ApiaryCreate(
    val name: String,
    val description: String?,
    val latitude: Double?,
    val longitude: Double?,
    val address: String?,
    @SerializedName("is_public") val isPublic: Boolean = false,
)

// MARK: - A hive made by hand
/** POST /apiaries/{id}/hives: the server gives the hive a QR code of its own. */
data class HiveCreateRequest(
    val name: String,
    @SerializedName("hive_type")        val hiveType: String,
    @SerializedName("acquisition_date") val acquisitionDate: String? = null,
    val notes: String? = null,
)

// MARK: - The beekeeper's year (see "Beekeeping Year" in docs/api-contract.md)
/** Where the beekeeper keeps bees, and how far that moves the calendar against central Germany. */
data class RegionOut(
    val country: String?,
    @SerializedName("postal_code")  val postalCode: String?,
    val latitude: Double?,
    val longitude: Double?,
    /** Days added by hand to what the position says. */
    @SerializedName("adjust_days")  val adjustDays: Int?,
    /** Days the dates move against the reference region; positive is later. */
    @SerializedName("shift_days")   val shiftDays: Int?,
    /** "postal_code", "apiary" (the first apiary with a position) or "default". */
    val source: String?,
    /** False when a postal code was given that could not be found. */
    val located: Boolean?,
)
val RegionOut.shift: Int get() = shiftDays ?: 0
val RegionOut.isLocated: Boolean get() = located != false

/** An empty string clears a field; a field that is null is left as it is. */
data class RegionUpdateRequest(
    val country: String? = null,
    @SerializedName("postal_code") val postalCode: String? = null,
    @SerializedName("adjust_days") val adjustDays: Int? = null,
)

data class CalendarEntryOut(
    val key: String,
    /** inspection, swarm, feeding, varroa, harvest, migration, bloom, care or winter */
    val category: String,
    val title: String,
    val body: String,
    /** YYYY-MM-DD */
    val start: String,
    val end: String,
    /** Set when the task repeats during the entry ("at least every 9 days"). */
    @SerializedName("interval_days") val intervalDays: Int?,
    /** A forage key (acacia, rapeseed, ...) when the entry is about one kind of honey. */
    val honey: String?,
    /** Whether today lies within the entry. */
    val active: Boolean?,
) {
    val id: String get() = "$key|$start"
    val isActive: Boolean get() = active == true
}

data class CalendarOut(
    val region: RegionOut,
    val today: String,
    val start: String,
    val end: String,
    val entries: List<CalendarEntryOut>,
)

// MARK: - Moving hives
data class MovePlaceOut(
    @SerializedName("apiary_id") val apiaryId: String?,
    val name: String,
    val latitude: Double?,
    val longitude: Double?,
)
data class HiveMoveOut(
    val id: String,
    @SerializedName("hive_id")         val hiveId: String,
    @SerializedName("hive_name")       val hiveName: String,
    /** YYYY-MM-DD */
    @SerializedName("moved_on")        val movedOn: String,
    val forage: String?,
    val note: String?,
    val from: MovePlaceOut,
    val to: MovePlaceOut,
    @SerializedName("created_by_name") val createdByName: String?,
    @SerializedName("created_at")      val createdAt: String,
)
data class NewApiaryForMove(
    val name: String,
    val address: String? = null,
    val latitude: Double? = null,
    val longitude: Double? = null,
)
data class MoveCreateRequest(
    @SerializedName("hive_ids")      val hiveIds: List<String>,
    @SerializedName("to_apiary_id")  val toApiaryId: String? = null,
    @SerializedName("new_apiary")    val newApiary: NewApiaryForMove? = null,
    @SerializedName("moved_on")      val movedOn: String? = null,
    val forage: String? = null,
    val note: String? = null,
)
data class MoveResultOut(val moved: Int, val apiary: ApiaryOut, val moves: List<HiveMoveOut>)

// MARK: - Home summary and planned treatments
data class TreatmentTargetOut(val type: String, val id: String, val name: String)
data class PlannedTreatmentOut(
    val id: String,
    val target: TreatmentTargetOut,
    @SerializedName("apiary_name")     val apiaryName: String?,
    val product: String,
    /** YYYY-MM-DD */
    @SerializedName("due_on")          val dueOn: String,
    val note: String?,
    /** The quantity given, as free text — a dose is written the way the product is applied (#477). */
    val amount: String? = null,
    /** Days before the honey may be taken. Null where a product has none. */
    @SerializedName("withdrawal_days") val withdrawalDays: Int? = null,
    @SerializedName("done_on")         val doneOn: String?,
    /**
     * How many colonies this covered, frozen when it was marked done; null while it is open.
     *
     * **Never recompute this from today's hive list.** Ten colonies treated in August and three
     * given away in October would read as seven, in a number that goes into a document an
     * authority may ask to see (#477).
     */
    @SerializedName("hive_count_treated") val hiveCountTreated: Int? = null,
    val overdue: Boolean?,
    @SerializedName("created_by_name") val createdByName: String?,
    @SerializedName("created_at")      val createdAt: String?,
)
/** Gson ignores Kotlin defaults, so a server that leaves the flag out gives null: that is "not overdue". */
val PlannedTreatmentOut.isOverdue: Boolean get() = overdue == true

data class TreatmentCreateRequest(
    @SerializedName("hive_id")   val hiveId: String? = null,
    @SerializedName("apiary_id") val apiaryId: String? = null,
    val product: String,
    @SerializedName("due_on")    val dueOn: String,
    val note: String? = null,
    /** Both feed the treatment record and are optional: an empty field is left out, not sent
     *  as "", because "nothing written down" is not the same as "nothing given" (#477). */
    val amount: String? = null,
    @SerializedName("withdrawal_days") val withdrawalDays: Int? = null,
)
/**
 * What the signed-in account is entitled to (api-contract.md, Subscriptions).
 *
 * Read here for one reason: deleting the account does not cancel a subscription, and the warning
 * should name the place it actually came from rather than reciting all three (#494).
 */
data class SubscriptionOut(
    val status: String,
    val source: String? = null,
    /** True for the App Store and Google Play: **the app cannot cancel it**, the store must. */
    @SerializedName("store_managed") val storeManaged: Boolean = false,
    /** Whether **this deployment** lets the apps sell (api-contract.md). Off unless somebody
     *  switched it on, so the paywall shows prices only when the server says so; the default
     *  covers an older server that does not send the field at all. */
    @SerializedName("store_checkout_enabled") val storeCheckoutEnabled: Boolean = false,
)

/** `grace` means the store is retrying a payment and access continues. Gating on `active` alone
 *  would lock somebody out over a card that expired. */
val SubscriptionOut.grantsAccess: Boolean get() = status == "active" || status == "grace"

data class HomeInspectionOut(
    @SerializedName("hive_id")            val hiveId: String,
    @SerializedName("hive_name")          val hiveName: String,
    @SerializedName("apiary_name")        val apiaryName: String,
    @SerializedName("last_inspection_on") val lastInspectionOn: String?,
    @SerializedName("due_on")             val dueOn: String,
    @SerializedName("overdue_days")       val overdueDays: Int,
)
data class HomeInspectionsOut(
    @SerializedName("interval_days")  val intervalDays: Int,
    @SerializedName("overdue_count")  val overdueCount: Int,
    @SerializedName("due_soon_count") val dueSoonCount: Int,
    val next: List<HomeInspectionOut>,
)
data class HomeAttentionOut(
    @SerializedName("hive_id")     val hiveId: String,
    @SerializedName("hive_name")   val hiveName: String,
    @SerializedName("apiary_name") val apiaryName: String,
    /** "watch" or "alert" */
    val status: String,
    val reasons: List<String>,
)
data class HomeHealthOut(
    val ok: Int, val watch: Int, val alert: Int, val unknown: Int,
    val attention: List<HomeAttentionOut>,
)
data class HomeTreatmentsOut(
    @SerializedName("open_count")    val openCount: Int,
    @SerializedName("overdue_count") val overdueCount: Int,
    val upcoming: List<PlannedTreatmentOut>,
)
data class HomeAdOut(val id: String, val label: String, val title: String, val body: String, val url: String?)
data class HomeSummaryOut(
    val today: String,
    @SerializedName("in_season")    val inSeason: Boolean,
    @SerializedName("apiary_count") val apiaryCount: Int,
    @SerializedName("hive_count")   val hiveCount: Int,
    val inspections: HomeInspectionsOut,
    val health: HomeHealthOut,
    val treatments: HomeTreatmentsOut,
    val ad: HomeAdOut? = null,
)

// MARK: - Sharing
data class ShareTargetOut(val type: String, val id: String, val name: String)
data class ShareOut(
    val id: String,
    val email: String,
    /** "pending" or "accepted" */
    val status: String,
    val target: ShareTargetOut,
    @SerializedName("collaborator_name") val collaboratorName: String?,
    @SerializedName("created_at")        val createdAt: String,
    @SerializedName("accepted_at")       val acceptedAt: String?,
)
data class IncomingShareOut(
    val id: String,
    @SerializedName("owner_name")  val ownerName: String,
    val target: ShareTargetOut,
    /** Set when the target is a hive, so the invitation can say where it sits. */
    @SerializedName("apiary_name") val apiaryName: String?,
    @SerializedName("created_at")  val createdAt: String,
)
data class ShareTokenRequest(val token: String)
data class ShareCreateRequest(
    val email: String,
    @SerializedName("apiary_id") val apiaryId: String? = null,
    @SerializedName("hive_id")   val hiveId: String? = null,
)

// MARK: - QR Batches
data class QrTokenOut(
    val token: String,
    @SerializedName("linked_hive_id") val linkedHiveId: String?
) { val isLinked get() = linkedHiveId != null }

data class QrBatchOut(
    val id: String, val count: Int,
    @SerializedName("created_at") val createdAt: String,
    val tokens: List<QrTokenOut>
)
data class QrBatchSummary(
    val id: String, val count: Int,
    @SerializedName("created_at")   val createdAt: String,
    @SerializedName("linked_count") val linkedCount: Int
)
data class QrBatchCreate(val count: Int)

// MARK: - Hives
data class HiveOut(
    val id: String,
    @SerializedName("qr_token")           val qrToken: String,
    @SerializedName("apiary_id")          val apiaryId: String,
    val name: String,
    @SerializedName("hive_type")          val hiveType: String,
    val latitude: Double?,
    val longitude: Double?,
    @SerializedName("acquisition_date")   val acquisitionDate: String?,
    val notes: String?,
    @SerializedName("custom_fields")      val customFields: Map<String, Any?>,
    @SerializedName("initialized_at")     val initializedAt: String,
    @SerializedName("last_inspection_at") val lastInspectionAt: String?,
    @SerializedName("created_at")         val createdAt: String,
    /** owner or shared. Null from a server that does not know sharing. */
    val access: String? = null,
)
val HiveOut.isOwner: Boolean get() = access == null || access == "owner"
data class HiveInitializeRequest(
    @SerializedName("qr_token")          val qrToken: String,
    @SerializedName("apiary_id")         val apiaryId: String,
    val name: String,
    @SerializedName("hive_type")         val hiveType: String,
    val latitude: Double?,
    val longitude: Double?,
    @SerializedName("acquisition_date")  val acquisitionDate: String?,
    val notes: String?,
    @SerializedName("custom_fields")     val customFields: Map<String, Any?> = emptyMap()
)
data class HiveUpdateRequest(
    @SerializedName("apiary_id")        val apiaryId: String?,
    val name: String?,
    @SerializedName("hive_type")        val hiveType: String?,
    val latitude: Double?,
    val longitude: Double?,
    @SerializedName("acquisition_date") val acquisitionDate: String?,
    val notes: String?,
    @SerializedName("custom_fields")    val customFields: Map<String, Any?>?
)

sealed class QRScanResult {
    data class Linked(val hive: HiveOut) : QRScanResult()
    data class Unlinked(val token: String) : QRScanResult()
}

// MARK: - Inspections
data class InspectionOut(
    val id: String,
    @SerializedName("hive_id")             val hiveId: String,
    val date: String,
    @SerializedName("queen_seen")          val queenSeen: Boolean?,
    @SerializedName("queen_color")         val queenColor: String?,
    @SerializedName("brood_frames")        val broodFrames: Int?,
    @SerializedName("honey_frames")        val honeyFrames: Int?,
    val mood: String?,
    /** 1 weak, 2 medium, 3 strong */
    @SerializedName("population_strength") val populationStrength: Int?,
    /** 0 none, 1 low, 2 medium, 3 high */
    @SerializedName("varroa_level")        val varroaLevel: Int? = null,
    /** Retired mite count, still returned for older inspections */
    @SerializedName("varroa_count")        val varroaCount: Int?,
    @SerializedName("swarm_cells_seen")    val swarmCellsSeen: Boolean?,
    @SerializedName("treatment_applied")   val treatmentApplied: String?,
    @SerializedName("feeding_done")        val feedingDone: Boolean?,
    @SerializedName("feeding_type")        val feedingType: String?,
    @SerializedName("weight_kg")           val weightKg: Double?,
    val notes: String?,
    @SerializedName("custom_fields")       val customFields: Map<String, Any?>,
    @SerializedName("client_id")           val clientId: String? = null,
    @SerializedName("created_at")          val createdAt: String,
    /** Who recorded it. Empty for records made before sharing existed. */
    @SerializedName("created_by_name")     val createdByName: String? = null,
    /** Raised by every change; an edit says which one it was made on. */
    val version: Int? = null,
)
data class InspectionCreateRequest(
    val date: String,
    @SerializedName("queen_seen")          val queenSeen: Boolean?,
    @SerializedName("queen_color")         val queenColor: String?,
    @SerializedName("brood_frames")        val broodFrames: Int?,
    @SerializedName("honey_frames")        val honeyFrames: Int?,
    val mood: String?,
    /** 1 weak, 2 medium, 3 strong */
    @SerializedName("population_strength") val populationStrength: Int?,
    /** 0 none, 1 low, 2 medium, 3 high */
    @SerializedName("varroa_level")        val varroaLevel: Int?,
    @SerializedName("swarm_cells_seen")    val swarmCellsSeen: Boolean?,
    @SerializedName("treatment_applied")   val treatmentApplied: String?,
    @SerializedName("feeding_done")        val feedingDone: Boolean?,
    @SerializedName("feeding_type")        val feedingType: String?,
    @SerializedName("weight_kg")           val weightKg: Double?,
    val notes: String?,
    @SerializedName("custom_fields")       val customFields: Map<String, Any?> = emptyMap(),
    /** Reused across retries of a queued inspection so the server stores it once. */
    @SerializedName("client_id")           val clientId: String? = null
)

// MARK: - Stats
data class TrendPoint(val date: String, val value: Any?)
data class StatsPeriod(val from: String, val to: String, val preset: String)
data class HiveStats(
    @SerializedName("hive_id")                   val hiveId: String,
    val period: StatsPeriod,
    @SerializedName("inspection_count")          val inspectionCount: Int,
    @SerializedName("days_since_last_inspection") val daysSinceLastInspection: Int?,
    @SerializedName("queen_seen_rate")           val queenSeenRate: Double?,
    @SerializedName("mood_distribution")         val moodDistribution: Map<String, Int>,
    @SerializedName("swarm_cells_count")         val swarmCellsCount: Int,
    @SerializedName("varroa_trend")              val varroaTrend: List<TrendPoint>,
    @SerializedName("brood_frames_trend")        val broodFramesTrend: List<TrendPoint>,
    @SerializedName("honey_frames_trend")        val honeyFramesTrend: List<TrendPoint>,
    @SerializedName("population_strength_trend") val populationStrengthTrend: List<TrendPoint>,
    @SerializedName("weight_trend")              val weightTrend: List<TrendPoint>
)
data class ApiaryStats(
    @SerializedName("apiary_id")                val apiaryId: String,
    val period: StatsPeriod,
    @SerializedName("hive_count")               val hiveCount: Int,
    @SerializedName("inspections_total")        val inspectionsTotal: Int,
    @SerializedName("hives_inspected_last_30d") val hivesInspectedLast30d: Int,
    @SerializedName("hives_not_inspected_30d")  val hivesNotInspected30d: Int,
    @SerializedName("average_varroa")           val averageVarroa: Double?,
    @SerializedName("average_brood_frames")     val averageBroodFrames: Double?,
    @SerializedName("average_honey_frames")     val averageHoneyFrames: Double?,
    @SerializedName("mood_distribution")        val moodDistribution: Map<String, Int>,
    @SerializedName("swarm_alerts")             val swarmAlerts: Int
)
data class ApiaryStatsSummary(
    @SerializedName("apiary_id")         val apiaryId: String,
    @SerializedName("apiary_name")       val apiaryName: String,
    @SerializedName("hive_count")        val hiveCount: Int,
    @SerializedName("inspections_total") val inspectionsTotal: Int
)
data class OverviewStats(
    val period: StatsPeriod,
    @SerializedName("apiary_count")      val apiaryCount: Int,
    @SerializedName("hive_count")        val hiveCount: Int,
    @SerializedName("inspections_total") val inspectionsTotal: Int,
    @SerializedName("per_apiary")        val perApiary: List<ApiaryStatsSummary>
)

// MARK: - Pagination
data class PaginatedResponse<T>(val items: List<T>, val total: Int, val page: Int, val pages: Int)

// MARK: - Error
data class ApiError(val error: ErrorDetail) {
    data class ErrorDetail(val code: String, val message: String)
}

// MARK: - Admin
data class AdminUserOut(
    val id: String,
    val email: String,
    val name: String,
    @SerializedName("created_at")       val createdAt: String,
    @SerializedName("is_supporter")     val isSupporter: Boolean,
    @SerializedName("apiary_count")     val apiaryCount: Int,
    @SerializedName("hive_count")       val hiveCount: Int,
    @SerializedName("inspection_count") val inspectionCount: Int
)

data class SignupDay(val date: String, val count: Int)

data class PlatformStats(
    @SerializedName("total_users")         val totalUsers: Int,
    @SerializedName("new_users_in_period") val newUsersInPeriod: Int,
    @SerializedName("supporter_count")     val supporterCount: Int,
    @SerializedName("total_apiaries")      val totalApiaries: Int,
    @SerializedName("public_apiaries")     val publicApiaries: Int,
    @SerializedName("total_hives")         val totalHives: Int,
    @SerializedName("total_inspections")   val totalInspections: Int,
    @SerializedName("active_users_30d")    val activeUsers30d: Int,
    @SerializedName("signups_by_day")      val signupsByDay: List<SignupDay>
)

data class AdminTokenStats(
    @SerializedName("total_active_sessions")     val totalActiveSessions: Int,
    @SerializedName("users_with_active_sessions") val usersWithActiveSessions: Int,
    @SerializedName("avg_sessions_per_user")     val avgSessionsPerUser: Double
)

data class AdminApiary(
    val id: String,
    val name: String,
    @SerializedName("owner_email") val ownerEmail: String,
    val latitude: Double?,
    val longitude: Double?,
    @SerializedName("hive_count") val hiveCount: Int
)

data class HealthSummary(
    @SerializedName("inactive_users_count")        val inactiveUsersCount: Int,
    @SerializedName("no_varroa_apiaries_count")    val noVarroaApiariesCount: Int,
    @SerializedName("zero_inspection_hives_count") val zeroInspectionHivesCount: Int
)

data class InactiveUser(
    val id: String,
    val email: String,
    @SerializedName("created_at")             val createdAt: String,
    @SerializedName("days_since_registration") val daysSinceRegistration: Int
)

data class NoVarroaApiary(
    @SerializedName("apiary_id")   val apiaryId: String,
    @SerializedName("apiary_name") val apiaryName: String,
    val count: Int
)

data class ZeroInspectionHive(
    @SerializedName("hive_id")       val hiveId: String,
    @SerializedName("hive_name")     val hiveName: String,
    @SerializedName("apiary_name")   val apiaryName: String,
    @SerializedName("initialized_at") val initializedAt: String
)

data class SetSupporterRequest(@SerializedName("is_supporter") val isSupporter: Boolean)

// MARK: - Public Stats
data class PublicStats(
    @SerializedName("avg_varroa_count")            val avgVarroaCount: Double?,
    @SerializedName("mood_distribution")           val moodDistribution: Map<String, Int>,
    @SerializedName("avg_brood_frames")            val avgBroodFrames: Double?,
    @SerializedName("avg_inspection_interval_days") val avgInspectionIntervalDays: Double?,
    @SerializedName("apiary_count")                val apiaryCount: Int,
    @SerializedName("hive_count")                  val hiveCount: Int,
    @SerializedName("inspection_count")            val inspectionCount: Int
)

// MARK: - Community Heatmap (supporter/admin only)
data class CommunityHeatmap(
    val type: String,
    val features: List<CommunityHeatmapFeature>
)
data class CommunityHeatmapFeature(
    val geometry: PolygonGeometry,
    val properties: CommunityHeatmapProperties
)
data class PolygonGeometry(
    val type: String,
    val coordinates: List<List<List<Double>>>   // rings of [longitude, latitude]
)
data class CommunityHeatmapProperties(
    @SerializedName("avg_varroa")       val avgVarroa: Double?,
    @SerializedName("mood_score")       val moodScore: Int?,
    @SerializedName("avg_brood")        val avgBrood: Double?,
    @SerializedName("swarm_pct")        val swarmPct: Int,
    @SerializedName("apiary_count")     val apiaryCount: Int,
    @SerializedName("inspection_count") val inspectionCount: Int
)

// MARK: - Offline sync
/** One page of `GET /sync/snapshot`. */
data class SyncSnapshot(
    val apiaries: List<ApiaryOut> = emptyList(),
    val hives: List<HiveOut> = emptyList(),
    val inspections: List<InspectionOut> = emptyList(),
    val treatments: List<PlannedTreatmentOut> = emptyList(),
    @SerializedName("field_definitions") val fieldDefinitions: List<FieldDefinitionOut> = emptyList(),
    val moves: List<HiveMoveOut> = emptyList(),
    @SerializedName("qr_tokens") val qrTokens: List<String> = emptyList(),
    @SerializedName("next_cursor") val nextCursor: String? = null,
)
