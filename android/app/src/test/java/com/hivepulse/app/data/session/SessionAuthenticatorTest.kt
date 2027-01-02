package com.hivepulse.app.data.session

import com.hivepulse.app.data.api.AccessTokenResponse
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.data.local.isOffline
import com.hivepulse.app.ui.common.SESSION_EXPIRED_ERROR
import com.hivepulse.app.ui.common.displayMessage
import dagger.Lazy
import io.mockk.*
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.Protocol
import okhttp3.Request
import okhttp3.Response
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import retrofit2.Call
import java.io.IOException

/**
 * What happens when the access token has expired, and what happens when there is nothing left to
 * renew it with (#467), and how often it is willing to try (#599).
 *
 * This could not be tested before: the authenticator was an anonymous object inside
 * `NetworkModule`, and the instrumented tests uninstall that module outright. It swallowed every
 * failure of the refresh call with `catch (e: Exception) { null }`, so a dead session reached the
 * screen as the original 401's message while the app stayed, as far as it knew, signed in.
 *
 * The distinction these tests pin: **a 401 from the refresh call is the end of the session, and
 * nothing else is.** At an apiary there is usually no signal, and being offline must never sign a
 * beekeeper out.
 *
 * What they cannot see is the starvation of #599, because the `ApiService` here is a mock and so
 * no second call is ever really made. `AuthenticatorUnderLoadTest` runs the real client against a
 * real server for that.
 */
class SessionAuthenticatorTest {

    private val api = mockk<ApiService>()
    private val apiProvider = mockk<Lazy<ApiService>>()
    private val tokenStore = mockk<TokenStore>(relaxed = true)
    private val sessionEvents = mockk<SessionEvents>(relaxed = true)
    private lateinit var authenticator: SessionAuthenticator

    @Before
    fun setUp() {
        every { apiProvider.get() } returns api
        every { tokenStore.refreshToken } returns "a-refresh-token"
        authenticator = SessionAuthenticator(tokenStore, apiProvider, sessionEvents)
    }

    @After
    fun tearDown() = clearAllMocks()

    private fun request(path: String = "apiaries"): Request =
        Request.Builder().url("https://hivepulse.multihead.de/api/v1/$path").build()

    private fun unauthorized(
        path: String = "apiaries",
        afterARetry: Boolean = false,
    ): Response {
        val builder = Response.Builder()
            .request(request(path))
            .protocol(Protocol.HTTP_1_1)
            .code(401)
            .message("Unauthorized")
        if (afterARetry) {
            builder.priorResponse(
                Response.Builder()
                    .request(request(path))
                    .protocol(Protocol.HTTP_1_1)
                    .code(401)
                    .message("Unauthorized")
                    .build()
            )
        }
        return builder.build()
    }

    /** The refresh call is synchronous now (#599), so what is stubbed is its `execute()`. */
    private fun answers(response: retrofit2.Response<AccessTokenResponse>) {
        every { api.refreshBlocking(any()) } returns
            mockk<Call<AccessTokenResponse>> { every { execute() } returns response }
    }

    private fun fails(e: Exception) {
        every { api.refreshBlocking(any()) } returns
            mockk<Call<AccessTokenResponse>> { every { execute() } throws e }
    }

    private fun refused() = retrofit2.Response.error<AccessTokenResponse>(
        401,
        """{"detail":{"code":"TOKEN_INVALID","message":"Could not validate credentials."}}"""
            .toResponseBody("application/json".toMediaTypeOrNull()),
    )

    @Test
    fun `a refresh token the server refuses ends the session`() {
        // Thirty days, and that is simply what happens.
        answers(refused())

        // Not retried: the request fails like one without a connection, so that the screen
        // shows the local copy instead of the server's sentence about tokens (#882).
        assertThrows(SessionExpiredException::class.java) {
            authenticator.authenticate(null, unauthorized())
        }

        verify { tokenStore.expire() }
        verify { sessionEvents.signalExpired() }
    }

    @Test
    fun `once expired, a refused request fails the same way and says nothing again`() {
        every { tokenStore.refreshToken } returns null
        every { tokenStore.accessToken } returns null
        every { tokenStore.sessionExpired } returns true

        assertThrows(SessionExpiredException::class.java) {
            authenticator.authenticate(null, unauthorized())
        }

        verify(exactly = 0) { tokenStore.expire() }
        verify(exactly = 0) { sessionEvents.signalExpired() }
        verify(exactly = 0) { api.refreshBlocking(any()) }
    }

    @Test
    fun `a wrong password is not an expired session`() {
        every { tokenStore.refreshToken } returns null
        every { tokenStore.accessToken } returns null

        assertNull(authenticator.authenticate(null, unauthorized(path = "auth/login")))
        assertNull(authenticator.authenticate(null, unauthorized()))

        verify(exactly = 0) { tokenStore.expire() }
        verify(exactly = 0) { sessionEvents.signalExpired() }
    }

    @Test
    fun `an expired session is offline to the repositories and says what it is on screen`() {
        val failure = SessionExpiredException()

        assertTrue(failure.isOffline())
        assertEquals(SESSION_EXPIRED_ERROR, failure.displayMessage())
    }

    @Test
    fun `a token renewed by another request is used without renewing again`() {
        every { tokenStore.accessToken } returns "new"
        val refused = unauthorized().newBuilder()
            .request(request().newBuilder().header("Authorization", "Bearer old").build())
            .build()

        val retry = authenticator.authenticate(null, refused)

        assertEquals("Bearer new", retry?.header("Authorization"))
        verify(exactly = 0) { api.refreshBlocking(any()) }
    }

    @Test
    fun `no refresh token at all ends it too`() {
        every { tokenStore.refreshToken } returns null

        assertThrows(SessionExpiredException::class.java) {
            authenticator.authenticate(null, unauthorized())
        }

        verify { tokenStore.expire() }
        verify { sessionEvents.signalExpired() }
    }

    @Test
    fun `being offline does not sign anybody out`() {
        // The one that matters at the apiary: no signal is not a refusal, and the beekeeper has
        // to still be signed in when they get back into coverage.
        fails(IOException("no connection"))

        val retry = authenticator.authenticate(null, unauthorized())

        assertNull(retry)
        verify(exactly = 0) { tokenStore.expire() }
        verify(exactly = 0) { sessionEvents.signalExpired() }
    }

    @Test
    fun `a server fault does not sign anybody out either`() {
        answers(retrofit2.Response.error(500, "".toResponseBody()))

        authenticator.authenticate(null, unauthorized())

        verify(exactly = 0) { tokenStore.expire() }
        verify(exactly = 0) { sessionEvents.signalExpired() }
    }

    @Test
    fun `a renewed token retries the request and keeps the session`() {
        answers(retrofit2.Response.success(AccessTokenResponse("a-fresh-access-token")))

        val retry = authenticator.authenticate(null, unauthorized())

        assertEquals("Bearer a-fresh-access-token", retry?.header("Authorization"))
        verify { tokenStore.accessToken = "a-fresh-access-token" }
        verify(exactly = 0) { tokenStore.expire() }
        verify(exactly = 0) { sessionEvents.signalExpired() }
    }

    @Test
    fun `anything that is not a 401 is none of its business`() {
        val notFound = Response.Builder()
            .request(request())
            .protocol(Protocol.HTTP_1_1)
            .code(404)
            .message("Not Found")
            .build()

        assertNull(authenticator.authenticate(null, notFound))
        verify(exactly = 0) { tokenStore.expire() }
    }

    /**
     * The refresh call goes through the same client as everything else, so its own 401 is handed
     * here as well. Answering it with another refresh is a loop (#599) — and `decode` has
     * already read that 401 as the end of the session.
     */
    @Test
    fun `a 401 on the refresh call itself is not refreshed again`() {
        assertNull(authenticator.authenticate(null, unauthorized(path = "auth/refresh")))
        verify(exactly = 0) { api.refreshBlocking(any()) }
    }

    /**
     * One retry is a recovery. Okhttp would allow twenty, which on a weak connection is forty
     * round trips and, from the outside, an app that has stopped responding (#599).
     */
    @Test
    fun `a request that was already retried once is given up on`() {
        answers(retrofit2.Response.success(AccessTokenResponse("a-fresh-access-token")))

        val retry = authenticator.authenticate(null, unauthorized(afterARetry = true))

        assertNull("the fresh token did not help, so trying again cannot either", retry)
        verify(exactly = 0) { api.refreshBlocking(any()) }
    }
}
