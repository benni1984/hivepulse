package com.hivepulse.app.ui.sync

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.R
import com.hivepulse.app.data.local.OfflineCache
import com.hivepulse.app.data.repository.OfflineInspectionQueue
import com.hivepulse.app.data.repository.ChangeKind
import com.hivepulse.app.data.repository.RefusedInspection
import com.hivepulse.app.ui.home.formatDay
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class NotUploadedRow(val entry: RefusedInspection, val hiveName: String?)

data class NotUploadedState(
    /** null until the queue has been read. */
    val rows: List<NotUploadedRow>? = null,
    val busy: Boolean = false,
    val stillRefused: Boolean = false,
)

@HiltViewModel
class NotUploadedViewModel @Inject constructor(
    private val queue: OfflineInspectionQueue,
    private val cache: OfflineCache,
) : ViewModel() {

    private val _state = MutableStateFlow(NotUploadedState())
    val state = _state.asStateFlow()

    fun load() = viewModelScope.launch { show() }

    fun sendAgain(clientId: String) = viewModelScope.launch {
        _state.value = _state.value.copy(busy = true, stillRefused = false)
        val sent = queue.retry(clientId)
        show()
        _state.value = _state.value.copy(busy = false, stillRefused = !sent)
    }

    fun discard(clientId: String) = viewModelScope.launch {
        queue.discard(clientId)
        show()
    }

    private suspend fun show() {
        val rows = queue.refused().map { NotUploadedRow(it, cache.hive(it.hiveId)?.name) }
        _state.value = _state.value.copy(rows = rows)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NotUploadedScreen(onBack: () -> Unit, vm: NotUploadedViewModel = hiltViewModel()) {
    val state by vm.state.collectAsState()
    LaunchedEffect(Unit) { vm.load() }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(stringResource(R.string.not_uploaded_title)) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = null)
                    }
                },
            )
        }
    ) { padding ->
        NotUploadedList(state, vm::sendAgain, vm::discard, Modifier.padding(padding))
    }
}

@Composable
fun NotUploadedList(
    state: NotUploadedState,
    onSendAgain: (String) -> Unit,
    onDiscard: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    var discarding by remember { mutableStateOf<String?>(null) }
    val rows = state.rows ?: return
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        item {
            Text(stringResource(if (rows.isEmpty()) R.string.not_uploaded_empty else R.string.not_uploaded_intro))
        }
        if (state.stillRefused) {
            item { Text(stringResource(R.string.not_uploaded_failed), color = MaterialTheme.colorScheme.error) }
        }
        items(rows, key = { it.entry.clientId }) { row ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(
                        row.hiveName ?: stringResource(R.string.not_uploaded_unknown_hive),
                        style = MaterialTheme.typography.titleMedium,
                    )
                    Text(formatDay(row.entry.inspection.date), style = MaterialTheme.typography.bodySmall)
                    row.entry.inspection.notes?.takeIf { it.isNotBlank() }?.let { Text(it) }
                    if (row.entry.kind == ChangeKind.DELETE) Text(stringResource(R.string.not_uploaded_deletion))
                    Text(
                        stringResource(
                            when {
                                row.entry.status == 403 -> R.string.not_uploaded_forbidden
                                row.entry.status == 404 && row.entry.kind == ChangeKind.EDIT ->
                                    R.string.not_uploaded_deleted
                                row.entry.status == 404 -> R.string.not_uploaded_gone
                                row.entry.status == 409 -> R.string.not_uploaded_conflict
                                else -> R.string.not_uploaded_invalid
                            }
                        ),
                        color = MaterialTheme.colorScheme.error,
                    )
                    Row {
                        TextButton(enabled = !state.busy, onClick = { onSendAgain(row.entry.clientId) }) {
                            Text(stringResource(R.string.not_uploaded_send))
                        }
                        TextButton(
                            enabled = !state.busy,
                            onClick = { discarding = row.entry.clientId },
                            modifier = Modifier.testTag("discardRefused"),
                        ) { Text(stringResource(R.string.not_uploaded_discard)) }
                    }
                }
            }
        }
    }
    discarding?.let { clientId ->
        AlertDialog(
            onDismissRequest = { discarding = null },
            text = { Text(stringResource(R.string.not_uploaded_discard_confirm)) },
            confirmButton = {
                TextButton(
                    onClick = { discarding = null; onDiscard(clientId) },
                    modifier = Modifier.testTag("confirmDiscard"),
                ) { Text(stringResource(R.string.not_uploaded_discard)) }
            },
            dismissButton = {
                TextButton(onClick = { discarding = null }) { Text(stringResource(R.string.action_cancel)) }
            },
        )
    }
}
