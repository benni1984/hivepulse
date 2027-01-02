package com.hivepulse.app.ui.qr

import com.hivepulse.app.ui.common.displayMessage
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.data.api.QrBatchOut
import com.hivepulse.app.data.api.QrBatchSummary
import com.hivepulse.app.data.api.QRScanResult
import com.hivepulse.app.data.repository.ExportRepository
import com.hivepulse.app.data.repository.SavedDownload
import com.hivepulse.app.data.repository.HiveRepository
import com.hivepulse.app.data.repository.QrBatchRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject
import retrofit2.HttpException

// ── QR Scan ──────────────────────────────────────────────────────────────────

data class QRScanState(
    val isLoading: Boolean = false,
    val error: String? = null,
    /** The server does not know this code for this account; the screen words it (#894). */
    val unknownCode: Boolean = false
)

@HiltViewModel
class QRScanViewModel @Inject constructor(private val hiveRepo: HiveRepository) : ViewModel() {

    private val _state = MutableStateFlow(QRScanState())
    val state = _state.asStateFlow()

    fun resolve(token: String, onLinked: (String) -> Unit, onUnlinked: (String) -> Unit) =
        viewModelScope.launch {
            _state.update { it.copy(isLoading = true, error = null, unknownCode = false) }
            runCatching { hiveRepo.resolveQR(token) }
                .onSuccess { result ->
                    _state.update { it.copy(isLoading = false) }
                    when (result) {
                        is QRScanResult.Linked   -> onLinked(result.hive.id)
                        is QRScanResult.Unlinked -> onUnlinked(result.token)
                    }
                }
                .onFailure { e ->
                    val unknown = (e as? HttpException)?.code() == 404
                    _state.update {
                        it.copy(isLoading = false, unknownCode = unknown, error = if (unknown) null else e.displayMessage())
                    }
                }
        }

    fun clearError() = _state.update { it.copy(error = null, unknownCode = false) }
}

// ── QR Batch List ─────────────────────────────────────────────────────────────

data class QRBatchListState(
    val batches: List<QrBatchSummary> = emptyList(),
    val isLoading: Boolean = false,
    val isCreating: Boolean = false,
    val error: String? = null,
    /** The server refused a delete because a code of the batch is on a hive; the screen words it. */
    val batchInUse: Boolean = false
)

@HiltViewModel
class QRBatchListViewModel @Inject constructor(private val repo: QrBatchRepository) : ViewModel() {

    private val _state = MutableStateFlow(QRBatchListState())
    val state = _state.asStateFlow()

    init { load() }

    fun load() = viewModelScope.launch {
        _state.update { it.copy(isLoading = true, error = null) }
        runCatching { repo.list() }
            .onSuccess { list -> _state.update { it.copy(isLoading = false, batches = list) } }
            .onFailure { e  -> _state.update { it.copy(isLoading = false, error = e.displayMessage()) } }
    }

    fun create(count: Int) = viewModelScope.launch {
        _state.update { it.copy(isCreating = true, error = null) }
        runCatching { repo.create(count) }
            .onSuccess { batch ->
                _state.update { it.copy(isCreating = false, batches = listOf(
                    QrBatchSummary(batch.id, batch.count, batch.createdAt, 0)
                ) + it.batches) }
            }
            .onFailure { e -> _state.update { it.copy(isCreating = false, error = e.displayMessage()) } }
    }

    /** A code on a hive is how that hive is found again, so such a batch stays; offer delete only where it can work. */
    fun canDelete(batch: QrBatchSummary) = batch.linkedCount == 0

    fun delete(batch: QrBatchSummary) {
        if (!canDelete(batch)) return
        _state.update { it.copy(error = null, batchInUse = false) }
        viewModelScope.launch {
            runCatching { repo.delete(batch.id) }
                .onSuccess {
                    _state.update { s -> s.copy(batches = s.batches.filterNot { it.id == batch.id }) }
                }
                .onFailure { e ->
                    _state.update {
                        if (e.message == "in_use") it.copy(batchInUse = true) else it.copy(error = e.displayMessage())
                    }
                }
        }
    }

    fun clearError() = _state.update { it.copy(error = null, batchInUse = false) }
}

// ── QR Batch Detail ───────────────────────────────────────────────────────────

data class QRBatchDetailState(
    val batch: QrBatchOut? = null,
    val isLoading: Boolean = false,
    val error: String? = null,
    val isDownloading: Boolean = false,
    val downloaded: SavedDownload? = null
)

@HiltViewModel
class QRBatchDetailViewModel @Inject constructor(
    savedState: SavedStateHandle,
    private val repo: QrBatchRepository,
    private val exportRepo: ExportRepository
) : ViewModel() {

    val batchId = savedState.get<String>("batchId")!!
    private val _state = MutableStateFlow(QRBatchDetailState())
    val state = _state.asStateFlow()

    init { load() }

    fun load() = viewModelScope.launch {
        _state.update { it.copy(isLoading = true, error = null) }
        runCatching { repo.get(batchId) }
            .onSuccess { b -> _state.update { it.copy(isLoading = false, batch = b) } }
            .onFailure { e -> _state.update { it.copy(isLoading = false, error = e.displayMessage()) } }
    }

    /** Repeated taps while a download is running are ignored — the flag is set before the coroutine starts. */
    fun downloadPdf() {
        if (_state.value.isDownloading) return
        _state.update { it.copy(isDownloading = true, error = null, downloaded = null) }
        viewModelScope.launch {
            runCatching { exportRepo.downloadQrBatchPdf(batchId) }
                .onSuccess { f -> _state.update { it.copy(isDownloading = false, downloaded = f) } }
                .onFailure { e -> _state.update { it.copy(isDownloading = false, error = e.displayMessage()) } }
        }
    }

    fun clearDownloaded() = _state.update { it.copy(downloaded = null) }

    fun clearError() = _state.update { it.copy(error = null) }
}
