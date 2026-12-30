package com.hivepulse.app.ui.settings

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ReminderSeasonTest {
    @Test
    fun `a first month right after the last one is the whole year`() {
        assertEquals(SeasonKind.ALL_YEAR, seasonKind(1, 12))
        assertEquals(SeasonKind.ALL_YEAR, seasonKind(4, 3))
    }

    @Test
    fun `one month, a range and a season across the new year differ`() {
        assertEquals(SeasonKind.ONE, seasonKind(4, 4))
        assertEquals(SeasonKind.RANGE, seasonKind(4, 8))
        assertEquals(SeasonKind.WRAPS, seasonKind(10, 2))
    }

    @Test
    fun `both ends count, also across the new year`() {
        assertTrue(inSeason(4, 4, 4))
        assertFalse(inSeason(12, 4, 4))
        assertTrue(inSeason(12, 10, 2))
        assertTrue(inSeason(2, 10, 2))
        assertFalse(inSeason(5, 10, 2))
    }
}
