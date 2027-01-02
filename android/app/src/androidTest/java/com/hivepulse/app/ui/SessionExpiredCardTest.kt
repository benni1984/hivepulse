package com.hivepulse.app.ui

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.ui.sync.SessionExpiredCard
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class SessionExpiredCardTest {

    @get:Rule
    val compose = createComposeRule()

    @Test
    fun theCardOffersToSignInAgain() {
        var asked = 0
        compose.setContent { SessionExpiredCard(onSignIn = { asked++ }) }

        compose.onNodeWithTag("sessionExpired").assertIsDisplayed()
        compose.onNodeWithTag("sessionSignIn").performClick()

        assertEquals(1, asked)
    }
}
