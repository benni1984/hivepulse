package com.hivepulse.app.screen

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.unit.dp
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.ui.common.ToggleButtonGroup
import com.hivepulse.app.ui.theme.HivePulseTheme
import org.junit.Assert.assertFalse
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * #649: in "Nouvelle visite" the varroa level read "Au / Fai / Mo / Éle" and the feeding type
 * "su / fo / po / ot". The buttons kept Material's 24 dp of padding on each side and allowed one
 * line, so in a row of four on a phone there was room for two letters and the rest was cut off.
 *
 * The column is as narrow as the card on a small phone; the words are the French ones from the
 * tester's screenshot. A label that does not fit reports it in its text layout (the old buttons
 * broke the word into letters and kept the first line, which is a visual overflow, not a wide
 * line), so the test does not depend on the language the emulator is set to.
 */
@RunWith(AndroidJUnit4::class)
class ToggleButtonGroupTest {

    @get:Rule val composeRule = createComposeRule()

    private fun assertNoLabelIsCut(vararg labels: String) {
        for (label in labels) {
            val results = mutableListOf<TextLayoutResult>()
            composeRule.onNodeWithText(label).fetchSemanticsNode().config[SemanticsActions.GetTextLayoutResult]
                .action?.invoke(results)
            assertFalse("\"$label\" is cut off by its button", results.single().hasVisualOverflow)
        }
    }

    @Test
    fun the_four_varroa_levels_are_not_cut_off() {
        composeRule.setContent {
            HivePulseTheme {
                Box(Modifier.width(300.dp).padding(16.dp)) {
                    ToggleButtonGroup("Infestation varroa", listOf("Aucune", "Faible", "Moyenne", "Élevée"), null, {})
                }
            }
        }
        composeRule.waitForIdle()
        assertNoLabelIsCut("Aucune", "Faible", "Moyenne", "Élevée")
    }

    @Test
    fun the_mood_row_with_its_emoji_is_not_cut_off() {
        composeRule.setContent {
            HivePulseTheme {
                Box(Modifier.width(300.dp).padding(16.dp)) {
                    ToggleButtonGroup("Humeur", listOf("\uD83D\uDE0C Calme", "\uD83D\uDE24 Nerveuse", "\uD83D\uDE21 Agressive"), null, {})
                }
            }
        }
        composeRule.waitForIdle()
        assertNoLabelIsCut("\uD83D\uDE0C Calme", "\uD83D\uDE24 Nerveuse", "\uD83D\uDE21 Agressive")
    }

    @Test
    fun the_four_feeding_types_are_not_cut_off() {
        composeRule.setContent {
            HivePulseTheme {
                Box(Modifier.width(300.dp).padding(16.dp)) {
                    ToggleButtonGroup("Type de nourrissement", listOf("Sirop", "Candi", "Pollen", "Autre"), null, {})
                }
            }
        }
        composeRule.waitForIdle()
        assertNoLabelIsCut("Sirop", "Candi", "Pollen", "Autre")
    }
}
