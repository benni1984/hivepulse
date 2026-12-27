package com.hivepulse.app.ui.common

import java.net.UnknownHostException
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * A phone with no connection must be told so, not shown the exception (#704).
 *
 * Reported on a hive page in French: `Unable to resolve host "hivepulse.multihead.de": No address
 * associated with hostname`, in a red banner, over an empty page that said no inspection was recorded.
 */
class OfflineNoticeTest {

    @Test
    fun a_missing_connection_becomes_the_offline_marker_not_the_exception_text() {
        val e = UnknownHostException("Unable to resolve host \"hivepulse.multihead.de\": No address associated with hostname")
        assertEquals(OFFLINE_ERROR, e.displayMessage())
        assertTrue(e.displayMessage()!!.isOfflineError)
    }

    @Test
    fun a_wrapped_connection_failure_counts_too() {
        // withServerMessage and the repositories wrap what they catch, with the IOException as cause.
        val e = RuntimeException("wrapped", UnknownHostException("no host"))
        assertEquals(OFFLINE_ERROR, e.displayMessage())
    }

    @Test
    fun a_refusal_from_the_server_keeps_its_own_message() {
        val e = RuntimeException("This address was already invited")
        assertEquals("This address was already invited", e.displayMessage())
        assertFalse(e.displayMessage()!!.isOfflineError)
    }

    @Test
    fun the_message_of_the_cause_is_used_when_there_is_none_of_its_own() {
        val e = RuntimeException(null as String?, IllegalStateException("inner"))
        assertEquals("inner", e.displayMessage())
    }
}
