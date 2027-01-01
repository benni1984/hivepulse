package com.hivepulse.app

import android.content.Context
import android.os.Bundle
import android.widget.Toast
import androidx.annotation.StringRes
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.unit.dp
import com.hivepulse.app.ui.theme.Stone100
import com.hivepulse.app.ui.theme.Stone200
import com.hivepulse.app.ui.theme.Stone50
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.ui.platform.LocalConfiguration
import com.hivepulse.app.ui.common.usesSideRail
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.ui.Alignment
import com.hivepulse.app.ui.common.contentMaxWidth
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
import com.hivepulse.app.data.repository.SyncRepository
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch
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
private fun TabLabel(@StringRes id: Int) {
    val text = stringResource(id)
    // A word longer than its tab gets smaller letters before it gets cut off.
    var scale by remember(text) { mutableFloatStateOf(1f) }
    val style = LocalTextStyle.current
    Text(
        text          = text,
        maxLines      = 1,
        softWrap      = false,
        overflow      = TextOverflow.Ellipsis,
        style         = style.copy(fontSize = style.fontSize * scale, letterSpacing = style.letterSpacing * scale),
        onTextLayout  = { if (it.hasVisualOverflow && scale > 0.7f) scale -= 0.05f },
    )
}

private class MainTab(
    val selected: Boolean,
    val onClick: () -> Unit,
    val icon: @Composable () -> Unit,
    @androidx.annotation.StringRes val label: Int,
    val modifier: Modifier = Modifier,
)

private val barItemColors @Composable get() = NavigationBarItemDefaults.colors(
    selectedIconColor   = Amber500,
    selectedTextColor   = Amber500,
    indicatorColor      = Color(0x1FF59E0B),
    unselectedIconColor = Color(0xB3FFFFFF),
    unselectedTextColor = Color(0xB3FFFFFF),
)

private val railItemColors @Composable get() = NavigationRailItemDefaults.colors(
    selectedIconColor   = Amber500,
    selectedTextColor   = Amber500,
    indicatorColor      = Color(0x1FF59E0B),
    unselectedIconColor = Color(0xB3FFFFFF),
    unselectedTextColor = Color(0xB3FFFFFF),
)

@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    @Inject lateinit var tokenStore: TokenStore
    @Inject lateinit var onboardingStore: OnboardingStore
    @Inject lateinit var sessionEvents: SessionEvents
    @Inject lateinit var syncRepository: SyncRepository

    override fun onStart() {
        super.onStart()
        // Back in front: the local copy is brought up to date, if it is not fresh already.
        lifecycleScope.launch { runCatching { syncRepository.syncIfStale() } }
    }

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

                AskForNotifications(
                    signedInOnHome = currentRoute == Routes.APIARY_LIST && tokenStore.isLoggedIn,
                    store = onboardingStore,
                )

                TourHost(
                    onNavigate = { route ->
                        navController.navigate(route) {
                            launchSingleTop = true
                            popUpTo(navController.graph.startDestinationId) { saveState = true }
                        }
                    },
                    onFinished = { onboardingStore.markTourFinished(it) },
                ) {
                val goTo = { route: String ->
                    navController.navigate(route) {
                        launchSingleTop = true
                        popUpTo(navController.graph.startDestinationId) { saveState = true }
                    }
                }
                // Same order as the iPhone's tab bar: apiaries, scan, hornets, members, settings.
                // Settings lives here, not in the apiary list top bar; iOS has it as a tab too.
                val tabs = listOf(
                    MainTab(
                        selected = !isHornetSection && !isMembersSection && !isSettingsSection && !isScanSection,
                        onClick  = { goTo(if (tokenStore.isLoggedIn) Routes.APIARY_LIST else Routes.LOGIN) },
                        icon     = { Icon(Icons.Default.Hive, contentDescription = null) },
                        label    = R.string.tab_apiaries,
                    ),
                    MainTab(
                        selected = isScanSection,
                        onClick  = { goTo(Routes.QR_SCAN) },
                        icon     = { Icon(Icons.Default.QrCodeScanner, contentDescription = null) },
                        label    = R.string.tab_scan_short,
                        modifier = Modifier.testTag("scanTab").tourAnchor(TourAnchors.SCAN_TAB),
                    ),
                    MainTab(
                        selected = isHornetSection,
                        onClick  = { goTo(Routes.HORNET_HOME) },
                        icon     = { Icon(painterResource(R.drawable.ic_hornet), contentDescription = null) },
                        label    = R.string.tab_hornets,
                        modifier = Modifier.tourAnchor(TourAnchors.HORNETS_TAB),
                    ),
                    MainTab(
                        selected = isMembersSection,
                        onClick  = { goTo(Routes.MEMBERS) },
                        icon     = { Icon(Icons.Default.Groups, contentDescription = null) },
                        label    = R.string.tab_members,
                    ),
                    MainTab(
                        selected = isSettingsSection,
                        onClick  = { goTo(Routes.SETTINGS) },
                        icon     = { Icon(Icons.Default.Settings, contentDescription = null) },
                        label    = R.string.tab_settings,
                    ),
                )
                // A tablet gets the same five places in a rail along the left edge instead of a bar
                // along the bottom; a phone, and a tablet in a narrow split screen, keep the bar.
                val sideRail = usesSideRail(LocalConfiguration.current.screenWidthDp)
                // With the rail the bar's dark clock would sit on the dark green, so the rail starts
                // below the status bar and the page colour shows behind it.
                Row(Modifier.fillMaxSize().then(if (sideRail) Modifier.statusBarsPadding() else Modifier)) {
                    if (sideRail) {
                        NavigationRail(
                            containerColor = Forest900,
                            contentColor   = Color.White,
                            modifier       = Modifier.fillMaxHeight(),
                        ) {
                            Spacer(Modifier.weight(1f))
                            tabs.forEach { tab ->
                                NavigationRailItem(
                                    selected = tab.selected,
                                    onClick  = tab.onClick,
                                    icon     = tab.icon,
                                    label    = { TabLabel(tab.label) },
                                    colors   = railItemColors,
                                    modifier = tab.modifier,
                                )
                            }
                            Spacer(Modifier.weight(1f))
                        }
                    }
                Scaffold(
                    modifier = Modifier.weight(1f),
                    bottomBar = {
                        if (!sideRail) NavigationBar(
                            containerColor = Forest900,
                            contentColor   = Color.White,
                        ) {
                            tabs.forEach { tab ->
                                NavigationBarItem(
                                    selected = tab.selected,
                                    onClick  = tab.onClick,
                                    icon     = tab.icon,
                                    label    = { TabLabel(tab.label) },
                                    colors   = barItemColors,
                                    modifier = tab.modifier,
                                )
                            }
                        }
                    }
                ) { innerPadding ->
                    // On a tablet the phone layout is centred at a readable width instead of
                    // stretched over the whole window; maps and the camera keep all of it.
                    val maxWidth = contentMaxWidth(currentRoute, LocalConfiguration.current.screenWidthDp)
                    // Where the screen is narrower than the window it reads as one panel: a slightly
                    // darker ground beside it and a hairline on each edge, so the white top bar and
                    // the page do not stop in mid-air.
                    val panel = maxWidth != null && LocalConfiguration.current.screenWidthDp > maxWidth.value
                    Box(
                        modifier = Modifier.fillMaxSize().padding(innerPadding)
                            .then(if (panel) Modifier.background(Stone100) else Modifier),
                        contentAlignment = Alignment.TopCenter,
                    ) {
                        HivePulseNavGraph(
                            navController = navController,
                            modifier      = if (maxWidth != null) Modifier.widthIn(max = maxWidth).fillMaxSize()
                                .then(if (panel) Modifier.background(Stone50).drawBehind {
                                    drawLine(Stone200, Offset(0f, 0f), Offset(0f, size.height), 1.dp.toPx())
                                    drawLine(Stone200, Offset(size.width, 0f), Offset(size.width, size.height), 1.dp.toPx())
                                } else Modifier)
                                            else Modifier.fillMaxSize(),
                        )
                    }
                }
                }
                }
            }
        }
    }
}
