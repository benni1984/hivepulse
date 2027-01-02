package com.hivepulse.app.screen

import android.Manifest
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.hivepulse.app.R
import com.hivepulse.app.data.repository.HiveRepository
import com.hivepulse.app.ui.qr.QRScanScreen
import com.hivepulse.app.ui.qr.QRScanViewModel
import com.hivepulse.app.ui.theme.HivePulseTheme
import io.mockk.coEvery
import io.mockk.mockk
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import retrofit2.HttpException
import retrofit2.Response

/**
 * The scan screen opened again after a code HivePulse did not know (#894). The message stayed
 * and came back with every visit, also with no code in front of the camera and no network.
 */
@RunWith(AndroidJUnit4::class)
class QRScanScreenTest {

    @get:Rule val composeRule = createComposeRule()

    private val unknownCode =
        InstrumentationRegistry.getInstrumentation().targetContext.getString(R.string.scan_unknown_code)

    private val repo = mockk<HiveRepository>().also {
        coEvery { it.resolveQR(any()) } throws HttpException(Response.error<Any>(404, "{}".toResponseBody(null)))
    }

    /** The message is only drawn over the camera picture, so the screen needs the permission. */
    @Before
    fun allowTheCamera() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        instrumentation.uiAutomation.grantRuntimePermission(
            instrumentation.targetContext.packageName, Manifest.permission.CAMERA
        )
    }

    private fun scan(vm: QRScanViewModel) {
        composeRule.runOnUiThread { vm.resolve("gone", onLinked = {}, onUnlinked = {}) }
        composeRule.waitForIdle()
    }

    private fun open(vm: QRScanViewModel) {
        composeRule.setContent {
            HivePulseTheme { QRScanScreen(onHiveFound = {}, onUnlinked = {}, onBack = {}, vm = vm) }
        }
        composeRule.waitForIdle()
    }

    @Test
    fun a_newly_opened_scanner_does_not_show_an_earlier_message() {
        val vm = QRScanViewModel(repo)
        scan(vm)

        open(vm)

        composeRule.onNodeWithText(unknownCode).assertDoesNotExist()
    }

    @Test
    fun a_code_read_while_the_scanner_is_open_still_says_so() {
        val vm = QRScanViewModel(repo)
        open(vm)

        scan(vm)

        composeRule.onNodeWithText(unknownCode).assertIsDisplayed()
    }
}
