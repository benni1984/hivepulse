package com.hivepulse.app.data.api

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

/**
 * The public hornet endpoints. The standalone app builds this straight from Retrofit; HivePulse
 * hands in an adapter over its own `ApiService` so that its tests keep mocking that one.
 * `backend/tests/test_hornet_kit.py` keeps the paths here equal to the ones in `ApiService`.
 */
interface HornetApi {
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
    ): HornetPage<HornetSightingOut>

    @POST("hornets/sightings")
    suspend fun submitHornetSighting(@Body body: HornetSightingCreate): HornetSightingOut

    @POST("hornets/sightings/{id}/vote")
    suspend fun voteOnSighting(
        @Path("id") id: String,
        @Body body: HornetVoteRequest
    ): Response<Unit>

    @POST("hornets/sightings/{id}/report")
    suspend fun reportHornetSighting(@Path("id") id: String): Response<Unit>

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
}

/** The list envelope; HivePulse's own `PaginatedResponse` has the same four fields. */
data class HornetPage<T>(val items: List<T>, val total: Int, val page: Int, val pages: Int)
