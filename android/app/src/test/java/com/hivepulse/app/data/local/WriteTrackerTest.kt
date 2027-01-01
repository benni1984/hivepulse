package com.hivepulse.app.data.local

import com.hivepulse.app.di.writeTrackingInterceptor
import io.mockk.*
import okhttp3.Interceptor
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.junit.Assert.*
import org.junit.Test

class WriteTrackerTest {

    private val writes = WriteTracker()

    private fun send(request: Request, during: () -> Unit = {}) {
        val chain = mockk<Interceptor.Chain>()
        every { chain.request() } returns request
        every { chain.proceed(request) } answers { during(); mockk() }
        writeTrackingInterceptor(writes).intercept(chain)
    }

    private fun request(path: String) = Request.Builder().url("https://example.test/api/v1/$path")

    @Test
    fun `a change is noted while it runs and afterwards`() {
        val mark = writes.mark()

        send(request("apiaries").post("{}".toRequestBody()).build()) {
            assertFalse(writes.quietSince(writes.mark()))
        }

        assertFalse(writes.quietSince(mark))
        assertTrue(writes.quietSince(writes.mark()))
    }

    @Test
    fun `reading and signing in disturb nothing`() {
        val mark = writes.mark()

        send(request("apiaries").build())
        send(request("auth/refresh").post("{}".toRequestBody()).build())

        assertTrue(writes.quietSince(mark))
    }
}
