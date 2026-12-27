package com.hivepulse.app.ui.common

import com.hivepulse.app.ui.navigation.Routes
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ContentWidthTest {

    @Test fun formsAndListsAreCappedToTheReadableWidth() {
        for (route in listOf(Routes.APIARY_LIST, Routes.HIVE_DETAIL, Routes.INSPECTION_FORM,
            Routes.SETTINGS, Routes.LOGIN, Routes.MEMBERS)) {
            assertEquals(route, READABLE_WIDTH, contentMaxWidth(route))
        }
    }

    @Test fun cameraAndMapsUseTheWholeWindow() {
        for (route in listOf(Routes.QR_SCAN, Routes.HORNET_HOME, Routes.ADMIN_MAP, Routes.MOVES_OVERVIEW)) {
            assertNull(route, contentMaxWidth(route))
        }
    }

    @Test fun anUnknownRouteIsCappedRatherThanStretched() {
        assertEquals(READABLE_WIDTH, contentMaxWidth(null))
    }

    @Test fun onlyAWideWindowGetsTheSideRail() {
        org.junit.Assert.assertFalse(usesSideRail(412))   // phone
        org.junit.Assert.assertFalse(usesSideRail(600))   // small tablet in portrait, a bar still fits
        org.junit.Assert.assertTrue(usesSideRail(840))
        org.junit.Assert.assertTrue(usesSideRail(1280))   // 10" tablet in landscape
    }

    @Test fun theApiaryListFillsTheWindowOnlyWhereTheDetailPaneSitsBesideIt() {
        assertEquals(READABLE_WIDTH, contentMaxWidth(Routes.APIARY_LIST, 412))
        assertEquals(READABLE_WIDTH, contentMaxWidth(Routes.APIARY_LIST, 600))
        assertNull(contentMaxWidth(Routes.APIARY_LIST, 1280))
        // Other screens stay capped on a wide window.
        assertEquals(READABLE_WIDTH, contentMaxWidth(Routes.SETTINGS, 1280))
    }
}
