package com.hivepulse.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class NotificationsTest {

    @Test
    fun `asks on Android 13 when not yet granted and not yet asked`() {
        assertTrue(shouldAskForNotifications(sdk = 33, granted = false, asked = false))
    }

    @Test
    fun `does not ask before Android 13, when granted, or a second time`() {
        assertFalse(shouldAskForNotifications(sdk = 32, granted = false, asked = false))
        assertFalse(shouldAskForNotifications(sdk = 34, granted = true, asked = false))
        assertFalse(shouldAskForNotifications(sdk = 34, granted = false, asked = true))
    }

    /** A background push goes to the channel the manifest names; a typo there means no pop-up. */
    @Test
    fun `the manifest names the channel the app creates`() {
        val manifest = File("src/main/AndroidManifest.xml").readText()
        val value = Regex("default_notification_channel_id\"\\s+android:value=\"([^\"]+)\"").find(manifest)
        assertEquals(REMINDER_CHANNEL_ID, value?.groupValues?.get(1))
    }
}
