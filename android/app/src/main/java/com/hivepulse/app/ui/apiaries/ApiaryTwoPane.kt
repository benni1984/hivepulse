package com.hivepulse.app.ui.apiaries

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.VerticalDivider
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.runtime.getValue
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.hivepulse.app.R
import com.hivepulse.app.ui.hives.HiveDetailScreen
import com.hivepulse.app.ui.navigation.Routes

/** The detail pane's own start: nothing chosen yet. */
internal const val PANE_EMPTY = "pane_empty"

/** Width of the list beside the detail pane. */
private val LIST_PANE_WIDTH = 360.dp

/**
 * True when the apiary open in the pane has left the list: it was listed and is not any more
 * (deleted from the list beside it). An apiary that was never listed — the list still loading, or
 * failed — does not count, so the pane is not emptied by a list that has not arrived yet.
 */
internal fun paneSelectionGone(selectedId: String?, wasListed: Boolean, listedIds: List<String>): Boolean =
    selectedId != null && wasListed && selectedId !in listedIds

/**
 * The apiary list with the open apiary beside it, for a window wide enough to hold both.
 *
 * Only the layout is new: the list is the phone's list and the pane shows the phone's apiary and
 * hive pages, each with the view model it always had. The pane is a small `NavHost` of its own
 * (empty, apiary, hive) so a tap on a hive opens it in the pane and Back returns to the apiary,
 * while everything past that — a visit, statistics, sharing, the move form — opens full window on
 * the app's own [navController], exactly as on a phone.
 */
@Composable
fun ApiaryTwoPane(
    navController: NavHostController,
    onBatchClick: () -> Unit,
    onStatsClick: () -> Unit,
    onMovesClick: () -> Unit,
    onCalendarClick: () -> Unit,
    listVm: ApiaryViewModel = hiltViewModel(),
) {
    val paneNav = rememberNavController()
    var selectedApiary by rememberSaveable { mutableStateOf<String?>(null) }
    var wasListed by remember { mutableStateOf(false) }
    val listState by listVm.state.collectAsState()

    // The list beside the pane is the same view model, so an apiary deleted there leaves it here.
    LaunchedEffect(listState.apiaries, selectedApiary) {
        val ids = listState.apiaries.map { it.id }
        if (selectedApiary in ids) wasListed = true
        else if (paneSelectionGone(selectedApiary, wasListed, ids)) {
            selectedApiary = null
            wasListed = false
            paneNav.popBackStack(PANE_EMPTY, inclusive = false)
        }
    }

    val openApiary: (String) -> Unit = { id ->
        wasListed = false
        selectedApiary = id
        paneNav.navigate("apiary_detail/$id") { popUpTo(PANE_EMPTY) }
    }
    val openHive: (String) -> Unit = { id -> paneNav.navigate("hive_detail/$id") }

    Row(Modifier.fillMaxSize()) {
        Box(Modifier.width(LIST_PANE_WIDTH).fillMaxHeight()) {
            ApiaryListScreen(
                onApiaryClick   = openApiary,
                onBatchClick    = onBatchClick,
                onStatsClick    = onStatsClick,
                onMovesClick    = onMovesClick,
                onCalendarClick = onCalendarClick,
                onHiveClick     = openHive,
                onNewsClick     = { navController.navigate(com.hivepulse.app.ui.navigation.Routes.NEWS) },
                selectedId      = selectedApiary,
                onSignInClick   = { navController.navigate(com.hivepulse.app.ui.navigation.Routes.LOGIN) },
                onNotUploadedClick = { navController.navigate(com.hivepulse.app.ui.navigation.Routes.NOT_UPLOADED) },
            )
        }
        VerticalDivider()
        Box(Modifier.weight(1f).fillMaxHeight()) {
            NavHost(paneNav, startDestination = PANE_EMPTY, modifier = Modifier.fillMaxSize()) {
                composable(PANE_EMPTY) { NothingChosen() }
                composable(
                    Routes.APIARY_DETAIL,
                    arguments = listOf(navArgument("apiaryId") { type = NavType.StringType }),
                ) { back ->
                    val id = back.arguments!!.getString("apiaryId")!!
                    ApiaryDetailScreen(
                        apiaryId          = id,
                        onHiveClick       = openHive,
                        onBack            = {},
                        showBack          = false,
                        onFieldsClick     = { navController.navigate("field_definitions?apiaryId=$id") },
                        onShareClick      = { navController.navigate("sharing/apiary/$id") },
                        onMoveClick       = { navController.navigate("move_hives/$id") },
                        onTreatmentsClick = { navController.navigate("treatments/apiary/$id") },
                    )
                }
                composable(
                    Routes.HIVE_DETAIL,
                    arguments = listOf(navArgument("hiveId") { type = NavType.StringType }),
                ) { back ->
                    HiveDetailScreen(
                        hiveId            = back.arguments!!.getString("hiveId")!!,
                        onInspectionClick = { inspId, hiveId -> navController.navigate("inspection_detail/$inspId/$hiveId") },
                        onAddInspection   = { hiveId -> navController.navigate("inspection_form/$hiveId?inspectionId=") },
                        onStatsClick      = { hiveId -> navController.navigate("hive_stats/$hiveId") },
                        onQrClick         = { hiveId -> navController.navigate("hive_qr/$hiveId") },
                        onShareClick      = { hiveId -> navController.navigate("sharing/hive/$hiveId") },
                        onMovesClick      = { hiveId -> navController.navigate("hive_moves/$hiveId") },
                        onMoveHiveClick   = { hiveId, apiaryId -> navController.navigate("move_hives/$apiaryId?hiveId=$hiveId") },
                        onTreatmentsClick = { hiveId -> navController.navigate("treatments/hive/$hiveId") },
                        onBack            = { paneNav.popBackStack() },
                    )
                }
            }
        }
    }
}

@Composable
private fun NothingChosen() {
    Column(
        Modifier.fillMaxSize().padding(32.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(
            stringResource(R.string.pane_pick_apiary),
            style = MaterialTheme.typography.titleMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
        )
    }
}
