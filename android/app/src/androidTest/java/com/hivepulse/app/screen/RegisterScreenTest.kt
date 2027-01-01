package com.hivepulse.app.screen

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.espresso.Espresso
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.MainActivity
import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.data.local.OnboardingStore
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
class RegisterScreenTest {

    @BindValue @JvmField
    val apiService: ApiService = mockk<ApiService>(relaxed = true).also {
        // No sync here: a relaxed mock would answer with an empty snapshot, and the screens
        // would then rightly show an empty local copy instead of what this test serves.
        coEvery { it.syncSnapshot(any()) } throws java.io.IOException("no sync in this test")
    }

    @Inject lateinit var tokenStore: TokenStore
    @Inject lateinit var onboardingStore: OnboardingStore

    @get:Rule(order = 0) val hiltRule    = HiltAndroidRule(this)
    @get:Rule(order = 1) val setupRule   = object : ExternalResource() {
        override fun before() { hiltRule.inject(); tokenStore.clear(); onboardingStore.hasSeenGuidedTour = true }
    }
    @get:Rule(order = 2) val composeRule = createAndroidComposeRule<MainActivity>()

    private fun navigateToRegister() {
        composeRule.onNodeWithText("Create an account").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Name").fetchSemanticsNodes().isNotEmpty()
        }
    }

    @Test
    fun registerScreen_displaysNameEmailPasswordFields() {
        navigateToRegister()
        composeRule.onNodeWithText("Name").assertIsDisplayed()
        composeRule.onNodeWithText("Email").assertIsDisplayed()
        composeRule.onNodeWithText("Password").assertIsDisplayed()
    }

    @Test
    fun registerScreen_createAccountButtonDisabledWhenFieldsEmpty() {
        navigateToRegister()
        composeRule.onNode(hasText("Create Account") and hasClickAction()).assertIsNotEnabled()
    }

    @Test
    fun registerScreen_showsErrorBannerOnRegisterFailure() {
        coEvery { apiService.register(any()) } throws RuntimeException("Email already taken")
        navigateToRegister()
        composeRule.onNodeWithText("Name").performTextReplacement("Alice")
        composeRule.onNodeWithText("Email").performTextReplacement("alice@example.com")
        composeRule.onNodeWithText("Password").performTextReplacement("Password123")
        Espresso.closeSoftKeyboard()
        composeRule.waitForIdle()
        composeRule.onNode(hasText("Create Account") and hasClickAction()).performClick()
        coVerify(timeout = 3_000) { apiService.register(any()) }
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Email already taken").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Email already taken").assertIsDisplayed()
    }

    @Test
    fun registerScreen_successNavigatesToApiaryList() {
        val user = UserOut("uid-1", "alice@example.com", "Alice", "en", "2024-01-01T00:00:00")
        coEvery { apiService.register(any()) } returns TokenResponse("access-token", "refresh-token", user)
        coEvery { apiService.listApiaries(any(), any()) } returns PaginatedResponse(emptyList(), 0, 1, 1)
        navigateToRegister()
        composeRule.onNodeWithText("Name").performTextReplacement("Alice")
        composeRule.onNodeWithText("Email").performTextReplacement("alice@example.com")
        composeRule.onNodeWithText("Password").performTextReplacement("Password123")
        Espresso.closeSoftKeyboard()
        composeRule.waitForIdle()
        composeRule.onNode(hasText("Create Account") and hasClickAction()).performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("My Apiaries").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("My Apiaries").assertIsDisplayed()
    }
}
