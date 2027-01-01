package com.hivepulse.app.ui.sync

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.R
import com.hivepulse.app.data.repository.OfflineInspectionQueue
import com.hivepulse.app.data.repository.SyncRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.text.DateFormat
import java.util.Calendar
import java.util.Date
import javax.inject.Inject

/** What the line above the list says: how old the local copy is and what still waits. */
data class SyncStatus(val syncedAt: Long? = null, val pending: Int = 0)

@HiltViewModel
class SyncStatusViewModel @Inject constructor(
    private val sync: SyncRepository,
    private val queue: OfflineInspectionQueue,
) : ViewModel() {

    private val _state = MutableStateFlow(SyncStatus())
    val state = _state.asStateFlow()

    fun load() = viewModelScope.launch {
        show()
        if (sync.syncIfStale()) show()
    }

    private suspend fun show() {
        runCatching { SyncStatus(sync.lastSyncedAt(), queue.count()) }
            .onSuccess { _state.value = it }
    }
}

/** The time of day for a copy from today, the date with it for an older one. */
fun syncTimeText(syncedAt: Long, now: Long = System.currentTimeMillis()): String {
    fun day(millis: Long) = Calendar.getInstance().apply { timeInMillis = millis }
        .let { it.get(Calendar.YEAR) * 1000 + it.get(Calendar.DAY_OF_YEAR) }
    val format = if (day(syncedAt) == day(now)) DateFormat.getTimeInstance(DateFormat.SHORT)
    else DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT)
    return format.format(Date(syncedAt))
}

@Composable
fun SyncStatusLine(status: SyncStatus, modifier: Modifier = Modifier) {
    val parts = listOfNotNull(
        status.syncedAt?.let { stringResource(R.string.sync_as_of, syncTimeText(it)) },
        if (status.pending > 0) stringResource(R.string.sync_not_uploaded, status.pending) else null,
    )
    if (parts.isEmpty()) return
    Text(
        parts.joinToString(" · "),
        style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant,
        modifier = modifier.testTag("syncStatus"),
    )
}
