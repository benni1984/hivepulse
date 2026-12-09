package com.hivepulse.app

import android.content.Context
import android.os.Bundle
import android.widget.Toast
import androidx.annotation.StringRes
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Groups
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Hive
import androidx.compose.material.icons.filled.QrCodeScanner
import androidx.compose.ui.res.painterResource
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.hivepulse.app.data.local.AppLanguage
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.data.session.SessionEvents
import com.hivepulse.app.ui.navigation.HivePulseNavGraph
import com.hivepulse.app.ui.navigation.Routes
import com.hivepulse.app.ui.theme.Amber500
import com.hivepulse.app.ui.theme.Forest900
import com.hivepulse.app.ui.theme.HivePulseTheme
import com.hivepulse.app.R
import dagger.hilt.android.AndroidEntryPoint
import javax.inject.Inject
import com.hivepulse.app.ui.onboarding.tourAnchor
import com.hivepulse.app.ui.onboarding.TourHost
import com.hivepulse.app.ui.onboarding.TourAnchors
import com.hivepulse.app.data.local.OnboardingStore

/**
 * A bottom tab label, on one line (#598).
 *
 * German is the case that was reported from the closed test: `Bienenstände` and
 * `Einstellungen` wrapped after the second-to-last letter and the first line was then cut off
 * at the screen edge, so the bar showed two broken words next to three intact ones. The
 * wording cannot give way -- `CLAUDE.md` ("Same navigation on Android and iOS") and
 * `check_tab_labels` in `scripts/check_i18n.py` require both apps to read alike -- so the
 * layout does: one line, and an ellipsis where a word is longer than its tab.
 *
 * It is a composable of its own so a sixth tab cannot be added without it.
 * `BottomTabLabelsTest` renders the bar in German, Polish and Spanish and reads the line count
 * back out of Compose's own text layout.
 */
@Composable
private fun TabLabel(@StringRes id: Int) = Text(
    text     = stringResource(id),
    maxLines = 1,
    overflow = TextOverflow.Ellipsis,
)

@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    @Inject lateinit var tokenStore: TokenStore
    @Inject lateinit var onboardingStore: OnboardingStore
    @Inject lateinit var sessionEvents: SessionEvents

    // Android 12 and older have no language per app; there it is applied here.
    override fun attachBaseContext(newBase: Context) {
        super.attachBaseContext(AppLanguage.wrap(newBase))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            HivePulseTheme {
                val navController = rememberNavController()
                val backStackEntry by navController.currentBackStackEntryAsState()
                val currentRoute = backStackEntry?.destination?.route ?: ""
                val isHornetSection  = currentRoute.startsWith("hornet")
                val isMembersSection = currentRoute == Routes.MEMBERS
                val isSettingsSection = currentRoute == Routes.SETTINGS
                val isScanSection    = currentRoute == Routes.QR_SCAN

                // The session can end while the app is open: after thirty days the server stops
                // accepting the refresh token, and until #467 that showed as an alert about
                // credentials over an empty apiary list, with no way out but Settings. The tokens
                // are already gone by the time this arrives; what is left is to say so and go
                // back to the form. The offline data stays - the same beekeeper is usually about
                // to sign back in (#469).
                val context = LocalContext.current
                LaunchedEffect(Unit) {
                    sessionEvents.expired.collect {
                        Toast.makeText(context, R.string.session_expired, Toast.LENGTH_LONG).show()
                        navController.navigate(Routes.LOGIN) { popUpTo(0) { inclusive = true } }
                    }
                }

                TourHost(
                    onNavigate = { route ->
                        navController.navigate(route) {
                            launchSingleTop = true
                            popUpTo(navController.graph.startDestinationId) { saveState = true }
                        }
                    },
                    onFinished = { onboardingStore.markTourFinished(it) },
                ) {
                Scaffold(
                    bottomBar = {
                        NavigationBar(
                            containerColor = Forest900,
                            contentColor   = Color.White,
                        ) {
                            val itemColors = NavigationBarItemDefaults.colors(
                                selectedIconColor   = Amber500,
                                selectedTextColor   = Amber500,
                                indicatorColor      = Color(0x1FF59E0B),
                                unselectedIconColor = Color(0xB3FFFFFF),
                                unselectedTextColor = Color(0xB3FFFFFF),
                            )
                            NavigationBarItem(
                                selected = !isHornetSection && !isMembersSection && !isSettingsSection && !isScanSection,
                                onClick  = {
                                    val dest = if (tokenStore.isLoggedIn) Routes.APIARY_LIST else Routes.LOGIN
                                    navController.navigate(dest) {
                                        launchSingleTop = true
                                        popUpTo(navController.graph.startDestinationId) { saveState = true }
                                    }
                                },
                                icon   = { Icon(Icons.Default.Hive, contentDescription = null) },
                                label  = { TabLabel(R.string.tab_apiaries) },
                                colors = itemColors,
                            )
                            // Same order as the iPhone's tab bar: apiaries, scan, hornets, members, settings.
                            NavigationBarItem(
                                selected = isScanSection,
                                onClick  = {
                                    navController.navigate(Routes.QR_SCAN) {
                                        launchSingleTop = true
                                        popUpTo(navController.graph.startDestinationId) { saveState = true }
                                    }
                                },
                                icon   = { Icon(Icons.Default.QrCodeScanner, contentDescription = null) },
                                label  = { TabLabel(R.string.tab_scan_short) },
                                colors = itemColors,
                                modifier = Modifier.testTag("scanTab").tourAnchor(TourAnchors.SCAN_TAB),
                            )
                            NavigationBarItem(
                                selected = isHornetSection,
                                onClick  = {
                                    navController.navigate(Routes.HORNET_HOME) {
                                        launchSingleTop = true
                                        popUpTo(navController.graph.startDestinationId) { saveState = true }
                                    }
                                },
                                icon   = { Icon(painterResource(R.drawable.ic_hornet), contentDescription = null) },
                                label  = { TabLabel(R.string.tab_hornets) },
                                colors = itemColors,
                                modifier = Modifier.tourAnchor(TourAnchors.HORNETS_TAB),
                            )
                            NavigationBarItem(
                                selected = isMembersSection,
                                onClick  = {
                                    navController.navigate(Routes.MEMBERS) {
                                        launchSingleTop = true
                                        popUpTo(navController.graph.startDestinationId) { saveState = true }
                                    }
                                },
                                icon   = { Icon(Icons.Default.Groups, contentDescription = null) },
                                label  = { TabLabel(R.string.tab_members) },
                                colors = itemColors,
                            )
                            // Settings lives here, not in the apiary list top bar — that row had four
                            // icons and felt crowded; iOS has it as a tab too.
                            NavigationBarItem(
                                selected = isSettingsSection,
                                onClick  = {
                                    navController.navigate(Routes.SETTINGS) {
                                        launchSingleTop = true
                                        popUpTo(navController.graph.startDestinationId) { saveState = true }
                                    }
                                },
                                icon   = { Icon(Icons.Default.Settings, contentDescription = null) },
                                label  = { TabLabel(R.string.tab_settings) },
                                colors = itemColors,
                            )
                        }
                    }
                ) { innerPadding ->
                    HivePulseNavGraph(
                        navController = navController,
                        modifier      = Modifier.padding(innerPadding),
                    )
                }
                }
            }
        }
    }
}
