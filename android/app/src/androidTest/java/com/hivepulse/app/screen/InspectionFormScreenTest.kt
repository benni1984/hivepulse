package com.hivepulse.app.screen

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.MainActivity
import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.di.NetworkModule
import dagger.hilt.android.testing.*
import io.mockk.*
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.*
import org.junit.rules.ExternalResource
import org.junit.runner.RunWith
import retrofit2.HttpException
import retrofit2.Response
import javax.inject.Inject

@HiltAndroidTest
@UninstallModules(NetworkModule::class)
@RunWith(AndroidJUnit4::class)
class InspectionFormScreenTest {

    private val apiary = ApiaryOut("apiary-1", "Meadow", null, null, null, null, 1, false, "2024-01-01")
    private val hive   = HiveOut(
        id = "hive-1", qrToken = "qr-token-1", apiaryId = "apiary-1",
        name = "Hive Alpha", hiveType = "langstroth",
        latitude = null, longitude = null, acquisitionDate = null, notes = null,
        customFields = emptyMap(), initializedAt = "2024-01-01T00:00:00",
        lastInspectionAt = null, createdAt = "2024-01-01T00:00:00"
    )
    private val savedInspection = InspectionOut(
        id = "insp-new", hiveId = "hive-1", date = "2024-04-01",
        queenSeen = null, queenColor = null, broodFrames = null, honeyFrames = null,
        mood = null, populationStrength = null, varroaCount = null,
        swarmCellsSeen = null, treatmentApplied = null, feedingDone = null,
        feedingType = null, weightKg = null, notes = null,
        customFields = emptyMap(), createdAt = "2024-04-01T10:00:00"
    )

    @BindValue @JvmField
    val apiService: ApiService = mockk<ApiService>(relaxed = true).also {
        // No sync here: a relaxed mock would answer with an empty snapshot, and the screens
        // would then rightly show an empty local copy instead of what this test serves.
        coEvery { it.syncSnapshot(any()) } throws java.io.IOException("no sync in this test")
        coEvery { it.listApiaries(any(), any()) } returns PaginatedResponse(listOf(apiary), 1, 1, 1)
        coEvery { it.getApiary(any()) } returns apiary
        coEvery { it.listHives(any(), any(), any()) } returns PaginatedResponse(listOf(hive), 1, 1, 1)
        coEvery { it.getHive(any()) } returns hive
        coEvery { it.listInspections(any(), any(), any()) } returns PaginatedResponse(emptyList(), 0, 1, 1)
    }

    @Inject lateinit var tokenStore: TokenStore

    @get:Rule(order = 0) val hiltRule    = HiltAndroidRule(this)
    @get:Rule(order = 1) val setupRule   = object : ExternalResource() {
        override fun before() { hiltRule.inject(); tokenStore.clear(); tokenStore.accessToken = "test-access-token" }
    }
    @get:Rule(order = 2) val composeRule = createAndroidComposeRule<MainActivity>()

    private fun navigateToInspectionForm() {
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("My Apiaries").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Meadow").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Hive Alpha").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Hive Alpha").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Inspections").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithContentDescription("New Inspection").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Date").fetchSemanticsNodes().isNotEmpty()
        }
    }

    @Test
    fun inspectionForm_showsDateAndQueenSections() {
        navigateToInspectionForm()
        composeRule.onNodeWithText("Date").assertIsDisplayed()
        composeRule.onNodeWithText("Queen").assertIsDisplayed()
    }

    @Test
    fun inspectionForm_showsFramesAndColonySections() {
        navigateToInspectionForm()
        // Scroll into view first — the bottom nav bar added in Phase 5 reduces
        // visible height, pushing these sections off-screen without scrolling.
        composeRule.onNodeWithText("Frames").performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText("Colony").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun inspectionForm_broodFramesArePickedWithOneTapOnALargeButton() {
        val sent = slot<InspectionCreateRequest>()
        coEvery { apiService.createInspection(any(), capture(sent)) } returns savedInspection
        navigateToInspectionForm()

        // One tap on the number itself — no repeated taps on a small +/- control
        composeRule.onNodeWithTag("broodFrames8").performScrollTo().performClick()
        composeRule.onNodeWithTag("honeyFrames3").performScrollTo().performClick()
        composeRule.onNodeWithText("Save").performScrollTo().performClick()

        coVerify(timeout = 3_000) { apiService.createInspection(any(), any()) }
        Assert.assertEquals(8, sent.captured.broodFrames)
        Assert.assertEquals(3, sent.captured.honeyFrames)
    }

    @Test
    fun inspectionForm_tappingTheChosenNumberAgainClearsIt() {
        val sent = slot<InspectionCreateRequest>()
        coEvery { apiService.createInspection(any(), capture(sent)) } returns savedInspection
        navigateToInspectionForm()

        composeRule.onNodeWithTag("broodFrames8").performScrollTo().performClick()
        composeRule.onNodeWithTag("broodFrames8").performScrollTo().performClick()
        composeRule.onNodeWithText("Save").performScrollTo().performClick()

        coVerify(timeout = 3_000) { apiService.createInspection(any(), any()) }
        Assert.assertNull(sent.captured.broodFrames)
    }

    @Test
    fun inspectionForm_savesColonyStrengthAndVarroaAsWords() {
        val sent = slot<InspectionCreateRequest>()
        coEvery { apiService.createInspection(any(), capture(sent)) } returns savedInspection
        navigateToInspectionForm()

        composeRule.onNodeWithText("Strong").performScrollTo().performClick()
        composeRule.onNodeWithText("Varroa infestation").performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText("None").performScrollTo().performClick()
        composeRule.onNodeWithText("Save").performScrollTo().performClick()

        coVerify(timeout = 3_000) { apiService.createInspection(any(), any()) }
        Assert.assertEquals(3, sent.captured.populationStrength)
        Assert.assertEquals(0, sent.captured.varroaLevel)
    }

    @Test
    fun inspectionForm_queenColourIsADotWithoutCaption() {
        navigateToInspectionForm()
        composeRule.onNodeWithContentDescription("Blue").performScrollTo().assertIsDisplayed()
        composeRule.onAllNodesWithText("Blue").assertCountEquals(0)
    }

    @Test
    fun inspectionForm_saveButtonIsEnabledByDefault() {
        navigateToInspectionForm()
        composeRule.onNodeWithText("Save").performScrollTo().assertIsDisplayed()
    }

    @Test
    fun inspectionForm_saveSuccessNavigatesBackToHiveDetail() {
        coEvery { apiService.createInspection(any(), any()) } returns savedInspection
        navigateToInspectionForm()
        composeRule.onNodeWithText("Save").performScrollTo().performClick()
        coVerify(timeout = 3_000) { apiService.createInspection(any(), any()) }
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Inspections").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Inspections").assertIsDisplayed()
    }

    @Test
    fun inspectionForm_showsErrorBannerOnSaveFailure() {
        // A refusal: anything that may pass later is queued instead of shown (#868).
        val refusal = HttpException(Response.error<Any>(422, "bad".toResponseBody()))
        coEvery { apiService.createInspection(any(), any()) } throws refusal
        navigateToInspectionForm()
        composeRule.onNodeWithText("Save").performScrollTo().performClick()
        coVerify(timeout = 3_000) { apiService.createInspection(any(), any()) }
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText(refusal.message!!).fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText(refusal.message!!).performScrollTo().assertIsDisplayed()
    }
}
