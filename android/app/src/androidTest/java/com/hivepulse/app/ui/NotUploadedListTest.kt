package com.hivepulse.app.ui

import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.repository.RefusedInspection
import com.hivepulse.app.ui.sync.NotUploadedList
import com.hivepulse.app.ui.sync.NotUploadedRow
import com.hivepulse.app.ui.sync.NotUploadedState
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test

class NotUploadedListTest {

    @get:Rule
    val compose = createComposeRule()

    private val inspection = InspectionOut(
        id = "pending:c1", hiveId = "h1", date = "2026-04-23", queenSeen = true, queenColor = null,
        broodFrames = 5, honeyFrames = 2, mood = "calm", populationStrength = 3,
        varroaLevel = 1, varroaCount = null, swarmCellsSeen = false, treatmentApplied = null,
        feedingDone = false, feedingType = null, weightKg = null, notes = "Volk ruhig",
        customFields = emptyMap(), clientId = "c1", createdAt = "2026-04-23T10:00:00",
    )

    @Test
    fun discardingAsksFirst() {
        val discarded = mutableListOf<String>()
        val row = NotUploadedRow(RefusedInspection("c1", "h1", 403, inspection), "Linde")
        compose.setContent {
            NotUploadedList(NotUploadedState(listOf(row)), onSendAgain = {}, onDiscard = { discarded += it })
        }

        compose.onNodeWithText("Linde").assertExists()
        compose.onNodeWithText("Volk ruhig").assertExists()
        compose.onNodeWithTag("discardRefused").performClick()
        assertEquals(emptyList<String>(), discarded)

        compose.onNodeWithTag("confirmDiscard").performClick()
        assertEquals(listOf("c1"), discarded)
    }
}
