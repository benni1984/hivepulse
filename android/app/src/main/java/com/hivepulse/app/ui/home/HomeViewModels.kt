package com.hivepulse.app.ui.home

import com.hivepulse.app.ui.common.displayMessage
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.data.api.HomeSummaryOut
import com.hivepulse.app.data.api.PlannedTreatmentOut
import com.hivepulse.app.data.api.TreatmentCreateRequest
import com.hivepulse.app.data.repository.HomeRepository
import com.hivepulse.app.data.repository.TreatmentRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.time.format.FormatStyle
import javax.inject.Inject
import com.hivepulse.app.data.repository.ExportRepository
import com.hivepulse.app.data.repository.SavedDownload

/**
 * A day as the server sends it ("2026-05-12", no time) shown in the reader's format. Parsed as a plain date, so
 * it cannot slip to the day before in a time zone west of the server's.
 */
fun formatDay(day: String?, locale: java.util.Locale = java.util.Locale.getDefault()): String {
    if (day.isNullOrBlank()) return ""
    return runCatching {
        // French readers write 01/03/2026; the other languages spell the month or use their own dots.
        val style = if (locale.language == "fr") FormatStyle.SHORT else FormatStyle.MEDIUM
        LocalDate.parse(day.take(10)).format(DateTimeFormatter.ofLocalizedDate(style).withLocale(locale))
    }.getOrDefault(day)
}

// ── The summary at the top of the apiary list ────────────────────────────────────────────────

data class HomeState(
    val home: HomeSummaryOut? = null,
    val error: String? = null,
) {
    /** Somebody with no hives yet has nothing to be told; the apiary list below already explains how to start. */
    val isVisible: Boolean get() = (home?.hiveCount ?: 0) > 0
}

@HiltViewModel
class HomeSummaryViewModel @Inject constructor(
    private val homeRepo: HomeRepository,
    private val treatmentRepo: TreatmentRepository,
) : ViewModel() {

    private val _state = MutableStateFlow(HomeState())
    val state = _state.asStateFlow()

    private var loading: Job? = null

    init { load() }

    /** The screen asks as it appears, just after `init` did: a request that is under way is enough (#866). */
    fun load(): Job = loading?.takeIf { it.isActive } ?: viewModelScope.launch {
        // The apiary list is usable without it: a failed load keeps what was there and shows no error of its own.
        // What the phone has is shown first, so the cards do not wait for a slow connection (#882).
        if (_state.value.home == null) {
            runCatching { homeRepo.local() }.getOrNull()?.let { local -> _state.update { it.copy(home = local) } }
        }
        runCatching { homeRepo.home() }.onSuccess { summary -> _state.update { it.copy(home = summary) } }
    }.also { loading = it }

    fun markDone(treatment: PlannedTreatmentOut) = viewModelScope.launch {
        _state.update { it.copy(error = null) }
        runCatching { treatmentRepo.markDone(treatment.id) }
            // What is under way was asked before the treatment was done.
            .onSuccess { loading?.cancel(); loading = null; load() }
            .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
    }

    fun clearError() = _state.update { it.copy(error = null) }
}

// ── The treatments of one hive or apiary ─────────────────────────────────────────────────────

data class TreatmentsState(
    val open: List<PlannedTreatmentOut> = emptyList(),
    val done: List<PlannedTreatmentOut> = emptyList(),
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val error: String? = null,
    // The form that plans another one.
    val product: String = "",
    /** YYYY-MM-DD */
    val dueOn: String = LocalDate.now().plusDays(7).toString(),
    val note: String = "",
    /**
     * Free text, not a number with a unit: a dose is written the way the product is applied —
     * "2 x 15 ml per colony", "60 g" — and a number would lose that (#477).
     */
    val amount: String = "",
    val withdrawalDays: String = "",
    // The treatment record. Only an apiary has one; a single hive is not a holding.
    val recordYear: Int = LocalDate.now().year,
    val isMakingRecord: Boolean = false,
    val recordFile: SavedDownload? = null,
) {
    val canPlan: Boolean get() = product.isNotBlank() && !isSaving
}

@HiltViewModel
class TreatmentsViewModel @Inject constructor(
    savedState: SavedStateHandle,
    private val repo: TreatmentRepository,
    private val exportRepo: ExportRepository,
) : ViewModel() {

    private val id = savedState.get<String>("id")!!
    val isHive = savedState.get<String>("type") == "hive"
    private val hiveId: String? = if (isHive) id else null
    private val apiaryId: String? = if (isHive) null else id

    private val _state = MutableStateFlow(TreatmentsState())
    val state = _state.asStateFlow()

    init { load() }

    fun load() = viewModelScope.launch {
        _state.update { it.copy(isLoading = true) }
        runCatching { repo.open(hiveId, apiaryId) to repo.done(hiveId, apiaryId) }
            // Each screen lists the treatments of its own target, and the last few that were done.
            .onSuccess { (open, done) -> _state.update { it.copy(isLoading = false, open = open, done = done.take(5)) } }
            .onFailure { e -> _state.update { it.copy(isLoading = false, error = e.displayMessage()) } }
    }

    fun setProduct(value: String) = _state.update { it.copy(product = value) }
    fun setDueOn(value: String) = _state.update { it.copy(dueOn = value) }
    fun setNote(value: String) = _state.update { it.copy(note = value) }
    fun setAmount(value: String) = _state.update { it.copy(amount = value) }
    fun setWithdrawalDays(value: String) = _state.update { it.copy(withdrawalDays = value.filter { c -> c.isDigit() }) }
    fun setRecordYear(value: Int) = _state.update { it.copy(recordYear = value) }
    fun clearError() = _state.update { it.copy(error = null) }

    /** Only an apiary has a record: it names a place and the colonies standing there (#477). */
    val recordApiaryId: String? get() = apiaryId

    /**
     * Fetches the year's record and saves it where the QR sheets go, so it can be opened and
     * printed with the viewer the beekeeper already uses.
     *
     * A refusal carries a sentence worth reading — the record is part of the subscription — so it
     * goes into `error` rather than leaving a download that silently did nothing.
     */
    fun makeRecord() {
        val apiary = apiaryId ?: return
        if (_state.value.isMakingRecord) return
        _state.update { it.copy(isMakingRecord = true, error = null, recordFile = null) }
        viewModelScope.launch {
            runCatching { exportRepo.downloadTreatmentRecord(apiary, _state.value.recordYear) }
                .onSuccess { f -> _state.update { it.copy(isMakingRecord = false, recordFile = f) } }
                .onFailure { e -> _state.update { it.copy(isMakingRecord = false, error = e.displayMessage()) } }
        }
    }

    fun clearRecordFile() = _state.update { it.copy(recordFile = null) }

    fun request(): TreatmentCreateRequest {
        val current = _state.value
        return TreatmentCreateRequest(
            hiveId = hiveId, apiaryId = apiaryId,
            product = current.product.trim(), dueOn = current.dueOn,
            note = current.note.trim().ifEmpty { null },
            // Left out rather than sent as "": "nothing written down" is not "nothing given".
            amount = current.amount.trim().ifEmpty { null },
            withdrawalDays = current.withdrawalDays.trim().toIntOrNull(),
        )
    }

    /** Sends the plan and empties the form for the next one; a refusal shows its reason and keeps the form. */
    fun plan() {
        if (!_state.value.canPlan) return
        _state.update { it.copy(isSaving = true, error = null) }
        viewModelScope.launch {
            runCatching { repo.create(request()) }
                .onSuccess {
                    _state.update {
                        it.copy(isSaving = false, product = "", note = "", amount = "", withdrawalDays = "",
                                dueOn = LocalDate.now().plusDays(7).toString())
                    }
                    load()
                }
                // The server words the reason (only the owner may plan for an apiary, ...) in the user's language.
                .onFailure { e -> _state.update { it.copy(isSaving = false, error = e.displayMessage()) } }
        }
    }

    fun markDone(treatment: PlannedTreatmentOut) = act { repo.markDone(treatment.id) }
    fun reopen(treatment: PlannedTreatmentOut) = act { repo.reopen(treatment.id) }
    fun delete(treatment: PlannedTreatmentOut) = act { repo.delete(treatment.id) }

    private fun act(action: suspend () -> Unit) = viewModelScope.launch {
        _state.update { it.copy(error = null) }
        runCatching { action() }
            .onSuccess { load() }
            .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
    }
}
