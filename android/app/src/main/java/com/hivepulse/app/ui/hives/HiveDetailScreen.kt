package com.hivepulse.app.ui.hives

import com.hivepulse.app.ui.sync.ReloadOnSync
import com.hivepulse.app.ui.common.displayMessage
import com.hivepulse.app.ui.home.formatDay
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.automirrored.filled.EventNote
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
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.R
import com.hivepulse.app.data.api.HiveOut
import com.hivepulse.app.data.api.HiveUpdateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.api.isOwner
import com.hivepulse.app.data.repository.HiveRepository
import com.hivepulse.app.data.repository.isPending
import com.hivepulse.app.data.repository.InspectionRepository
import com.hivepulse.app.data.sync.SyncScheduler
import com.hivepulse.app.ui.common.ErrorBanner
import com.hivepulse.app.ui.common.InfoRow
import com.hivepulse.app.ui.common.LoadingScreen
import com.hivepulse.app.ui.common.SectionHeader
import com.hivepulse.app.ui.inspections.InspectionSummary
import com.hivepulse.app.ui.inspections.moodLabelRes
import com.hivepulse.app.ui.inspections.varroaLabelRes
import com.hivepulse.app.ui.theme.Amber500
import com.hivepulse.app.ui.theme.Stone200
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject
import androidx.compose.runtime.LaunchedEffect
import com.hivepulse.app.ui.onboarding.tourAnchor
import com.hivepulse.app.ui.onboarding.TourAnchors

data class HiveDetailState(
    val hive: HiveOut? = null,
    val inspections: List<InspectionOut> = emptyList(),
    val isLoading: Boolean = false,
    val error: String? = null,
)

@HiltViewModel
class HiveDetailViewModel @Inject constructor(
    savedState: SavedStateHandle,
    private val hiveRepo: HiveRepository,
    private val inspRepo: InspectionRepository,
    private val syncScheduler: SyncScheduler,
) : ViewModel() {
    val hiveId = savedState.get<String>("hiveId")!!
    private val _state = MutableStateFlow(HiveDetailState())
    val state = _state.asStateFlow()

    fun load() = viewModelScope.launch {
        _state.update { it.copy(isLoading = true) }
        runCatching {
            val hive  = hiveRepo.get(hiveId)
            val insps = inspRepo.list(hiveId).items
            _state.update { it.copy(isLoading = false, hive = hive, inspections = insps) }
        }.onFailure { e -> _state.update { it.copy(isLoading = false, error = e.displayMessage()) } }
    }

    fun deleteInspection(id: String) = viewModelScope.launch {
        runCatching { inspRepo.delete(id) }
            .onSuccess { queued ->
                if (queued) syncScheduler.requestSync()
                _state.update { it.copy(inspections = it.inspections.filter { i -> i.id != id }) }
            }
            .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
    }

    /** Saves the edited hive details (PUT /hives/{id}); blank notes clear them. */
    fun updateHive(name: String, hiveType: String, acquisitionDate: String?, notes: String?) = viewModelScope.launch {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) return@launch
        runCatching {
            hiveRepo.update(hiveId, HiveUpdateRequest(
                apiaryId = null, name = trimmed, hiveType = hiveType,
                latitude = null, longitude = null,
                acquisitionDate = acquisitionDate?.trim()?.ifBlank { null },
                notes = notes?.trim() ?: "", customFields = null,
            ))
        }.onSuccess { hive -> _state.update { it.copy(hive = hive) } }
         .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
    }

    fun clearError() = _state.update { it.copy(error = null) }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HiveDetailScreen(
    hiveId: String,
    onInspectionClick: (String, String) -> Unit,
    /** A visit that still waits for its upload opens straight in the form: (hiveId, id). */
    onEditWaiting: (String, String) -> Unit = { _, _ -> },
    onAddInspection: (String) -> Unit,
    onStatsClick: (String) -> Unit,
    onQrClick: (String) -> Unit,
    onBack: () -> Unit,
    onShareClick: (String) -> Unit = {},
    onMovesClick: (String) -> Unit = {},
    /** The hive and its apiary: opens the move form with this hive ticked. */
    onMoveHiveClick: (String, String) -> Unit = { _, _ -> },
    onTreatmentsClick: (String) -> Unit = {},
    vm: HiveDetailViewModel = hiltViewModel()
) {
    val state by vm.state.collectAsState()
    ReloadOnSync(onChanged = { vm.load() })
    var showEdit by remember { mutableStateOf(false) }
    var discarding by remember { mutableStateOf<String?>(null) }

    // A waiting visit exists only on this phone, so one tap is not enough to lose it.
    discarding?.let { id ->
        AlertDialog(
            onDismissRequest = { discarding = null },
            text = { Text(stringResource(R.string.not_uploaded_discard_confirm)) },
            confirmButton = {
                TextButton(
                    onClick = { discarding = null; vm.deleteInspection(id) },
                    modifier = Modifier.testTag("confirmDiscard"),
                ) { Text(stringResource(R.string.not_uploaded_discard)) }
            },
            dismissButton = {
                TextButton(onClick = { discarding = null }) { Text(stringResource(R.string.action_cancel)) }
            },
        )
    }

    // The ViewModel survives while the inspection form is open (it belongs to this
    // navigation entry), but the composable is recreated when the user comes back — so
    // loading here is what makes a visit just recorded appear, online or queued offline.
    LaunchedEffect(hiveId) { vm.load() }

    if (showEdit) {
        state.hive?.let { hive ->
            HiveEditDialog(
                hive = hive,
                onDismiss = { showEdit = false },
                onSave = { name, type, date, notes ->
                    vm.updateHive(name, type, date, notes)
                    showEdit = false
                },
            )
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(state.hive?.name ?: "", style = MaterialTheme.typography.titleLarge) },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, null) } },
                actions = {
                    // Inviting stays with the owner.
                    if (state.hive?.isOwner == true) {
                        IconButton(onClick = { onShareClick(hiveId) }, modifier = Modifier.testTag("shareHiveButton")) {
                            Icon(Icons.Default.Group, contentDescription = stringResource(R.string.sharing_title))
                        }
                    }
                    IconButton(onClick = { showEdit = true }, enabled = state.hive != null) {
                        Icon(Icons.Default.Edit, contentDescription = stringResource(R.string.title_edit_hive))
                    }
                    IconButton(onClick = { onQrClick(hiveId) }) {
                        Icon(Icons.Default.QrCode, contentDescription = stringResource(R.string.action_view_qr))
                    }
                    IconButton(onClick = { onStatsClick(hiveId) }) {
                        Icon(Icons.Default.BarChart, contentDescription = stringResource(R.string.action_stats))
                    }
                }
            )
        },
        floatingActionButton = {
            val newInspectionLabel = stringResource(R.string.action_new_inspection)
            ExtendedFloatingActionButton(
                onClick        = { onAddInspection(hiveId) },
                icon           = { Icon(Icons.Default.Add, contentDescription = null) },
                text           = { Text(newInspectionLabel) },
                containerColor = Amber500,
                contentColor   = MaterialTheme.colorScheme.onPrimary,
                modifier       = Modifier.semantics { contentDescription = newInspectionLabel }
                    .tourAnchor(TourAnchors.NEW_INSPECTION),
            )
        }
    ) { padding ->
        when {
            state.isLoading && state.hive == null -> LoadingScreen()
            else -> LazyColumn(
                Modifier.padding(padding),
                contentPadding = PaddingValues(bottom = 88.dp),
            ) {
                state.error?.let { item { ErrorBanner(it) { vm.clearError() } } }

                // What the scan is for: where did I leave this hive last time. The list is newest
                // first, so a visit still waiting to upload, recorded a minute ago, is the one.
                state.inspections.firstOrNull()?.let { last ->
                    item { SectionHeader(stringResource(R.string.last_visit_title)) }
                    item {
                        Card(
                            modifier  = Modifier.fillMaxWidth().padding(horizontal = 16.dp).testTag("lastVisitCard"),
                            shape     = MaterialTheme.shapes.large,
                            colors    = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border    = BorderStroke(1.dp, Stone200),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            InspectionSummary(last, Modifier.padding(16.dp))
                        }
                    }
                }

                state.hive?.let { hive ->
                    item { SectionHeader(stringResource(R.string.section_details)) }
                    item {
                        Card(
                            modifier  = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                            shape     = MaterialTheme.shapes.large,
                            colors    = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                            border    = BorderStroke(1.dp, Stone200),
                            elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                        ) {
                            Column(Modifier.padding(16.dp)) {
                                InfoRow(stringResource(R.string.field_hive_type),
                                    stringResource(hiveTypeLabelRes(hive.hiveType)))
                                hive.acquisitionDate?.let { InfoRow(stringResource(R.string.field_acquisition_date), formatDay(it)) }
                                if (hive.latitude != null && hive.longitude != null) {
                                    InfoRow(stringResource(R.string.field_location), "%.4f, %.4f".format(hive.latitude, hive.longitude))
                                }
                                hive.notes?.takeIf { it.isNotBlank() }?.let { InfoRow(stringResource(R.string.field_notes), it) }
                            }
                        }
                    }

                    if (hive.customFields.isNotEmpty()) {
                        item { SectionHeader(stringResource(R.string.section_custom_fields)) }
                        item {
                            Card(
                                modifier  = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                                shape     = MaterialTheme.shapes.large,
                                colors    = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                                border    = BorderStroke(1.dp, Stone200),
                                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                            ) {
                                Column(Modifier.padding(16.dp)) {
                                    hive.customFields.forEach { (k, v) -> InfoRow(k, v?.toString() ?: "—") }
                                }
                            }
                        }
                    }
                }

                // Where it has stood and what is planned for it: rows of the page, not toolbar icons (as on the iPhone).
                item {
                    Card(
                        modifier  = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp),
                        shape     = MaterialTheme.shapes.large,
                        colors    = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border    = BorderStroke(1.dp, Stone200),
                        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
                    ) {
                        LinkRow(Icons.Default.SwapHoriz, stringResource(R.string.moves_history_title), "hiveMovesLink") { onMovesClick(hiveId) }
                        if (state.hive?.isOwner == true) {
                            HorizontalDivider(color = Stone200)
                            LinkRow(Icons.Default.SwapHoriz, stringResource(R.string.moves_move_hive), "moveThisHiveButton") { state.hive?.let { onMoveHiveClick(hiveId, it.apiaryId) } }
                        }
                        HorizontalDivider(color = Stone200)
                        LinkRow(Icons.Default.Medication, stringResource(R.string.treatments_title), "hiveTreatmentsLink") { onTreatmentsClick(hiveId) }
                    }
                }

                item { SectionHeader(stringResource(R.string.section_inspections)) }
                // Not before the hive has loaded: a failed load is not "no inspections yet" (#704).
                if (state.hive == null) {
                } else if (state.inspections.isEmpty()) {
                    item {
                        Text(stringResource(R.string.empty_inspections),
                            Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                } else {
                    items(state.inspections) { insp ->
                        InspectionListItem(
                            insp,
                            onClick  = {
                                if (insp.isPending()) onEditWaiting(hiveId, insp.id)
                                else onInspectionClick(insp.id, hiveId)
                            },
                            onDelete = {
                                if (insp.isPending()) discarding = insp.id else vm.deleteInspection(insp.id)
                            },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun LinkRow(icon: androidx.compose.ui.graphics.vector.ImageVector, label: String, tag: String, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(onClick = onClick).testTag(tag).heightIn(min = 52.dp).padding(horizontal = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Icon(icon, contentDescription = null, tint = Amber500)
        Text(label, Modifier.weight(1f), style = MaterialTheme.typography.bodyLarge)
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, contentDescription = null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
fun InspectionListItem(insp: InspectionOut, onClick: () -> Unit, onDelete: (() -> Unit)? = null) {
    Card(
        modifier  = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .clickable(onClick = onClick),
        shape     = MaterialTheme.shapes.large,
        colors    = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border    = BorderStroke(1.dp, Stone200),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 68.dp)
                .padding(horizontal = 16.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(Icons.AutoMirrored.Filled.EventNote, contentDescription = null,
                modifier = Modifier.size(28.dp), tint = Amber500)
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(formatDay(insp.date), style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.SemiBold))
                    insp.createdByName?.let {
                        Text(
                            stringResource(R.string.label_recorded_by, it),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                    if (insp.isPending()) {
                        // Recorded at the apiary without a connection — it is stored on the
                        // device and goes up by itself once there is a network again.
                        Icon(
                            Icons.Default.CloudUpload,
                            contentDescription = stringResource(R.string.offline_pending_upload),
                            modifier = Modifier.size(16.dp),
                            tint = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        Text(
                            stringResource(R.string.offline_pending_upload),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    // The string resources carry the emoji, so the mood reads in the user's
                    // language instead of the API's.
                    insp.mood?.let {
                        Text(stringResource(moodLabelRes(it)), style = MaterialTheme.typography.bodySmall)
                    }
                    insp.varroaLevel?.let { Text("🐛 ${stringResource(varroaLabelRes(it))}", style = MaterialTheme.typography.bodySmall) }
                    if (insp.queenSeen == true) Text("👑", style = MaterialTheme.typography.bodySmall)
                }
            }
            if (onDelete != null) {
                IconButton(onClick = onDelete, modifier = Modifier.size(48.dp)) {
                    Icon(Icons.Default.Delete, null, tint = MaterialTheme.colorScheme.error)
                }
            }
        }
    }
}
