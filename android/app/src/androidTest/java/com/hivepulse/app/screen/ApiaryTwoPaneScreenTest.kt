package com.hivepulse.app.screen

import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithContentDescription
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.hivepulse.app.MainActivity
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.ApiaryOut
import com.hivepulse.app.data.api.HiveOut
import com.hivepulse.app.data.api.PaginatedResponse
import com.hivepulse.app.data.api.UserOut
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.di.NetworkModule
import dagger.hilt.android.testing.BindValue
import dagger.hilt.android.testing.HiltAndroidRule
import dagger.hilt.android.testing.HiltAndroidTest
import dagger.hilt.android.testing.UninstallModules
import io.mockk.coEvery
import io.mockk.mockk
import org.junit.Rule
import org.junit.Test
import org.junit.rules.ExternalResource
import org.junit.runner.RunWith
import retrofit2.Response
import javax.inject.Inject

/**
 * The apiary list with the open apiary beside it (#662), on a window wide enough for the rail.
 *
 * The CI emulator is a phone, so the display is made a tablet for the length of each test
 * (`wm size` and `wm density` from the shell, undone afterwards) before the activity starts.
 */
@HiltAndroidTest
@UninstallModules(NetworkModule::class)
@RunWith(AndroidJUnit4::class)
class ApiaryTwoPaneScreenTest {

    private val apiaries = listOf(
        ApiaryOut("id-1", "Honey Farm",   null, null, null, null, 0, false, "2024-01-01T00:00:00"),
        ApiaryOut("id-2", "Garden Hives", null, null, null, null, 0, false, "2024-02-01T00:00:00"),
    )

    @BindValue @JvmField
    val apiService: ApiService = mockk<ApiService>(relaxed = true).also {
        // No sync here: a relaxed mock would answer with an empty snapshot, and the screens
        // would then rightly show an empty local copy instead of what this test serves.
        coEvery { it.syncSnapshot(any()) } throws java.io.IOException("no sync in this test")
        coEvery { it.listApiaries(any(), any()) } returns PaginatedResponse(apiaries, 2, 1, 1)
        coEvery { it.getApiary("id-1") } returns apiaries[0]
        coEvery { it.listHives("id-1", any(), any()) } returns PaginatedResponse(emptyList<HiveOut>(), 0, 1, 1)
        coEvery { it.deleteApiary("id-1") } returns Response.success(Unit)
        coEvery { it.getMe() } returns UserOut("uid-1", "beekeeper@example.com", "Beekeeper", "en", "2024-01-01T00:00:00")
    }

    @Inject
    lateinit var tokenStore: TokenStore

    @get:Rule(order = 0)
    val hiltRule = HiltAndroidRule(this)

    @get:Rule(order = 1)
    val setupLoggedIn = object : ExternalResource() {
        override fun before() {
            hiltRule.inject()
            tokenStore.clear()
            tokenStore.accessToken = "test-access-token"
        }
    }

    @get:Rule(order = 2)
    val tablet = object : ExternalResource() {
        override fun before() {
            shell("wm size 1600x2560")
            shell("wm density 240")   // 1600 px / 1.5 = 1067 dp, past the 840 dp where the rail starts
        }
        override fun after() {
            shell("wm size reset")
            shell("wm density reset")
        }
        private fun shell(command: String) {
            val fd = InstrumentationRegistry.getInstrumentation().uiAutomation.executeShellCommand(command)
            java.io.FileInputStream(fd.fileDescriptor).use { it.readBytes() }   // wait for it to finish
        }
    }

    @get:Rule(order = 3)
    val composeRule = createAndroidComposeRule<MainActivity>()

    private fun waitForText(text: String) = composeRule.waitUntil(timeoutMillis = 10_000) {
        composeRule.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty()
    }

    private fun waitForNoText(text: String) = composeRule.waitUntil(timeoutMillis = 10_000) {
        composeRule.onAllNodesWithText(text).fetchSemanticsNodes().isEmpty()
    }

    @Test
    fun theOpenApiaryStandsBesideTheList() {
        waitForText("Honey Farm")
        composeRule.onNodeWithText("Choose an apiary").assertIsDisplayed()

        composeRule.onNodeWithText("Honey Farm").performClick()

        composeRule.waitUntil(timeoutMillis = 10_000) {
            composeRule.onAllNodesWithContentDescription("New Hive").fetchSemanticsNodes().isNotEmpty()
        }
        waitForNoText("Choose an apiary")
        // The list is still there, to the left of what was opened.
        composeRule.onNodeWithText("Garden Hives").assertIsDisplayed()
    }

    @Test
    fun anApiaryDeletedInTheListLeavesThePane() {
        waitForText("Honey Farm")
        composeRule.onNodeWithText("Honey Farm").performClick()
        composeRule.waitUntil(timeoutMillis = 10_000) {
            composeRule.onAllNodesWithContentDescription("New Hive").fetchSemanticsNodes().isNotEmpty()
        }

        // The first row is the open apiary; its bin, then the dialog's own button (the last "Delete").
        composeRule.onAllNodesWithContentDescription("Delete")[0].performClick()
        composeRule.onAllNodesWithText("Delete").let { it[it.fetchSemanticsNodes().size - 1] }.performClick()

        waitForText("Choose an apiary")
        composeRule.onAllNodesWithContentDescription("New Hive").assertCountEquals(0)
    }
}
