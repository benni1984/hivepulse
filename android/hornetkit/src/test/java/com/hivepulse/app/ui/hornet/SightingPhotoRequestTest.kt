package com.hivepulse.app.ui.hornet

import android.content.Context
import io.mockk.mockk
import org.junit.Assert.assertEquals
import org.junit.Test

class SightingPhotoRequestTest {
    @Test
    fun `the photo request says who is asking`() {
        val request = sightingPhotoRequest(mockk<Context>(relaxed = true), "https://example.org/a.jpg")

        assertEquals("HivePulse-Android (https://hivepulse.multihead.de)", request.headers["User-Agent"])
        assertEquals("https://example.org/a.jpg", request.data)
    }
}
