package com.hivepulse.app.ui.apiaries

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ApiaryTwoPaneTest {

    @Test fun anApiaryThatLeavesTheListIsGone() {
        assertTrue(paneSelectionGone("a", wasListed = true, listedIds = listOf("b", "c")))
    }

    @Test fun theLastApiaryDeletedLeavesAnEmptyList() {
        assertTrue(paneSelectionGone("a", wasListed = true, listedIds = emptyList()))
    }

    @Test fun anApiaryStillInTheListStays() {
        assertFalse(paneSelectionGone("a", wasListed = true, listedIds = listOf("a", "b")))
    }

    /** A list that has not arrived yet (or failed) must not empty the pane. */
    @Test fun anApiaryNeverListedIsNotGone() {
        assertFalse(paneSelectionGone("a", wasListed = false, listedIds = emptyList()))
    }

    @Test fun nothingChosenIsNeverGone() {
        assertFalse(paneSelectionGone(null, wasListed = true, listedIds = emptyList()))
    }
}
