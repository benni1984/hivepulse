package com.hivepulse.app.screen

import com.hivepulse.app.ui.home.formatDay
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.MainActivity
import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.di.NetworkModule
import dagger.hilt.android.testing.*
import io.mockk.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.*
import org.junit.rules.ExternalResource
import org.junit.runner.RunWith
import javax.inject.Inject

@HiltAndroidTest
@UninstallModules(NetworkModule::class)
@RunWith(AndroidJUnit4::class)
class HiveDetailScreenTest {

    private val apiary = ApiaryOut("apiary-1", "Meadow", null, null, null, null, 1, false, "2024-01-01")
    private val hive   = HiveOut(
        id = "hive-1", qrToken = "qr-token-1", apiaryId = "apiary-1",
        name = "Hive Alpha", hiveType = "langstroth",
        latitude = null, longitude = null, acquisitionDate = null, notes = null,
        customFields = emptyMap(), initializedAt = "2024-01-01T00:00:00",
        lastInspectionAt = null, createdAt = "2024-01-01T00:00:00"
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
        coEvery { it.getHiveQr(any()) } returns byteArrayOf(1, 2, 3).toResponseBody("image/png".toMediaType())
    }

    @Inject lateinit var tokenStore: TokenStore

    @get:Rule(order = 0) val hiltRule    = HiltAndroidRule(this)
    @get:Rule(order = 1) val setupRule   = object : ExternalResource() {
        override fun before() { hiltRule.inject(); tokenStore.clear(); tokenStore.accessToken = "test-access-token" }
    }
    @get:Rule(order = 2) val composeRule = createAndroidComposeRule<MainActivity>()

    private fun navigateToHiveDetail() {
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("My Apiaries").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Meadow").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Hive Alpha").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Hive Alpha").performClick()
        // Not waited for by the "Inspections" header: with a last-visit card above the details the
        // header can sit below the fold of a small emulator, and a lazy list does not compose it.
        // The toolbar actions are disabled until the hive itself has loaded.
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodes(hasContentDescription("Edit hive") and isEnabled())
                .fetchSemanticsNodes().isNotEmpty()
        }
    }

    @Test
    fun hiveDetail_showsHiveNameInTopBar() {
        navigateToHiveDetail()
        composeRule.onNodeWithText("Hive Alpha").assertIsDisplayed()
    }

    @Test
    fun hiveDetail_showsHiveTypeInDetailsCard() {
        navigateToHiveDetail()
        composeRule.onNodeWithText("Langstroth").assertIsDisplayed()
    }

    @Test
    fun hiveDetail_showsEmptyInspectionsMessage() {
        navigateToHiveDetail()
        composeRule.onNodeWithText("No inspections recorded yet.").assertIsDisplayed()
    }

    @Test
    fun hiveDetail_showsInspectionDateWhenLoaded() {
        coEvery { apiService.listInspections(any(), any(), any()) } returns PaginatedResponse(
            listOf(inspection()), 1, 1, 1
        )
        navigateToHiveDetail()
        // Shown the way the reader writes a date, not as the wire spelling (2024-03-15), and in
        // the "Last visit" card as well as in the list below it.
        composeRule.onAllNodesWithText(formatDay("2024-03-15")).onFirst().assertIsDisplayed()
    }

    @Test
    fun hiveDetail_opensWithTheLastVisitAndItsNote() {
        coEvery { apiService.listInspections(any(), any(), any()) } returns PaginatedResponse(
            listOf(inspection(notes = "Queen laying well, add a super")), 1, 1, 1
        )
        navigateToHiveDetail()
        composeRule.onNodeWithTag("lastVisitCard").assertIsDisplayed()
        composeRule.onNodeWithText("Last visit").assertIsDisplayed()
        composeRule.onNodeWithText("Queen laying well, add a super").assertIsDisplayed()
    }

    @Test
    fun hiveDetail_hasNoLastVisitCardForAHiveWithoutInspections() {
        navigateToHiveDetail()
        composeRule.onNodeWithTag("lastVisitCard").assertDoesNotExist()
    }

    @Test
    fun hiveDetail_editButtonOpensPrefilledDialog() {
        navigateToHiveDetail()
        composeRule.onNodeWithContentDescription("Edit hive").performClick()
        composeRule.onNodeWithTag("hiveEditName").assertTextContains("Hive Alpha")
    }

    @Test
    fun hiveDetail_savingEditsUpdatesTheHive() {
        val sent = slot<HiveUpdateRequest>()
        coEvery { apiService.updateHive("hive-1", capture(sent)) } returns hive.copy(name = "Hive Beta")
        navigateToHiveDetail()

        composeRule.onNodeWithContentDescription("Edit hive").performClick()
        composeRule.onNodeWithTag("hiveEditName").performTextReplacement("Hive Beta")
        composeRule.onNodeWithTag("hiveEditSave").performClick()

        coVerify(timeout = 3_000) { apiService.updateHive("hive-1", any()) }
        Assert.assertEquals("Hive Beta", sent.captured.name)
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Hive Beta").fetchSemanticsNodes().isNotEmpty()
        }
    }

    // #647: the acquisition date used to be typed, in one spelling only (2025-03-01). A beekeeper
    // who wrote 01/03/2025 or 2025/03/01 got a red field and a disabled Save with no explanation.
    // It is chosen from a calendar now, so there is nothing to mistype.
    @Test
    fun hiveDetail_acquisitionDateIsChosenFromACalendarNotTyped() {
        navigateToHiveDetail()
        composeRule.onNodeWithContentDescription("Edit hive").performClick()

        composeRule.onNodeWithTag("hiveEditDate").assertHasClickAction()
        composeRule.onNodeWithTag("hiveEditDate").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("OK").fetchSemanticsNodes().isNotEmpty()
        }
    }

    @Test
    fun hiveDetail_aStoredAcquisitionDateSurvivesSaving() {
        val dated = hive.copy(acquisitionDate = "2025-03-01")
        coEvery { apiService.getHive(any()) } returns dated
        coEvery { apiService.listHives(any(), any(), any()) } returns PaginatedResponse(listOf(dated), 1, 1, 1)
        val sent = slot<HiveUpdateRequest>()
        coEvery { apiService.updateHive("hive-1", capture(sent)) } returns dated
        navigateToHiveDetail()

        composeRule.onNodeWithContentDescription("Edit hive").performClick()
        composeRule.onNodeWithTag("hiveEditDate").assertTextContains(formatDay("2025-03-01"), substring = true)
        composeRule.onNodeWithTag("hiveEditSave").performClick()

        coVerify(timeout = 3_000) { apiService.updateHive("hive-1", any()) }
        Assert.assertEquals("2025-03-01", sent.captured.acquisitionDate)
    }

    @Test
    fun hiveDetail_qrButtonNavigatesToQrScreen() {
        navigateToHiveDetail()
        composeRule.onNodeWithContentDescription("View QR Code").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("QR Code").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Hive Alpha").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Hive Alpha").assertIsDisplayed()
    }

    @Test
    fun hiveDetail_fabNavigatesToInspectionForm() {
        navigateToHiveDetail()
        composeRule.onNodeWithContentDescription("New Inspection").performClick()
        composeRule.waitUntil(5_000) {
            composeRule.onAllNodesWithText("Date").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("Date").assertIsDisplayed()
    }

    private fun inspection(notes: String? = null) = InspectionOut(
        id = "insp-1", hiveId = "hive-1", date = "2024-03-15",
        queenSeen = true, queenColor = null, broodFrames = 5, honeyFrames = 3,
        mood = "calm", populationStrength = null, varroaCount = 2,
        swarmCellsSeen = false, treatmentApplied = null, feedingDone = false,
        feedingType = null, weightKg = null, notes = notes,
        customFields = emptyMap(), createdAt = "2024-03-15T10:00:00"
    )
}
