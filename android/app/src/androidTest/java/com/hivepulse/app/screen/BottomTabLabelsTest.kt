package com.hivepulse.app.screen

import android.app.LocaleManager
import android.content.Context
import android.os.Build
import android.os.LocaleList
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.text.TextLayoutResult
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.hivepulse.app.MainActivity
import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.local.AppLanguage
import com.hivepulse.app.data.local.OnboardingStore
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.di.NetworkModule
import dagger.hilt.android.testing.BindValue
import dagger.hilt.android.testing.HiltAndroidRule
import dagger.hilt.android.testing.HiltAndroidTest
import dagger.hilt.android.testing.UninstallModules
import io.mockk.coEvery
import io.mockk.mockk
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.rules.ExternalResource
import org.junit.runner.RunWith
import javax.inject.Inject

/**
 * The five bottom tab labels have to fit on one line, in every language (#598).
 *
 * German is the case that was reported from the closed test: `Bienenstände` and
 * `Einstellungen` wrapped after the second-to-last letter and the first line was cut off at
 * the screen edge. Polish and Spanish carry the next longest words and are checked with it.
 *
 * The wording itself is fixed — `CLAUDE.md` ("Same navigation on Android and iOS") and
 * `check_tab_labels` in `scripts/check_i18n.py` require both apps to read alike — so the fix
 * is the layout, not a shorter word. Truncation with an ellipsis is acceptable; a broken word
 * is not.
 *
 * The activity is launched inside each test, after the language is set, which is why this uses
 * `createEmptyComposeRule` instead of `createAndroidComposeRule`.
 */
@HiltAndroidTest
@UninstallModules(NetworkModule::class)
@RunWith(AndroidJUnit4::class)
class BottomTabLabelsTest {

    @BindValue @JvmField
    val apiService: ApiService = mockk<ApiService>(relaxed = true).also {
        // No sync here: a relaxed mock would answer with an empty snapshot, and the screens
        // would then rightly show an empty local copy instead of what this test serves.
        coEvery { it.syncSnapshot(any()) } throws java.io.IOException("no sync in this test")
    }

    @Inject lateinit var tokenStore: TokenStore
    @Inject lateinit var onboardingStore: OnboardingStore

    @get:Rule(order = 0)
    val hiltRule = HiltAndroidRule(this)

    @get:Rule(order = 1)
    val prepare = object : ExternalResource() {
        override fun before() {
            hiltRule.inject()
            tokenStore.clear()
            onboardingStore.hasSeenGuidedTour = true  // the tour has its own test (TourScreenTest)
        }
    }

    @get:Rule(order = 2)
    val composeRule = createEmptyComposeRule()

    private val context: Context get() = ApplicationProvider.getApplicationContext()

    @After
    fun restoreSystemLanguage() {
        if (Build.VERSION.SDK_INT >= 33) {
            context.getSystemService(LocaleManager::class.java).applicationLocales =
                LocaleList.getEmptyLocaleList()
        } else {
            context.getSharedPreferences("app_language", Context.MODE_PRIVATE)
                .edit().remove("tag").apply()
        }
    }

    /** The label's own layout, as Compose measured it on this screen. */
    private fun layoutOf(label: String): TextLayoutResult {
        val node = composeRule.onNodeWithText(label).fetchSemanticsNode()
        val layouts = mutableListOf<TextLayoutResult>()
        val action = node.config[SemanticsActions.GetTextLayoutResult].action
            ?: error("no text layout for \"$label\"")
        action(layouts)
        return layouts.first()
    }

    private fun assertTabsFitOnOneLine(language: String, vararg labels: String) {
        AppLanguage.apply(context, language)
        ActivityScenario.launch(MainActivity::class.java).use {
            // The first label proves the language took effect; without it an English
            // emulator would pass this test without ever rendering the long words.
            composeRule.waitUntil(timeoutMillis = 10_000) {
                composeRule.onAllNodesWithText(labels.first()).fetchSemanticsNodes().isNotEmpty()
            }
            labels.forEach { label ->
                assertEquals(
                    "the $language tab label \"$label\" is laid out on more than one line",
                    1,
                    layoutOf(label).lineCount,
                )
                assertEquals(
                    "the $language tab label \"$label\" is cut off",
                    false,
                    layoutOf(label).isLineEllipsized(0),
                )
            }
        }
    }

    @Test
    fun german_tab_labels_stay_on_one_line() = assertTabsFitOnOneLine(
        "de", "Bienenstände", "Scannen", "Hornissen", "Mitglieder", "Einstellungen",
    )

    @Test
    fun polish_tab_labels_stay_on_one_line() = assertTabsFitOnOneLine(
        "pl", "Pasieki", "Skanuj", "Szerszenie", "Członkowie", "Ustawienia",
    )

    @Test
    fun spanish_tab_labels_stay_on_one_line() = assertTabsFitOnOneLine(
        "es", "Colmenares", "Escanear", "Avispones", "Miembros", "Ajustes",
    )
}
