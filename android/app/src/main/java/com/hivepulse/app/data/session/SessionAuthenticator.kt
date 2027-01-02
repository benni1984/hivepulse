package com.hivepulse.app.data.session

import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.RefreshRequest
import com.hivepulse.app.data.local.TokenStore
import dagger.Lazy
import okhttp3.Authenticator
import okhttp3.Request
import okhttp3.Response
import okhttp3.Route
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton

/**
 * A request that needs a session there no longer is. An [IOException] on purpose: every screen,
 * repository and the upload queue already know what to do when the server cannot be reached, and
 * that is what an expired session is to them (#882).
 */
class SessionExpiredException : IOException("Session expired")

/**
 * Renews an expired access token, and notices when there is nothing left to renew.
 *
 * It used to be an anonymous object inside `NetworkModule`, where no test could reach it — and
 * the instrumented tests uninstall that module entirely. It swallowed every failure of the
 * refresh call with `catch (e: Exception) { null }`, so okhttp handed the caller the original 401
 * and the app showed the server's sentence about credentials while staying, as far as it knew,
 * signed in. There was no way out but finding the sign-out button (#467).
 *
 * The distinction that was missing: **401 from the refresh call means the session is over**, and
 * anything else does not. At an apiary there is usually no signal, and being offline must never
 * sign a beekeeper out.
 */
@Singleton
class SessionAuthenticator @Inject constructor(
    private val tokenStore: TokenStore,
    private val api: Lazy<ApiService>,
    private val sessionEvents: SessionEvents,
) : Authenticator {

    override fun authenticate(route: Route?, response: Response): Request? {
        if (response.code != 401) return null

        // The refresh call travels through this same client, so its own 401 arrives here too.
        // Renewing a token with the token that was just refused is a loop, not a recovery. A
        // refused sign-in is not a session either: the form shows what the server said.
        if ("auth" in response.request.url.pathSegments) return null

        // Okhttp follows one request up to twenty times. A single retry with a fresh token is a
        // recovery; a second says the token was never the problem, and forty round trips on a
        // weak connection are indistinguishable from an app that is stuck (#599).
        if (response.priorResponse != null) return null

        // One renewal at a time (#866): the requests of a screen are all refused together.
        return synchronized(this) { renew(response) }
    }

    private fun renew(response: Response): Request? {
        // Somebody else renewed the token while this request was out or waiting here.
        val sent = response.request.header("Authorization")
        val current = tokenStore.accessToken
        if (sent != null && !current.isNullOrEmpty() && sent != "Bearer $current") {
            return response.request.newBuilder().header("Authorization", "Bearer $current").build()
        }

        val refresh = tokenStore.refreshToken
        if (refresh == null) {
            if (tokenStore.sessionExpired) throw SessionExpiredException()
            // Nobody is signed in: the answer is the answer.
            if (tokenStore.accessToken == null) return null
            endSession()
        }

        var refused = false
        val newToken = try {
            // Synchronous on purpose, and this is the whole of #599: this method runs on the
            // thread of a call that is still in flight, and okhttp caps *enqueued* calls at five
            // per host. An enqueued refresh therefore waits for a slot that the waiting itself is
            // holding. Five screens whose token expired overnight were enough, and the result was
            // not an error but a spinner that never went away, because nothing failed.
            val result = api.get().refreshBlocking(RefreshRequest(refresh)).execute()
            when {
                result.isSuccessful -> result.body()?.accessToken
                // The server refused the refresh token itself. After thirty days that is simply
                // what happens, and it is the end of the session.
                result.code() == 401 -> {
                    refused = true
                    null
                }
                else -> null
            }
        } catch (e: Exception) {
            // No connection, a 500, a proxy: the session is not over, this request is.
            null
        }
        // Outside the try, which would swallow what this throws.
        if (refused) endSession()
        if (newToken == null) return null

        tokenStore.accessToken = newToken
        return response.request.newBuilder().header("Authorization", "Bearer $newToken").build()
    }

    /**
     * Drops the tokens and says so. The app stays where it is and keeps working on the local
     * copy; what is queued waits for the next sign-in. What keeps the data from the *next*
     * account is that every account has a database of its own (#469, #882).
     */
    private fun endSession(): Nothing {
        tokenStore.expire()
        sessionEvents.signalExpired()
        throw SessionExpiredException()
    }
}
