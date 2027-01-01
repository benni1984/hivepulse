package com.hivepulse.app.screen

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.MainActivity
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.PaginatedResponse
import com.hivepulse.app.data.api.ReminderSettingsOut
import com.hivepulse.app.data.api.UserOut
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.di.NetworkModule
import dagger.hilt.android.testing.*
import io.mockk.*
import org.junit.*
import org.junit.rules.ExternalResource
import org.junit.runner.RunWith
import javax.inject.Inject

@HiltAndroidTest
@UninstallModules(NetworkModule::class)
@RunWith(AndroidJUnit4::class)
class SettingsScreenTest {

    private val user = UserOut("uid-1", "test@example.com", "Test User", "en", "2024-01-01T00:00:00")

    private val reminderSettings = ReminderSettingsOut(
        reminderEnabled      = true,
        reminderIntervalDays = 7,
        reminderSeasonStart  = 4,
        reminderSeasonEnd    = 8,
        pushTokenApns        = null,
        pushTokenFcm         = null
    )

    @BindValue @JvmField
    val apiService: ApiService = mockk<ApiService>(relaxed = true).also {
        // No sync here: a relaxed mock would answer with an empty snapshot, and the screens
        // would then rightly show an empty local copy instead of what this test serves.
        coEvery { it.syncSnapshot(any()) } throws java.io.IOException("no sync in this test")
        coEvery { it.listApiaries(any(), any()) } returns PaginatedResponse(emptyList(), 0, 1, 1)
        coEvery { it.getMe() } returns user
        coEvery { it.getReminderSettings() } returns reminderSettings
    }

    @Inject lateinit var tokenStore: TokenStore

    @get:Rule(order = 0) val hiltRule    = HiltAndroidRule(this)
    @get:Rule(order = 1) val setupRule   = object : ExternalResource() {
        override fun before() { hiltRule.inject(); tokenStore.clear(); tokenStore.accessToken = "test-access-token" }
    }
    @get:Rule(order = 2) val composeRule = createAndroidComposeRule<MainActivity>()

    private fun navigateToSettings() {
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("My Apiaries").fetchSemanticsNodes().isNotEmpty()
        }
        // Bottom-bar item and screen title share the text "Settings", so target the nav label
        // explicitly and wait for a control that only the Settings screen has.
        composeRule.onAllNodesWithText("Settings").onFirst().performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Inspection Reminders").fetchSemanticsNodes().isNotEmpty()
        }
    }

    @Test
    fun settings_showsDisplayNameAndEmailFields() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("test@example.com").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("test@example.com").assertIsDisplayed()
        composeRule.onNodeWithText("Display Name").assertIsDisplayed()
    }

    @Test
    fun settings_hasReleaseNotesButtonNextToHelp() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Release notes").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithTag("releaseNotesButton").performScrollTo().assertIsDisplayed()
    }

    /** A closed test with no way of answering is what Google refused the app over. */
    @Test
    fun settings_hasFeedbackButtonNextToHelp() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Send feedback").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithTag("feedbackButton").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsLanguageSection() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Language").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("English").performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText("Français").performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText("Deutsch").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_saveButtonAppearsAfterEditingDisplayName() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Test User").fetchSemanticsNodes().isNotEmpty()
        }
        coEvery { apiService.updateMe(any()) } returns user.copy(name = "New Name")
        composeRule.onNodeWithText("Display Name").performTextReplacement("New Name")
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Save").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Save").assertIsDisplayed()
    }

    @Test
    fun settings_showsErrorBannerOnUpdateNameFailure() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Test User").fetchSemanticsNodes().isNotEmpty()
        }
        coEvery { apiService.updateMe(any()) } throws RuntimeException("Update failed")
        composeRule.onNodeWithText("Display Name").performTextReplacement("Bad Name")
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Save").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Save").performClick()
        coVerify(timeout = 3_000) { apiService.updateMe(any()) }
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Update failed").fetchSemanticsNodes().isNotEmpty()
        }
        // The banner is the first row of a scrolling column, and typing in the name and pressing
        // Save have scrolled it away -- further the more rows there are above Save (News, #736).
        composeRule.onNodeWithText("Update failed").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsChangePasswordSection() {
        navigateToSettings()
        // "Current password" is unique — the section header "Change Password" is
        // ambiguous (also matches the button label).
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Current password").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Current password").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsPasswordFields() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Current password").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Current password").performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText("New password").performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText("Confirm new password").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsDangerZoneSection() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Danger Zone").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Danger Zone").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsDeleteAccountButton() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Delete Account").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Delete Account").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsSpanishLocaleOption() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Español").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Español").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsRemindersSection() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Inspection Reminders").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Inspection Reminders").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsSaveReminderSettingsButton() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Save Reminder Settings").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Save Reminder Settings").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun settings_showsEmailReminderToggle() {
        // reminderEnabled = true in test fixture, so the email channel toggle should be visible
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Also notify me by email").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Also notify me by email")
            .performScrollTo()
            .assertIsDisplayed()
            .assertIsOff()
    }

    @Test
    fun settings_enablingEmailReminderIsSentOnSave() {
        coEvery { apiService.updateReminderSettings(any()) } returns reminderSettings.copy(reminderEmailEnabled = true)
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Also notify me by email").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Also notify me by email").performScrollTo().performClick()
        composeRule.onNodeWithText("Save Reminder Settings").performScrollTo().performClick()

        coVerify(timeout = 3_000) {
            apiService.updateReminderSettings(match { it.reminderEmailEnabled == true })
        }
    }

    @Test
    fun settings_reminderSeasonSpellsItselfOutAndOffersAllYear() {
        navigateToSettings()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Reminders from April to August.").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithTag("reminderAllYear").performScrollTo().performClick()
        composeRule.onNodeWithText("Reminders all year round.").performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText("From").assertDoesNotExist()
    }
}
