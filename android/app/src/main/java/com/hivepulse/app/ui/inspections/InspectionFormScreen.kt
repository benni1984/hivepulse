package com.hivepulse.app.ui.inspections

import com.hivepulse.app.ui.common.displayMessage
import com.hivepulse.app.ui.home.formatDay
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.CalendarToday
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.R
import com.hivepulse.app.data.api.FieldDefinitionOut
import com.hivepulse.app.data.api.InspectionCreateRequest
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.data.repository.ApiaryRepository
import com.hivepulse.app.data.repository.HiveRepository
import com.hivepulse.app.data.repository.InspectionRepository
import com.hivepulse.app.data.repository.isPending
import com.hivepulse.app.data.sync.SyncScheduler
import com.hivepulse.app.ui.common.*
import com.hivepulse.app.ui.hives.ExposedDropdownMenuForList
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import java.util.*
import javax.inject.Inject

data class InspectionFormState(
    val existing: InspectionOut? = null,
    val fieldDefs: List<FieldDefinitionOut> = emptyList(),
    val isLoading: Boolean = false,
    val error: String? = null,
    val saved: Boolean = false,
    /** True when the visit went into the upload queue instead of reaching the server. */
    val queuedOffline: Boolean = false,
    /** The visits before this one, newest first: the form's "Earlier visits" page. Empty when editing. */
    val history: List<InspectionOut> = emptyList(),
)

@HiltViewModel
class InspectionFormViewModel @Inject constructor(
    savedState: SavedStateHandle,
    private val repo: InspectionRepository,
    private val hiveRepo: HiveRepository,
    private val apiaryRepo: ApiaryRepository,
    private val syncScheduler: SyncScheduler,
) : ViewModel() {
    val hiveId       = savedState.get<String>("hiveId")!!
    val inspectionId = savedState.get<String>("inspectionId")?.ifEmpty { null }
    private val _state = MutableStateFlow(InspectionFormState())
    val state = _state.asStateFlow()

    init {
        loadFieldDefs()
        if (inspectionId == null) loadHistory() else loadExisting(inspectionId)
    }

    /** An edit starts from what is stored: an empty form would overwrite it. */
    private fun loadExisting(id: String) = viewModelScope.launch {
        runCatching { repo.find(hiveId, id) }
            .onSuccess { found -> _state.update { it.copy(existing = found) } }
            .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
    }

    /** Best effort: without it the form is just the form. Offline it comes from the cache. */
    private fun loadHistory() = viewModelScope.launch {
        runCatching { repo.list(hiveId).items }
            .onSuccess { items -> _state.update { it.copy(history = items) } }
    }

    private fun loadFieldDefs() = viewModelScope.launch {
        runCatching {
            val hive = hiveRepo.get(hiveId)
            val userDefs   = repo.listFieldDefinitions().filter { it.target == "inspection" }
            val apiaryDefs = apiaryRepo.fieldDefinitions(hive.apiaryId).filter { it.target == "inspection" }
            _state.update { it.copy(fieldDefs = (userDefs + apiaryDefs).sortedBy { d -> d.sortOrder }) }
        }
    }

    fun save(request: InspectionCreateRequest) = viewModelScope.launch {
        _state.update { it.copy(isLoading = true, error = null) }
        runCatching {
            if (inspectionId == null) repo.create(hiveId, request).let { it to it.isPending() }
            else repo.update(inspectionId, request.keeping(_state.value.existing, _state.value.fieldDefs.map { it.name }.toSet())).let { it.inspection to it.queued }
        }
        .onSuccess { (_, queued) ->
            // Recorded without a connection: the entry is queued, so ask WorkManager to
            // upload it as soon as the device has a network again.
            if (queued) syncScheduler.requestSync()
            _state.update { it.copy(isLoading = false, saved = true, queuedOffline = queued) }
        }
        .onFailure { e -> _state.update { it.copy(isLoading = false, error = e.displayMessage()) } }
    }

    fun clearError() = _state.update { it.copy(error = null) }
}

/**
 * What the form cannot show stays as it was: a frame count of 0 (it reads as "not set"), a feeding
 * type from before the fixed list, and values of custom fields that did not load.
 */
internal fun InspectionCreateRequest.keeping(existing: InspectionOut?, shown: Set<String>): InspectionCreateRequest =
    if (existing == null) this else copy(
        broodFrames = broodFrames ?: existing.broodFrames.takeIf { it == 0 },
        honeyFrames = honeyFrames ?: existing.honeyFrames.takeIf { it == 0 },
        feedingType = feedingType
            ?: existing.feedingType?.takeIf { it !in FEEDING_TYPES && feedingDone == existing.feedingDone },
        customFields = existing.customFields.filterKeys { it !in shown } + customFields,
    )

/** A stored number or text as the form's text field holds it. */
internal fun formText(value: Any?): String = when {
    value == null -> ""
    value is Double && value == kotlin.math.floor(value) -> value.toLong().toString()
    else -> value.toString()
}

/**
 * Colony strength is chosen as weak / medium / strong and stored as 1–3.
 * (It used to send 1 / 5 / 9, and the API only accepted 1–5, so "strong" never saved.)
 */
internal fun populationStrengthFor(index: Int?): Int? = index?.takeIf { it in 0..2 }?.plus(1)

/** Varroa is chosen as none / low / medium / high and stored as the 0–3 varroa level. */
internal fun varroaLevelFor(index: Int?): Int? = index?.takeIf { it in 0..3 }

/** Word for a stored colony strength (1–3). */
fun strengthLabelRes(value: Int): Int = when (value) {
    1 -> R.string.population_low
    2 -> R.string.population_medium
    else -> R.string.population_high
}

/** Word for a stored varroa level (0–3). */
/** The stored value is what the API speaks; this is what the beekeeper reads. */
fun moodLabelRes(mood: String): Int = when (mood) {
    "calm"     -> R.string.mood_calm
    "nervous"  -> R.string.mood_nervous
    else       -> R.string.mood_aggressive
}

fun varroaLabelRes(level: Int): Int = when (level) {
    0 -> R.string.varroa_level_0
    1 -> R.string.varroa_level_1
    2 -> R.string.varroa_level_2
    else -> R.string.varroa_level_3
}

/** Steps the weight text field in 0.5 kg increments, clamped at zero; a blank field starts from 0. */
internal fun steppedWeight(current: String, delta: Double): String {
    val value = current.replace(',', '.').toDoubleOrNull() ?: 0.0
    val next  = (value + delta).coerceAtLeast(0.0)
    return if (next == kotlin.math.floor(next)) next.toInt().toString() else String.format(Locale.US, "%.1f", next)
}

private val moodOptions    = listOf("calm", "nervous", "aggressive")
private val queenColorKeys = listOf("white", "yellow", "red", "green", "blue")

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun InspectionFormScreen(
    hiveId: String,
    inspectionId: String?,
    onSaved: () -> Unit,
    onBack: () -> Unit,
    vm: InspectionFormViewModel = hiltViewModel()
) {
    val state by vm.state.collectAsState()
    LaunchedEffect(state.saved) { if (state.saved) onSaved() }

    // Date
    //
    // java.time, not SimpleDateFormat with Locale.getDefault(): that formatter follows the reader's
    // calendar, so a phone set to the Thai Buddhist calendar sent the year 2569 to a server that
    // stores the string as written. LocalDate is always ISO.
    //
    // Material's date picker works in UTC midnight by contract, so the millis going in and the
    // millis coming out are both converted through ZoneOffset.UTC — the same way MoveScreens does
    // it. Reading the picker's value in local time instead was a day out west of Greenwich.
    var showDatePicker by remember { mutableStateOf(false) }
    // A visit cannot have happened tomorrow (#446). The same bound MoveScreens already had; the
    // server refuses the rest, but a calendar that cannot offer the day is better than a refusal
    // after a round trip. endOfToday is the last millisecond of today in UTC, because the picker
    // works in UTC midnight by contract — the same reason the conversions above use ZoneOffset.UTC.
    val endOfToday = LocalDate.now().plusDays(1).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli() - 1
    val datePickerState = rememberDatePickerState(
        initialSelectedDateMillis = LocalDate.now().atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli(),
        selectableDates = object : SelectableDates {
            override fun isSelectableDate(utcTimeMillis: Long) = utcTimeMillis <= endOfToday
        },
    )
    var date by remember { mutableStateOf(LocalDate.now().toString()) }

    // Queen
    var queenSeenIdx    by remember { mutableStateOf<Int?>(null) }  // 0=unknown,1=yes,2=no
    var queenColor      by remember { mutableStateOf<String?>(null) }

    // Frames
    var broodFrames     by remember { mutableStateOf(0) }
    var honeyFrames     by remember { mutableStateOf(0) }

    // Colony
    var moodIdx         by remember { mutableStateOf<Int?>(null) }
    var populationIdx   by remember { mutableStateOf<Int?>(null) }  // 0=weak,1=medium,2=strong
    var swarmCellsIdx   by remember { mutableStateOf<Int?>(null) }  // 0=?,1=yes,2=no

    // Varroa
    var varroaIdx       by remember { mutableStateOf<Int?>(null) }  // 0=none,1=low,2=medium,3=high

    // Treatment
    var treatment       by remember { mutableStateOf("") }
    var feedingIdx      by remember { mutableStateOf<Int?>(null) }  // 0=?,1=yes,2=no
    var feedingTypeIdx  by remember { mutableStateOf<Int?>(null) }

    // Weight & notes
    var weightKg        by remember { mutableStateOf("") }
    var notes           by remember { mutableStateOf("") }

    val customValues    = remember { mutableStateMapOf<String, String>() }

    // An edit shows what is stored, once it is there; typing afterwards is not overwritten.
    var filled by remember { mutableStateOf(false) }
    LaunchedEffect(state.existing, state.fieldDefs) {
        val stored = state.existing ?: return@LaunchedEffect
        state.fieldDefs.forEach { def ->
            if (def.id !in customValues) customValues[def.id] = formText(stored.customFields[def.name])
        }
        if (filled) return@LaunchedEffect
        filled = true
        date = stored.date
        datePickerState.selectedDateMillis =
            runCatching { LocalDate.parse(stored.date).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli() }
                .getOrNull()
        queenSeenIdx = when (stored.queenSeen) { true -> 1; false -> 2; null -> null }
        queenColor = stored.queenColor
        broodFrames = stored.broodFrames ?: 0
        honeyFrames = stored.honeyFrames ?: 0
        moodIdx = moodOptions.indexOf(stored.mood).takeIf { it >= 0 }
        populationIdx = stored.populationStrength?.minus(1)
        swarmCellsIdx = when (stored.swarmCellsSeen) { true -> 1; false -> 2; null -> null }
        varroaIdx = stored.varroaLevel
        treatment = stored.treatmentApplied.orEmpty()
        feedingIdx = when (stored.feedingDone) { true -> 1; false -> 2; null -> null }
        feedingTypeIdx = FEEDING_TYPES.indexOf(stored.feedingType).takeIf { it >= 0 }
        weightKg = formText(stored.weightKg)
        notes = stored.notes.orEmpty()
    }

    // Helpers to convert toggle indices to API values
    fun queenSeenBool()  = when (queenSeenIdx)  { 1 -> true; 2 -> false; else -> null }
    fun swarmCellsBool() = when (swarmCellsIdx) { 1 -> true; 2 -> false; else -> null }
    fun feedingBool()    = when (feedingIdx)    { 1 -> true; 2 -> false; else -> null }

    if (showDatePicker) {
        DatePickerDialog(
            onDismissRequest = { showDatePicker = false },
            confirmButton = {
                TextButton(onClick = {
                    datePickerState.selectedDateMillis?.let { millis ->
                        date = Instant.ofEpochMilli(millis).atZone(ZoneOffset.UTC).toLocalDate().toString()
                    }
                    showDatePicker = false
                }) { Text(stringResource(R.string.action_save)) }
            },
            dismissButton = { TextButton(onClick = { showDatePicker = false }) { Text(stringResource(R.string.action_cancel)) } }
        ) { DatePicker(state = datePickerState) }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Text(if (inspectionId == null) stringResource(R.string.action_new_inspection)
                         else stringResource(R.string.action_edit_inspection))
                },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, null) } },
            )
        }
    ) { padding ->
        InspectionHistoryPager(history = state.history, modifier = Modifier.padding(padding)) {
        Column(
            Modifier
                .padding(horizontal = 16.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            state.error?.let { ErrorBanner(it) { vm.clearError() } }

            // ── Date ────────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_date))
            SectionCard {
                OutlinedButton(
                    onClick  = { showDatePicker = true },
                    modifier = Modifier.fillMaxWidth().height(56.dp),
                    shape    = MaterialTheme.shapes.medium,
                ) {
                    Icon(Icons.Default.CalendarToday, contentDescription = null, Modifier.size(20.dp))
                    Spacer(Modifier.width(8.dp))
                    Text(formatDay(date), style = MaterialTheme.typography.titleMedium)
                }
            }

            // ── Queen ────────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_queen))
            SectionCard {
                ToggleButtonGroup(
                    label    = stringResource(R.string.field_queen_seen),
                    options  = listOf("?", stringResource(R.string.label_yes),
                                          stringResource(R.string.label_no)),
                    selected = queenSeenIdx,
                    onSelect = { queenSeenIdx = it },
                    allowNone = true,
                )
                ColorChipRow(
                    label    = stringResource(R.string.field_queen_color),
                    selected = queenColor,
                    onSelect = { queenColor = if (queenColor == it) null else it },
                )
            }

            // ── Frames ───────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_frames))
            SectionCard {
                NumberChoiceGrid(
                    label = stringResource(R.string.field_brood_frames),
                    value = broodFrames,
                    onSelect = { broodFrames = it ?: 0 },
                    testTagPrefix = "broodFrames",
                )
                NumberChoiceGrid(
                    label = stringResource(R.string.field_honey_frames),
                    value = honeyFrames,
                    onSelect = { honeyFrames = it ?: 0 },
                    testTagPrefix = "honeyFrames",
                )
            }

            // ── Colony ───────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_colony))
            SectionCard {
                ToggleButtonGroup(
                    label    = stringResource(R.string.field_mood),
                    options  = listOf(stringResource(R.string.mood_calm),
                                      stringResource(R.string.mood_nervous),
                                      stringResource(R.string.mood_aggressive)),
                    selected = moodIdx,
                    onSelect = { moodIdx = it },
                    allowNone = true,
                )
                ToggleButtonGroup(
                    label    = stringResource(R.string.field_population_strength),
                    options  = listOf(stringResource(R.string.population_low),
                                      stringResource(R.string.population_medium),
                                      stringResource(R.string.population_high)),
                    selected = populationIdx,
                    onSelect = { populationIdx = it },
                    allowNone = true,
                )
                ToggleButtonGroup(
                    label    = stringResource(R.string.field_swarm_cells_seen),
                    options  = listOf("?", stringResource(R.string.label_yes),
                                          stringResource(R.string.label_no)),
                    selected = swarmCellsIdx,
                    onSelect = { swarmCellsIdx = it },
                    allowNone = true,
                )
            }

            // ── Varroa ───────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_varroa))
            SectionCard {
                ToggleButtonGroup(
                    label    = stringResource(R.string.field_varroa_level),
                    options  = listOf(stringResource(R.string.varroa_level_0),
                                      stringResource(R.string.varroa_level_1),
                                      stringResource(R.string.varroa_level_2),
                                      stringResource(R.string.varroa_level_3)),
                    selected = varroaIdx,
                    onSelect = { varroaIdx = it },
                    allowNone = true,
                )
            }

            // ── Treatment ────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_treatment))
            SectionCard {
                OutlinedTextField(
                    value = treatment, onValueChange = { treatment = it },
                    label = { Text(stringResource(R.string.field_treatment_applied)) },
                    singleLine = true, modifier = Modifier.fillMaxWidth(),
                )
                ToggleButtonGroup(
                    label    = stringResource(R.string.field_feeding_done),
                    options  = listOf("?", stringResource(R.string.label_yes),
                                          stringResource(R.string.label_no)),
                    selected = feedingIdx,
                    onSelect = { feedingIdx = it },
                    allowNone = true,
                )
                if (feedingIdx == 1) {
                    ToggleButtonGroup(
                        label    = stringResource(R.string.field_feeding_type),
                        options  = FEEDING_TYPES.map { stringResource(feedingTypeLabelRes(it)!!) },
                        selected = feedingTypeIdx,
                        onSelect = { feedingTypeIdx = it },
                        allowNone = true,
                    )
                }
            }

            // ── Weight ───────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_weight))
            SectionCard {
                OutlinedTextField(
                    value = weightKg, onValueChange = { weightKg = it },
                    label = { Text(stringResource(R.string.field_weight_kg)) },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    singleLine = true, modifier = Modifier.fillMaxWidth(),
                    trailingIcon = {
                        Row {
                            IconButton(onClick = { weightKg = steppedWeight(weightKg, -0.5) }) {
                                Icon(Icons.Default.Remove, contentDescription = stringResource(R.string.action_decrease_weight))
                            }
                            IconButton(onClick = { weightKg = steppedWeight(weightKg, 0.5) }) {
                                Icon(Icons.Default.Add, contentDescription = stringResource(R.string.action_increase_weight))
                            }
                        }
                    },
                )
            }

            // ── Notes ────────────────────────────────────────────────────────
            FormSectionTitle(stringResource(R.string.section_notes))
            SectionCard {
                OutlinedTextField(
                    value = notes, onValueChange = { notes = it },
                    label = { Text(stringResource(R.string.field_notes)) },
                    minLines = 3, modifier = Modifier.fillMaxWidth(),
                )
            }

            // ── Custom Fields ────────────────────────────────────────────────
            if (state.fieldDefs.isNotEmpty()) {
                FormSectionTitle(stringResource(R.string.section_custom_fields))
                SectionCard {
                    state.fieldDefs.forEach { def ->
                        val value = customValues[def.id] ?: ""
                        when (def.type) {
                            "boolean" -> ToggleButtonGroup(
                                label    = def.name,
                                options  = listOf("?", stringResource(R.string.label_yes),
                                          stringResource(R.string.label_no)),
                                selected = when (value.toBooleanStrictOrNull()) { true -> 1; false -> 2; else -> null },
                                onSelect = { idx -> customValues[def.id] = when (idx) { 1 -> "true"; 2 -> "false"; else -> "" } },
                                allowNone = true,
                            )
                            "number" -> OutlinedTextField(
                                value = value, onValueChange = { customValues[def.id] = it },
                                label = { Text(def.name) },
                                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                                singleLine = true, modifier = Modifier.fillMaxWidth(),
                            )
                            "select" -> if (def.options.isNotEmpty()) {
                                val opts = listOf("") + def.options
                                ExposedDropdownMenuForList(
                                    label = def.name,
                                    options = opts.map { it.ifBlank { stringResource(R.string.label_not_recorded) } },
                                    selectedIndex = opts.indexOf(value).coerceAtLeast(0),
                                    onSelect = { customValues[def.id] = opts[it] }
                                )
                            }
                            else -> OutlinedTextField(
                                value = value, onValueChange = { customValues[def.id] = it },
                                label = { Text(def.name) },
                                singleLine = def.type != "text",
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                }
            }

            // ── Save button ──────────────────────────────────────────────────
            Spacer(Modifier.height(4.dp))
            Button(
                onClick = {
                    val customFields = state.fieldDefs.associate { def ->
                        val raw = customValues[def.id] ?: ""
                        def.name to when (def.type) {
                            "number"  -> raw.toDoubleOrNull()
                            "boolean" -> if (raw.isBlank() && inspectionId != null) null else raw == "true"
                            else      -> raw.ifBlank { null }
                        }
                    }.filterValues { it != null }

                    vm.save(InspectionCreateRequest(
                        date               = date,
                        queenSeen          = queenSeenBool(),
                        queenColor         = queenColor,
                        broodFrames        = broodFrames.takeIf { it > 0 },
                        honeyFrames        = honeyFrames.takeIf { it > 0 },
                        mood               = moodIdx?.let { moodOptions[it] },
                        populationStrength = populationStrengthFor(populationIdx),
                        varroaLevel        = varroaLevelFor(varroaIdx),
                        swarmCellsSeen     = swarmCellsBool(),
                        treatmentApplied   = treatment.ifBlank { null },
                        feedingDone        = feedingBool(),
                        feedingType        = feedingTypeIdx?.let { FEEDING_TYPES[it] },
                        weightKg           = weightKg.toDoubleOrNull(),
                        notes              = notes.ifBlank { null },
                        customFields       = customFields,
                    ))
                },
                enabled  = !state.isLoading && (inspectionId == null || state.existing != null),
                modifier = Modifier.fillMaxWidth().height(56.dp),
                shape    = MaterialTheme.shapes.medium,
            ) {
                if (state.isLoading)
                    CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp,
                        color = MaterialTheme.colorScheme.onPrimary)
                else Text(stringResource(R.string.action_save), style = MaterialTheme.typography.titleMedium)
            }
            Spacer(Modifier.height(16.dp))
        }
        }
    }
}

@Composable
private fun FormSectionTitle(text: String) {
    Text(
        text  = text,
        style = MaterialTheme.typography.titleSmall,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.padding(top = 4.dp),
    )
}
