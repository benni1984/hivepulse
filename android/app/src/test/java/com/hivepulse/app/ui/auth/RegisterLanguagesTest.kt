package com.hivepulse.app.ui.auth

import com.hivepulse.app.data.local.AppLanguage
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** #651: registration offered English, French and German; the app speaks five. */
class RegisterLanguagesTest {

    @Test
    fun `registration offers every language the app has texts for`() {
        assertEquals(AppLanguage.supported, REGISTER_LANGUAGES.map { it.first })
        assertEquals(5, REGISTER_LANGUAGES.size)
    }

    @Test
    fun `every language is named in its own words`() {
        val names = REGISTER_LANGUAGES.toMap()
        assertEquals("Español", names["es"])
        assertEquals("Polski", names["pl"])
        assertTrue(names.values.none { it.isBlank() })
    }
}
