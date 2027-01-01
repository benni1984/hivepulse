package com.hivepulse.app.di

import com.hivepulse.app.data.local.isOffline
import io.mockk.mockk
import java.io.InterruptedIOException
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * A request that never answers has to end in an error, not in a spinner (#599).
 *
 * OkHttp's per-socket timeouts are ten seconds each, but `callTimeout` is zero by default —
 * no limit on the whole call. With `retryOnConnectionFailure` on and the authenticator adding
 * a follow-up for every 401, one call can keep trying for minutes without ever throwing. On
 * the Settings screen that showed as a spinner that never went away: `isLoading` is only
 * cleared when the call returns or throws, and it did neither.
 */
class NetworkModuleTest {

    @Test
    fun the_client_puts_a_limit_on_the_whole_call() {
        val client = NetworkModule.provideOkHttpClient(
            tokenStore = mockk(relaxed = true),
            sessionAuthenticator = mockk(relaxed = true),
            writes = com.hivepulse.app.data.local.WriteTracker(),
        )
        assertTrue(
            "the OkHttp client has no call timeout, so a request that never answers never " +
                "fails either and the screen keeps its spinner (#599)",
            client.callTimeoutMillis > 0,
        )
        assertTrue(
            "a call timeout of ${client.callTimeoutMillis} ms is long enough to read as " +
                "\"hangs forever\" to somebody holding the phone",
            client.callTimeoutMillis <= 60_000,
        )
    }

    /**
     * The limit only helps if the offline layer recognises what it throws. OkHttp ends a call
     * that ran out of time with an [InterruptedIOException], which is an `IOException`, so the
     * cached apiaries and hives are shown instead of an empty screen.
     */
    @Test
    fun a_call_that_ran_out_of_time_counts_as_being_offline() {
        assertTrue(InterruptedIOException("timeout").isOffline())
    }
}
