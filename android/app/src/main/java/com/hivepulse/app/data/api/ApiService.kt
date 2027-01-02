package com.hivepulse.app.data.api

import okhttp3.ResponseBody
import retrofit2.Call
import retrofit2.Response
import retrofit2.http.*

interface ApiService {

    // Auth (no auth header needed)
    @POST("auth/register")
    suspend fun register(@Body body: RegisterRequest): TokenResponse

    @POST("auth/login")
    suspend fun login(@Body body: LoginRequest): TokenResponse

    @POST("auth/social")
    suspend fun signInWithGoogle(@Body body: SocialSignInRequest): TokenResponse

    /** Which sign-ins the server accepts. Asked rather than assumed, so a button is never
     *  offered for something that would be refused on arrival. */
    @GET("auth/providers")
    suspend fun signInProviders(): SignInProviders

    @POST("auth/refresh")
    suspend fun refresh(@Body body: RefreshRequest): AccessTokenResponse

    /**
     * The same call, synchronous, and only for [com.hivepulse.app.data.session.SessionAuthenticator]
     * (#599).
     *
     * A suspending Retrofit call is *enqueued*, and okhttp runs at most five enqueued calls per
     * host. The authenticator starts the refresh from a thread that is already holding one of
     * those five — its own call is still in flight, that is why it is being asked for a new
     * token — so with five screens asking at once, five slots are held by threads waiting for
     * refreshes that can never start. Synchronous calls okhttp counts but does not cap, which
     * is why its own documentation writes authenticators this way.
     */
    @POST("auth/refresh")
    fun refreshBlocking(@Body body: RefreshRequest): Call<AccessTokenResponse>

    @POST("auth/logout")
    suspend fun logout(@Body body: LogoutRequest): Response<Unit>

    @POST("auth/forgot-password")
    suspend fun forgotPassword(@Body body: ForgotPasswordRequest): Response<Unit>

    // Users
    @GET("users/me")
    suspend fun getMe(): UserOut

    @PUT("users/me")
    suspend fun updateMe(@Body body: UserUpdateRequest): UserOut

    @PUT("users/me")
    suspend fun changePassword(@Body body: PasswordChangeRequest): UserOut

    @DELETE("users/me")
    suspend fun deleteMe(): Response<Unit>

    @GET("users/me/reminder")
    suspend fun getReminderSettings(): ReminderSettingsOut

    @PUT("users/me/reminder")
    suspend fun updateReminderSettings(@Body body: ReminderSettingsUpdate): ReminderSettingsOut

    @POST("users/me/push-token")
    suspend fun registerPushToken(@Body body: PushTokenRegister): Map<String, Boolean>

    // Field Definitions
    @GET("field-definitions")
    suspend fun listFieldDefinitions(): List<FieldDefinitionOut>

    // Offline sync
    @GET("sync/snapshot")
    suspend fun syncSnapshot(@Query("cursor") cursor: String? = null): SyncSnapshot

    // Custom fields, continued

    @POST("field-definitions")
    suspend fun createFieldDefinition(@Body body: FieldDefinitionCreate): FieldDefinitionOut

    @DELETE("field-definitions/{id}")
    suspend fun deleteFieldDefinition(@Path("id") id: String): Response<Unit>

    @GET("apiaries/{apiaryId}/field-definitions")
    suspend fun listApiaryFieldDefinitions(@Path("apiaryId") apiaryId: String): List<FieldDefinitionOut>

    @POST("apiaries/{apiaryId}/field-definitions")
    suspend fun createApiaryFieldDefinition(
        @Path("apiaryId") apiaryId: String,
        @Body body: FieldDefinitionCreate
    ): FieldDefinitionOut

    @PUT("field-definitions/{id}")
    suspend fun updateFieldDefinition(@Path("id") id: String, @Body body: FieldDefinitionUpdate): FieldDefinitionOut

    @PUT("apiaries/{apiaryId}/field-definitions/{id}")
    suspend fun updateApiaryFieldDefinition(
        @Path("apiaryId") apiaryId: String,
        @Path("id") id: String,
        @Body body: FieldDefinitionUpdate
    ): FieldDefinitionOut

    @DELETE("apiaries/{apiaryId}/field-definitions/{id}")
    suspend fun deleteApiaryFieldDefinition(
        @Path("apiaryId") apiaryId: String,
        @Path("id") id: String
    ): Response<Unit>

    // Apiaries
    @GET("apiaries")
    suspend fun listApiaries(
        @Query("page") page: Int = 1,
        @Query("per_page") perPage: Int = 50
    ): PaginatedResponse<ApiaryOut>

    @GET("apiaries/{id}")
    suspend fun getApiary(@Path("id") id: String): ApiaryOut

    @POST("apiaries")
    suspend fun createApiary(@Body body: ApiaryCreate): ApiaryOut

    @PUT("apiaries/{id}")
    suspend fun updateApiary(@Path("id") id: String, @Body body: ApiaryCreate): ApiaryOut

    @DELETE("apiaries/{id}")
    suspend fun deleteApiary(@Path("id") id: String): Response<Unit>

    // QR Batches
    @GET("qr-batches")
    suspend fun listQrBatches(
        @Query("page") page: Int = 1,
        @Query("per_page") perPage: Int = 20
    ): PaginatedResponse<QrBatchSummary>

    @GET("qr-batches/{id}")
    suspend fun getQrBatch(@Path("id") id: String): QrBatchOut

    @POST("qr-batches")
    suspend fun createQrBatch(@Body body: QrBatchCreate): QrBatchOut

    @DELETE("qr-batches/{id}")
    suspend fun deleteQrBatch(@Path("id") id: String): Response<Unit>

    // The beekeeper's year
    @GET("users/me/region")
    suspend fun region(): RegionOut

    @PUT("users/me/region")
    suspend fun updateRegion(@Body body: RegionUpdateRequest): RegionOut

    @GET("calendar")
    suspend fun calendar(
        @Query("from") from: String,
        @Query("days") days: Int,
        @Query("lang") lang: String,
    ): CalendarOut

    // Moving hives
    @POST("hives/move")
    suspend fun moveHives(@Body body: MoveCreateRequest): MoveResultOut

    @GET("hives/{id}/moves")
    suspend fun hiveMoves(@Path("id") id: String): List<HiveMoveOut>

    @GET("hives/moves/overview")
    suspend fun movesOverview(
        @Query("from") from: String? = null,
        @Query("to") to: String? = null,
    ): List<HiveMoveOut>

    // Home summary and planned treatments
    @GET("home")
    suspend fun home(): HomeSummaryOut

    @GET("treatments")
    suspend fun treatments(
        @Query("status") status: String? = null,
        @Query("hive_id") hiveId: String? = null,
        @Query("apiary_id") apiaryId: String? = null,
    ): List<PlannedTreatmentOut>

    @POST("treatments")
    suspend fun createTreatment(@Body body: TreatmentCreateRequest): PlannedTreatmentOut

    @POST("treatments/{id}/done")
    suspend fun markTreatmentDone(@Path("id") id: String, @Body body: Map<String, String>): PlannedTreatmentOut

    @POST("treatments/{id}/reopen")
    suspend fun reopenTreatment(@Path("id") id: String): PlannedTreatmentOut

    @DELETE("treatments/{id}")
    suspend fun deleteTreatment(@Path("id") id: String): Response<Unit>

    // Sharing
    @GET("shares")
    suspend fun listShares(
        @Query("apiary_id") apiaryId: String? = null,
        @Query("hive_id") hiveId: String? = null,
    ): List<ShareOut>

    @POST("shares")
    suspend fun createShare(@Body body: ShareCreateRequest): ShareOut

    @GET("shares/incoming")
    suspend fun incomingShares(): List<IncomingShareOut>

    @POST("shares/accept-by-token")
    suspend fun acceptShareByToken(@Body body: ShareTokenRequest): IncomingShareOut

    @POST("shares/{id}/accept")
    suspend fun acceptShare(@Path("id") id: String): Response<Unit>

    @POST("shares/{id}/decline")
    suspend fun declineShare(@Path("id") id: String): Response<Unit>

    @DELETE("shares/{id}")
    suspend fun deleteShare(@Path("id") id: String): Response<Unit>

    @Streaming
    /** The year's treatments as a PDF to keep. Part of the supporter subscription (#477). */
    @GET("subscriptions/me")
    suspend fun mySubscription(): SubscriptionOut

    /** The published news, newest first (#736). The same entries as the website's news page. */
    @GET("public/news")
    suspend fun news(): List<NewsEntryOut>

    /** Asks the server to re-read this account from the provider now, instead of waiting for the
     *  webhook. Called right after a purchase and after a restore, so the unlock is immediate
     *  rather than webhook-fast -- the webhook stays the authority either way (#17). */
    @POST("subscriptions/sync")
    suspend fun syncSubscription(): SubscriptionOut

    @GET("apiaries/{id}/treatment-record")
    suspend fun treatmentRecord(@Path("id") id: String, @Query("year") year: Int): ResponseBody

    @GET("qr-batches/{id}/pdf")
    suspend fun downloadQrBatchPdf(@Path("id") id: String): ResponseBody

    // Hives
    @GET("hives/by-qr/{token}")
    suspend fun resolveQR(@Path("token") token: String): ResponseBody

    @GET("apiaries/{apiaryId}/hives")
    suspend fun listHives(
        @Path("apiaryId") apiaryId: String,
        @Query("page") page: Int = 1,
        @Query("per_page") perPage: Int = 50
    ): PaginatedResponse<HiveOut>

    @POST("hives/initialize")
    suspend fun initializeHive(@Body body: HiveInitializeRequest): HiveOut

    @GET("hives/{id}")
    suspend fun getHive(@Path("id") id: String): HiveOut

    @PUT("hives/{id}")
    suspend fun updateHive(@Path("id") id: String, @Body body: HiveUpdateRequest): HiveOut

    @POST("apiaries/{apiaryId}/hives")
    suspend fun createHive(@Path("apiaryId") apiaryId: String, @Body body: HiveCreateRequest): HiveOut

    @DELETE("hives/{id}")
    suspend fun deleteHive(@Path("id") id: String): Response<Unit>

    @GET("hives/{id}/qr")
    suspend fun getHiveQr(@Path("id") id: String): ResponseBody

    // Inspections
    @GET("hives/{hiveId}/inspections")
    suspend fun listInspections(
        @Path("hiveId") hiveId: String,
        @Query("page") page: Int = 1,
        @Query("per_page") perPage: Int = 20
    ): PaginatedResponse<InspectionOut>

    @POST("hives/{hiveId}/inspections")
    suspend fun createInspection(
        @Path("hiveId") hiveId: String,
        @Body body: InspectionCreateRequest
    ): InspectionOut

    @PUT("inspections/{id}")
    suspend fun updateInspection(@Path("id") id: String, @Body body: InspectionCreateRequest): InspectionOut

    /** Only the changed fields, cleared ones as null, which [updateInspection] leaves out. */
    @PUT("inspections/{id}")
    suspend fun patchInspection(@Path("id") id: String, @Body body: okhttp3.RequestBody): InspectionOut

    @DELETE("inspections/{id}")
    suspend fun deleteInspection(@Path("id") id: String): Response<Unit>

    // Export
    @Streaming
    @GET("hives/{hiveId}/inspections/export")
    suspend fun exportHiveInspections(
        @Path("hiveId") hiveId: String,
        @Query("format") format: String
    ): ResponseBody

    @Streaming
    @GET("apiaries/{apiaryId}/inspections/export")
    suspend fun exportApiaryInspections(
        @Path("apiaryId") apiaryId: String,
        @Query("format") format: String
    ): ResponseBody

    // Admin
    @GET("admin/stats")
    suspend fun adminStats(@Query("preset") preset: String): PlatformStats

    @GET("admin/tokens/stats")
    suspend fun adminTokenStats(): AdminTokenStats

    @GET("admin/users")
    suspend fun adminUsers(
        @Query("page") page: Int,
        @Query("per_page") perPage: Int = 20,
        @Query("search") search: String?,
        @Query("is_supporter") isSupporter: Boolean?
    ): PaginatedResponse<AdminUserOut>

    @PUT("admin/users/{userId}/supporter")
    suspend fun setSupporter(@Path("userId") userId: String, @Body body: SetSupporterRequest): AdminUserOut

    @DELETE("admin/users/{userId}")
    suspend fun deleteAdminUser(@Path("userId") userId: String): Response<Unit>

    @DELETE("admin/users/{userId}/tokens")
    suspend fun revokeUserTokens(@Path("userId") userId: String): Response<Unit>

    @GET("admin/apiaries")
    suspend fun adminApiaries(
        @Query("page") page: Int,
        @Query("per_page") perPage: Int = 20
    ): PaginatedResponse<AdminApiary>

    @GET("admin/apiaries/flagged")
    suspend fun adminFlaggedApiaries(
        @Query("page") page: Int,
        @Query("per_page") perPage: Int = 20
    ): PaginatedResponse<AdminApiary>

    @PUT("admin/apiaries/{apiaryId}/set-private")
    suspend fun setApiaryPrivate(@Path("apiaryId") apiaryId: String, @Body body: Map<String, Any>): AdminApiary

    @GET("admin/health/summary")
    suspend fun healthSummary(): HealthSummary

    @GET("admin/health/inactive-users")
    suspend fun inactiveUsers(
        @Query("page") page: Int,
        @Query("per_page") perPage: Int = 20
    ): PaginatedResponse<InactiveUser>

    @GET("admin/health/no-varroa-inspections")
    suspend fun noVarroaApiaries(): List<NoVarroaApiary>

    @GET("admin/health/zero-inspection-hives")
    suspend fun zeroInspectionHives(
        @Query("page") page: Int,
        @Query("per_page") perPage: Int = 20
    ): PaginatedResponse<ZeroInspectionHive>

    // Public (no auth required)
    @GET("public/stats")
    suspend fun getPublicStats(): PublicStats

    // Community heatmap (supporter/admin only — 403 otherwise)
    @GET("stats/community-heatmap")
    suspend fun communityHeatmap(): CommunityHeatmap

    // Hornets (public — no auth required, but auth header is forwarded if present)
    @GET("hornets/stats")
    suspend fun hornetStats(): HornetStats

    @POST("hornets/catches")
    suspend fun submitHornetCatch(@Body body: HornetCatchCreate): HornetCatchOut

    @GET("hornets/nests")
    suspend fun hornetNests(): HornetNestGeoJSON

    @POST("hornets/nests")
    suspend fun submitHornetNest(@Body body: HornetNestCreate): HornetNestOut

    @GET("hornets/sightings")
    suspend fun hornetSightings(
        @Query("page") page: Int = 1,
        @Query("per_page") perPage: Int = 12
    ): PaginatedResponse<HornetSightingOut>

    @POST("hornets/sightings")
    suspend fun submitHornetSighting(@Body body: HornetSightingCreate): HornetSightingOut

    @POST("hornets/sightings/{id}/vote")
    suspend fun voteOnSighting(
        @Path("id") id: String,
        @Body body: HornetVoteRequest
    ): Response<Unit>

    @POST("hornets/sightings/{id}/report")
    suspend fun reportHornetSighting(@Path("id") id: String): Response<Unit>

    // Hornet Traps (public)
    @POST("hornets/traps")
    suspend fun createHornetTrap(@Body body: HornetTrapCreate): HornetTrapOut

    @GET("hornets/traps/{accessCode}")
    suspend fun getHornetTrap(@Path("accessCode") accessCode: String): HornetTrapOut

    @POST("hornets/traps/{accessCode}/catches")
    suspend fun addTrapCatch(
        @Path("accessCode") accessCode: String,
        @Body body: HornetTrapCatchCreate
    ): HornetTrapCatchOut

    @GET("hornets/traps/nearby")
    suspend fun getNearbyTraps(
        @Query("lat") lat: Double,
        @Query("lon") lon: Double,
        @Query("radius_m") radiusM: Int = 50
    ): List<HornetTrapNearbyOut>

    @GET("hornets/traps/geojson")
    suspend fun getTrapsGeoJSON(): HornetTrapsGeoJSON

    // Stats
    @GET("hives/{id}/stats")
    suspend fun hiveStats(
        @Path("id") id: String,
        @Query("preset") preset: String? = null,
        @Query("from") from: String? = null,
        @Query("to") to: String? = null
    ): HiveStats

    @GET("apiaries/{id}/stats")
    suspend fun apiaryStats(
        @Path("id") id: String,
        @Query("preset") preset: String? = null,
        @Query("from") from: String? = null,
        @Query("to") to: String? = null
    ): ApiaryStats

    @GET("stats/overview")
    suspend fun overviewStats(@Query("preset") preset: String? = null): OverviewStats
}
