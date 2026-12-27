package com.hivepulse.app.ui.members

import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** The health map opens on its data (#709). */
class HeatBoundsTest {

    @Test
    fun `nothing to show has no box`() = assertNull(heatBounds(emptyList()))

    @Test
    fun `the box holds every patch whole`() {
        val blobs = listOf(HeatBlob(51.0, 9.75, 40_000.0), HeatBlob(48.0, 12.0, 40_000.0))

        val (north, east, south, west) = heatBounds(blobs)!!.toList()

        assertTrue(north > 51.0 && south < 48.0)
        assertTrue(east > 12.0 && west < 9.75)
        // Around the data, not around the world.
        assertTrue(north - south < 5 && east - west < 4)
    }
}
