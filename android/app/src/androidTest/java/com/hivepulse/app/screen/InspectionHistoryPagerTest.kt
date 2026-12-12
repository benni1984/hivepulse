package com.hivepulse.app.screen

import androidx.compose.material3.Text
import androidx.compose.material3.TextField
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.test.swipeLeft
import androidx.compose.ui.test.swipeRight
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.ui.inspections.InspectionHistoryPager
import com.hivepulse.app.ui.home.formatDay
import com.hivepulse.app.ui.inspections.InspectionSummary
import com.hivepulse.app.ui.theme.HivePulseTheme
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * The inspection form's second page, without the form around it: the pager takes whatever
 * composable it is given, so the swipe, the tabs and the summary can be tested without Hilt.
 */
@RunWith(AndroidJUnit4::class)
class InspectionHistoryPagerTest {

    @get:Rule val composeRule = createComposeRule()

    private fun visit(id: String, date: String, notes: String?) = InspectionOut(
        id = id, hiveId = "h1", date = date, queenSeen = true, queenColor = null,
        broodFrames = 6, honeyFrames = null, mood = "calm", populationStrength = null,
        varroaCount = null, swarmCellsSeen = null, treatmentApplied = null, feedingDone = null,
        feedingType = null, weightKg = null, notes = notes, customFields = emptyMap(),
        createdAt = "${date}T10:00:00",
    )

    @Test
    fun the_summary_shows_the_note_and_the_queen() {
        composeRule.setContent {
            HivePulseTheme { InspectionSummary(visit("i1", "2026-05-01", "Queen laying well")) }
        }
        composeRule.onNodeWithText(formatDay("2026-05-01")).assertIsDisplayed()
        composeRule.onNodeWithText("Queen laying well").assertIsDisplayed()
        composeRule.onNodeWithText("Queen Seen").assertIsDisplayed()
    }

    @Test
    fun without_earlier_visits_there_is_no_switch() {
        composeRule.setContent {
            HivePulseTheme { InspectionHistoryPager(history = emptyList()) { Text("the form") } }
        }
        composeRule.onNodeWithText("the form").assertIsDisplayed()
        composeRule.onNodeWithTag("inspectionPageSwitch").assertDoesNotExist()
    }

    @Test
    fun a_tab_and_a_swipe_both_reach_the_earlier_visits_and_back() {
        composeRule.setContent {
            HivePulseTheme {
                InspectionHistoryPager(history = listOf(visit("i1", "2026-05-01", "Queen laying well"))) {
                    Text("the form")
                }
            }
        }
        composeRule.onNodeWithText("the form").assertIsDisplayed()

        composeRule.onNodeWithTag("pageHistoryTab").performClick()
        composeRule.onNodeWithText("Queen laying well").assertIsDisplayed()

        composeRule.onNodeWithTag("pageNowTab").performClick()
        composeRule.onNodeWithText("the form").assertIsDisplayed()

        composeRule.onNodeWithTag("pageNowTab").performClick()
        // On the pager, not on the form's small text: a swipe has to start and run inside the node.
        composeRule.onNodeWithTag("inspectionPager").performTouchInput { swipeLeft() }
        composeRule.onNodeWithText("Queen laying well").assertIsDisplayed()
        composeRule.onNodeWithTag("inspectionPager").performTouchInput { swipeRight() }
        composeRule.onNodeWithText("the form").assertIsDisplayed()
    }

    @Test
    fun what_was_typed_on_the_form_survives_a_visit_to_the_history() {
        composeRule.setContent {
            HivePulseTheme {
                var text by remember { mutableStateOf("") }
                InspectionHistoryPager(history = listOf(visit("i1", "2026-05-01", null))) {
                    TextField(value = text, onValueChange = { text = it }, modifier = Modifier.testTag("field"))
                }
            }
        }
        composeRule.onNodeWithTag("field").performTextInput("brood in 6 frames")

        composeRule.onNodeWithTag("pageHistoryTab").performClick()
        composeRule.onNodeWithTag("pageNowTab").performClick()

        composeRule.onNodeWithText("brood in 6 frames").assertIsDisplayed()
    }
}
