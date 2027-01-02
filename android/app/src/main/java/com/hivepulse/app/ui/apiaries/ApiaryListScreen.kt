package com.hivepulse.app.ui.apiaries

import com.hivepulse.app.ui.sync.ReloadOnSync
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.hivepulse.app.R
import com.hivepulse.app.data.api.ApiaryOut
import com.hivepulse.app.data.api.isOwner
import com.hivepulse.app.ui.home.HomeSummaryViewModel
import com.hivepulse.app.ui.home.homeSummaryItems
import com.hivepulse.app.ui.sharing.InvitationsViewModel
import com.hivepulse.app.ui.sharing.invitationItems
import com.hivepulse.app.ui.sync.SyncStatusLine
import com.hivepulse.app.ui.sync.SyncStatusViewModel
import com.hivepulse.app.ui.common.ErrorBanner
import com.hivepulse.app.ui.feedback.FeedbackPromptCard
import com.hivepulse.app.ui.feedback.FeedbackPromptViewModel
import com.hivepulse.app.ui.common.LoadingScreen
import com.hivepulse.app.ui.theme.Amber500
import com.hivepulse.app.ui.theme.Amber600
import com.hivepulse.app.ui.theme.Stone200
import com.hivepulse.app.ui.onboarding.tourAnchor
import com.hivepulse.app.ui.onboarding.TourAnchors
import androidx.compose.foundation.lazy.itemsIndexed

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ApiaryListScreen(
    onApiaryClick: (String) -> Unit,
    onBatchClick: () -> Unit,
    onStatsClick: () -> Unit = {},
    onMovesClick: () -> Unit = {},
    onCalendarClick: () -> Unit = {},
    onHiveClick: (String) -> Unit = {},
    onNewsClick: () -> Unit = {},
    /** The apiary open in the detail pane of a tablet, marked in the list. */
    selectedId: String? = null,
    onSignInClick: () -> Unit = {},
    onNotUploadedClick: () -> Unit = {},
    sessionVm: com.hivepulse.app.ui.sync.SessionViewModel = hiltViewModel(),
    vm: ApiaryViewModel = hiltViewModel(),
    invitationsVm: InvitationsViewModel = hiltViewModel(),
    homeVm: HomeSummaryViewModel = hiltViewModel(),
    feedbackVm: FeedbackPromptViewModel = hiltViewModel(),
    newsVm: com.hivepulse.app.ui.news.NewsViewModel = hiltViewModel(),
    syncVm: SyncStatusViewModel = hiltViewModel(),
) {
    val syncStatus by syncVm.state.collectAsState()
    val sessionExpired by sessionVm.expired.collectAsState()
    val news by newsVm.state.collectAsState()
    val state by vm.state.collectAsState()
    ReloadOnSync(onChanged = { vm.load(); homeVm.load() })
    val home by homeVm.state.collectAsState()
    val invitations by invitationsVm.state.collectAsState()
    var showCreate by remember { mutableStateOf(false) }
    var showRedeem by remember { mutableStateOf(false) }
    // Coming back from another screen is when an invitation may have arrived.
    LaunchedEffect(Unit) { invitationsVm.load(); homeVm.load(); feedbackVm.refresh(); newsVm.load(); syncVm.load() }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(stringResource(R.string.screen_apiaries), style = MaterialTheme.typography.titleLarge) },
                actions = {
                    // Same order as the iPhone's toolbar: statistics, QR batches, moves map, beekeeping year.
                    // Scanning is a tab of the bottom bar on both.
                    IconButton(onClick = onStatsClick)    { Icon(Icons.Default.BarChart,     contentDescription = stringResource(R.string.screen_stats_overview)) }
                    IconButton(onClick = onBatchClick, modifier = Modifier.tourAnchor(TourAnchors.QR_BATCHES)) {
                        Icon(Icons.Default.Print, contentDescription = stringResource(R.string.tab_print))
                    }
                    IconButton(onClick = onMovesClick, modifier = Modifier.testTag("movesOverviewButton")
                        .tourAnchor(TourAnchors.MOVES_OVERVIEW)) {
                        Icon(Icons.Default.Map, contentDescription = stringResource(R.string.moves_overview_title))
                    }
                    IconButton(onClick = onCalendarClick, modifier = Modifier.testTag("beekeepingYearButton")
                        .tourAnchor(TourAnchors.BEEKEEPING_YEAR)) {
                        Icon(Icons.Default.CalendarMonth, contentDescription = stringResource(R.string.calendar_title))
                    }
                }
            )
        },
        floatingActionButton = {
            val newApiaryLabel = stringResource(R.string.action_new_apiary)
            ExtendedFloatingActionButton(
                onClick  = { showCreate = true },
                icon     = { Icon(Icons.Default.Add, contentDescription = null) },
                text     = { Text(newApiaryLabel) },
                containerColor = Amber500,
                contentColor   = MaterialTheme.colorScheme.onPrimary,
                modifier = Modifier.semantics { contentDescription = newApiaryLabel }
                    .tourAnchor(TourAnchors.NEW_APIARY),
            )
        }
    ) { padding ->
        Column(Modifier.padding(padding).fillMaxSize()) {
        if (sessionExpired) com.hivepulse.app.ui.sync.SessionExpiredCard(onSignInClick)
        Box(Modifier.weight(1f).fillMaxWidth()) {
            when {
                state.isLoading && state.apiaries.isEmpty() -> LoadingScreen()
                // A failed load is not "no apiaries yet": the banner below says what happened (#704).
                state.apiaries.isEmpty() && state.error == null && invitations.invitations.isEmpty() -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.padding(horizontal = 16.dp),
                    ) {
                        Icon(Icons.Default.Hive, contentDescription = null, Modifier.size(48.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(stringResource(R.string.empty_apiaries_title), style = MaterialTheme.typography.titleMedium)
                        Text(stringResource(R.string.action_new_apiary), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        // Here too, and not only over a full list: somebody who has kept the app
                        // for three days without naming a single colony is exactly the person
                        // worth asking why (#546).
                        news.banner?.let { entry ->
                            com.hivepulse.app.ui.news.NewsBannerCard(entry, onOpen = onNewsClick, onDismiss = { newsVm.dismissBanner(entry.id) })
                        }
                        if (feedbackVm.visible) {
                            FeedbackPromptCard(onAnswered = { feedbackVm.answered() })
                        }
                    }
                }
                else -> LazyColumn(
                    // Bottom padding leaves room for the floating action button over the last card
                    contentPadding = PaddingValues(start = 16.dp, top = 12.dp, end = 16.dp, bottom = 88.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    item { SyncStatusLine(syncStatus, onShowRefused = onNotUploadedClick) }
                    state.error?.takeIf { !showCreate }?.let { item { ErrorBanner(it) { vm.clearError() } } }
                    invitations.error?.let { item { ErrorBanner(it) { invitationsVm.clearError() } } }
                    if (invitations.linkInvalid) {
                        item { ErrorBanner(stringResource(R.string.invitation_invalid_link)) { invitationsVm.clearError() } }
                    }
                    invitationItems(
                        invitations.invitations,
                        onAccept  = { invitation -> invitationsVm.accept(invitation) { vm.load() } },
                        onDecline = { invitation -> invitationsVm.decline(invitation) },
                    )
                    // An important announcement (#736), above the question: it is news the
                    // beekeeper should read, the card below is only us asking.
                    news.banner?.let { entry ->
                        item {
                            com.hivepulse.app.ui.news.NewsBannerCard(entry, onOpen = onNewsClick, onDismiss = { newsVm.dismissBanner(entry.id) })
                        }
                    }
                    // Above the summary and below an invitation: an invitation is somebody
                    // waiting on an answer, this is only us asking for one (#546).
                    if (feedbackVm.visible) {
                        item { FeedbackPromptCard(onAnswered = { feedbackVm.answered() }) }
                    }
                    homeSummaryItems(
                        home,
                        onHiveClick = onHiveClick,
                        onMarkDone = { treatment -> homeVm.markDone(treatment) },
                        onDismissError = { homeVm.clearError() },
                    )
                    itemsIndexed(state.apiaries) { index, apiary ->
                        ApiaryCard(
                            apiary,
                            onClick = { onApiaryClick(apiary.id) },
                            onDelete = { vm.delete(apiary.id) },
                            selected = apiary.id == selectedId,
                            // Only the first row: pointing at all of them would say nothing.
                            tourAnchorId = if (index == 0) TourAnchors.APIARY_OPEN else null,
                        )
                    }
                }
            }
            // The other way an apiary gets into this list, on the same line as the first one
            // (#553). It was the last item of the LazyColumn before: a beekeeper with twelve
            // apiaries scrolled past all twelve to reach a rare recovery action, and arrived
            // between the floating button and the bottom bar. Here it needs no scrolling, and
            // the two controls divide the bottom line instead of stacking in it.
            RedeemInvitationLink(
                onClick = { showRedeem = true },
                modifier = Modifier.align(Alignment.BottomStart).padding(16.dp),
            )
        }
        }
    }

    if (showRedeem) {
        var pasted by remember { mutableStateOf("") }
        AlertDialog(
            onDismissRequest = { showRedeem = false },
            title = { Text(stringResource(R.string.invitation_redeem_title)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(stringResource(R.string.invitation_redeem_message))
                    OutlinedTextField(
                        value = pasted,
                        onValueChange = { pasted = it },
                        label = { Text(stringResource(R.string.invitation_redeem_field)) },
                        modifier = Modifier.fillMaxWidth().testTag("redeemField"),
                    )
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        invitationsVm.redeem(pasted) { vm.load(); invitationsVm.load() }
                        showRedeem = false
                    },
                    enabled = pasted.isNotBlank(),
                    modifier = Modifier.testTag("redeemConfirm"),
                ) { Text(stringResource(R.string.invitation_redeem_button)) }
            },
            dismissButton = { TextButton(onClick = { showRedeem = false }) { Text(stringResource(R.string.action_cancel)) } },
        )
    }

    if (showCreate) {
        ApiaryFormDialog(
            onConfirm = { name, desc, lat, lon, addr, isPublic ->
                vm.create(name, desc, lat, lon, addr, isPublic) { showCreate = false }
            },
            onDismiss = { vm.clearError(); showCreate = false },
            error = state.error,
        )
    }
}

/**
 * Invitations to an existing account just show up above the list. A link is only needed for one made to an
 * address that had no account and who signed up with a password; the website takes the link by itself.
 */
@Composable
private fun RedeemInvitationLink(onClick: () -> Unit, modifier: Modifier = Modifier) {
    // A round amber button with an icon, the same in every language; the words live on as the
    // content description, which is what a screen reader and the tests read.
    val label = stringResource(R.string.invitation_redeem_title)
    FloatingActionButton(
        onClick = onClick,
        shape = CircleShape,
        containerColor = Amber500,
        contentColor = MaterialTheme.colorScheme.onPrimary,
        modifier = modifier.testTag("redeemInvitationButton"),
    ) {
        Icon(Icons.Default.PersonAdd, contentDescription = label)
    }
}

@Composable
private fun ApiaryCard(
    apiary: ApiaryOut,
    onClick: () -> Unit,
    onDelete: () -> Unit,
    tourAnchorId: String? = null,
    selected: Boolean = false,
) {
    var showDeleteConfirm by remember { mutableStateOf(false) }

    Card(
        modifier  = Modifier.fillMaxWidth().clickable(onClick = onClick)
            .let { if (tourAnchorId != null) it.tourAnchor(tourAnchorId) else it },
        shape     = MaterialTheme.shapes.large,
        colors    = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border    = if (selected) BorderStroke(2.dp, Amber500) else BorderStroke(1.dp, Stone200),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 72.dp)
                .padding(horizontal = 16.dp, vertical = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            // Amber hive icon
            Box(
                modifier = Modifier
                    .size(44.dp)
                    .padding(end = 4.dp),
                contentAlignment = Alignment.Center,
            ) {
                Icon(Icons.Default.Hive, contentDescription = null,
                    modifier = Modifier.size(36.dp), tint = Amber500)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text(apiary.name, style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.SemiBold))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("${apiary.hiveCount} ${stringResource(if (apiary.hiveCount == 1) R.string.label_hive else R.string.label_hives)}",
                        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    apiary.address?.let {
                        Text("· $it", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
                if (!apiary.isOwner && apiary.ownerName != null) {
                    Text(
                        stringResource(
                            if (apiary.access == "partial") R.string.label_partial_by else R.string.label_shared_by,
                            apiary.ownerName,
                        ),
                        style = MaterialTheme.typography.bodySmall,
                        color = Amber500,
                    )
                }
            }
            // Only the owner deletes: the server would refuse anybody else.
            if (apiary.isOwner) {
                IconButton(onClick = { showDeleteConfirm = true }, modifier = Modifier.size(48.dp)) {
                    Icon(Icons.Default.Delete, stringResource(R.string.action_delete), tint = MaterialTheme.colorScheme.error)
                }
            }
        }
    }

    if (showDeleteConfirm) {
        val hasHives = apiary.hiveCount > 0
        AlertDialog(
            onDismissRequest = { showDeleteConfirm = false },
            title   = { Text(stringResource(R.string.action_delete)) },
            text    = {
                Text(if (hasHives)
                    stringResource(R.string.alert_delete_apiary_has_hives, apiary.name, apiary.hiveCount)
                else stringResource(R.string.alert_delete_apiary, apiary.name))
            },
            confirmButton = {
                TextButton(
                    onClick = { onDelete(); showDeleteConfirm = false },
                    enabled = !hasHives,
                ) { Text(stringResource(R.string.action_delete), color = if (!hasHives) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.38f)) }
            },
            dismissButton = { TextButton(onClick = { showDeleteConfirm = false }) { Text(stringResource(R.string.action_cancel)) } }
        )
    }
}
