package com.hivepulse.app.data.session

import com.google.gson.GsonBuilder
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.di.NetworkModule
import dagger.Lazy
import io.mockk.every
import io.mockk.mockk
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.runBlocking
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.RecordedRequest
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory

/**
 * Five screens whose access token expired at the same time, against a real server (#599).
 *
 * The Settings screen hung on its spinner on a real phone, on a working connection, and the
 * app neither failed nor crashed. The reason is not in our code's logic but in okhttp's
 * dispatcher: it runs at most **five** calls per host at a time. `SessionAuthenticator` is
 * handed a 401 while its call is still running — so while that call holds one of the five
 * slots — and from there it starts *another* call to the same host to fetch a new access
 * token, and blocks waiting for it. With five calls in that state all five slots are held by
 * threads waiting for refreshes that cannot start. Nothing completes, nothing times out,
 * nothing throws: the spinner simply stays.
 *
 * `SessionAuthenticatorTest` cannot see this, because it hands the authenticator a mocked
 * `ApiService` and so never makes the nested call that starves.
 *
 * The fix is for the refresh to be a synchronous call: okhttp counts those but does not cap
 * them per host, which is why its own documentation writes authenticators that way.
 */
class AuthenticatorUnderLoadTest {

    private lateinit var server: MockWebServer
    private lateinit var api: ApiService

    private val tokenStore = mockk<TokenStore>(relaxed = true)
    private val sessionEvents = mockk<SessionEvents>(relaxed = true)

    @Before
    fun setUp() {
        server = MockWebServer()
        // Every call is answered, and answered at once. Nothing here is slow or unreachable:
        // the stored access token is simply out of date, which is the ordinary case after a
        // night on the shelf.
        server.dispatcher = object : okhttp3.mockwebserver.Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse =
                if (request.path.orEmpty().endsWith("auth/refresh")) {
                    MockResponse().setBody("""{"access_token":"a-fresh-access-token"}""")
                } else {
                    MockResponse().setResponseCode(401).setBody("""{"detail":"expired"}""")
                }
        }
        server.start()

        every { tokenStore.refreshToken } returns "a-refresh-token"
        every { tokenStore.accessToken } returns "a-stale-access-token"

        // The real client with the real authenticator; only the address is the test's.
        // `Lazy` is what breaks the circle in the app too — the authenticator needs the
        // service, and the service is built on the client that holds the authenticator.
        lateinit var service: ApiService
        val authenticator = SessionAuthenticator(
            tokenStore = tokenStore,
            api = object : Lazy<ApiService> { override fun get() = service },
            sessionEvents = sessionEvents,
        )
        val client = NetworkModule.provideOkHttpClient(tokenStore, authenticator, com.hivepulse.app.data.local.WriteTracker())
        service = Retrofit.Builder()
            .baseUrl(server.url("/api/v1/"))
            .client(client)
            .addConverterFactory(GsonConverterFactory.create(GsonBuilder().create()))
            .build()
            .create(ApiService::class.java)
        api = service
    }

    @After
    fun tearDown() = server.shutdown()

    /**
     * Five at once is the number that matters: it is okhttp's own per-host limit, and five
     * screens asking the server something as the app comes up is an ordinary morning.
     */
    @Test(timeout = 90_000)
    fun five_calls_that_all_need_a_new_token_all_come_back() {
        val outcomes = runBlocking {
            (1..5).map {
                async(Dispatchers.IO) { runCatching { api.getMe() } }
            }.awaitAll()
        }

        assertEquals("every call has to come back, one way or the other", 5, outcomes.size)
        outcomes.forEachIndexed { index, outcome ->
            assertTrue(
                "call $index did not fail either - it never finished at all",
                outcome.isFailure,
            )
        }
    }

    /**
     * And it gives up after one retry. Okhttp follows a request up to twenty times, so an
     * authenticator that hands back a new request every time turns one tap into forty round
     * trips — minutes on a weak connection, and still no answer at the end of it.
     */
    @Test(timeout = 90_000)
    fun a_call_is_retried_once_and_then_given_up_on() {
        runBlocking { runCatching { api.getMe() } }

        val paths = buildList {
            while (true) add(server.takeRequest(1, java.util.concurrent.TimeUnit.SECONDS)?.path ?: break)
        }
        assertEquals(
            "one call, one refresh, one retry - and no more than that: $paths",
            listOf("/api/v1/users/me", "/api/v1/auth/refresh", "/api/v1/users/me"),
            paths,
        )
    }
}
