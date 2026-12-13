package com.hivepulse.app.di

import com.hivepulse.app.data.api.*
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import retrofit2.Response
import javax.inject.Singleton

/**
 * Hands the hornet tracker (the `:hornetkit` library) HivePulse's own `ApiService`.
 *
 * Not part of `NetworkModule` on purpose: the instrumented tests uninstall that one and replace
 * `ApiService` with a mock, and the tracker must keep reading through that mock.
 */
@Module
@InstallIn(SingletonComponent::class)
object HornetModule {
    @Provides @Singleton
    fun provideHornetApi(api: ApiService): HornetApi = ApiServiceHornetApi(api)
}

/** Every call goes to the same-named method of `ApiService`; nothing is added. */
class ApiServiceHornetApi(private val api: ApiService) : HornetApi {
    override suspend fun hornetStats(): HornetStats = api.hornetStats()
    override suspend fun submitHornetCatch(body: HornetCatchCreate): HornetCatchOut = api.submitHornetCatch(body)
    override suspend fun hornetNests(): HornetNestGeoJSON = api.hornetNests()
    override suspend fun submitHornetNest(body: HornetNestCreate): HornetNestOut = api.submitHornetNest(body)
    override suspend fun hornetSightings(page: Int, perPage: Int): HornetPage<HornetSightingOut> =
        api.hornetSightings(page, perPage).let { HornetPage(it.items, it.total, it.page, it.pages) }
    override suspend fun submitHornetSighting(body: HornetSightingCreate): HornetSightingOut =
        api.submitHornetSighting(body)
    override suspend fun voteOnSighting(id: String, body: HornetVoteRequest): Response<Unit> =
        api.voteOnSighting(id, body)
    override suspend fun reportHornetSighting(id: String): Response<Unit> = api.reportHornetSighting(id)
    override suspend fun createHornetTrap(body: HornetTrapCreate): HornetTrapOut = api.createHornetTrap(body)
    override suspend fun getHornetTrap(accessCode: String): HornetTrapOut = api.getHornetTrap(accessCode)
    override suspend fun addTrapCatch(accessCode: String, body: HornetTrapCatchCreate): HornetTrapCatchOut =
        api.addTrapCatch(accessCode, body)
    override suspend fun getNearbyTraps(lat: Double, lon: Double, radiusM: Int): List<HornetTrapNearbyOut> =
        api.getNearbyTraps(lat, lon, radiusM)
    override suspend fun getTrapsGeoJSON(): HornetTrapsGeoJSON = api.getTrapsGeoJSON()
}
