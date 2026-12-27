package com.hivepulse.app.ui.settings

import com.hivepulse.app.ui.common.displayMessage
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.ExitToApp
import androidx.compose.material.icons.filled.Build
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.firebase.messaging.FirebaseMessaging
import com.hivepulse.app.BuildConfig
import com.hivepulse.app.R
import com.hivepulse.app.ui.common.asErrorText
import com.hivepulse.app.data.local.AppLanguage
import com.hivepulse.app.monitoring.CrashReporting
import com.hivepulse.app.ui.common.NumberStepper
import com.hivepulse.app.ui.common.ToggleButtonGroup
import com.hivepulse.app.data.api.ApiaryOut
import com.hivepulse.app.data.api.ReminderSettingsOut
import com.hivepulse.app.data.api.ReminderSettingsUpdate
import com.hivepulse.app.data.api.UserOut
import com.hivepulse.app.data.repository.ApiaryRepository
import com.hivepulse.app.data.repository.AuthRepository
import com.hivepulse.app.data.repository.ExportRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import javax.inject.Inject
import com.hivepulse.app.data.api.SubscriptionOut
import com.hivepulse.app.data.api.grantsAccess
import com.hivepulse.app.data.repository.SubscriptionRepository

data class SettingsState(
    val user: UserOut? = null,
    val apiaries: List<ApiaryOut> = emptyList(),
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val isChangingPassword: Boolean = false,
    val passwordChanged: Boolean = false,
    val isDeleting: Boolean = false,
    val isExporting: Boolean = false,
    val exportMessage: String? = null,
    val error: String? = null,
    val loggedOut: Boolean = false,
    val deleted: Boolean = false,
    /** Only to warn before deleting: a subscription this app cannot cancel (#494). */
    val subscription: SubscriptionOut? = null,
    val reminderSettings: ReminderSettingsOut? = null,
    val isSavingReminder: Boolean = false,
    val reminderSaved: Boolean = false,
    val isSendingTestReport: Boolean = false,
    /** Sentry's id for the test report, so it can be found again in the dashboard. */
    val testReportId: String? = null,
    val testReportFailed: Boolean = false
)

@HiltViewModel
class SettingsViewModel @Inject constructor(
    private val repo: AuthRepository,
    private val apiaryRepo: ApiaryRepository,
    private val exportRepo: ExportRepository,
    private val subscriptionRepo: SubscriptionRepository,
) : ViewModel() {

    private val _state = MutableStateFlow(SettingsState())
    val state = _state.asStateFlow()

    init { load() }

    private fun load() = viewModelScope.launch {
        _state.update { it.copy(isLoading = true) }
        runCatching {
            val user = repo.getMe()
            val apiaries = apiaryRepo.list()
            _state.update { it.copy(isLoading = false, user = user, apiaries = apiaries) }
        }.onFailure { e ->
            _state.update { it.copy(isLoading = false, error = e.displayMessage()) }
        }
        loadReminderSettings()
        tryRegisterFcmToken()
        // Silently. Not knowing about a subscription is no reason to spoil Settings, and the
        // public delete-account page covers the general case anyway.
        runCatching { subscriptionRepo.mine() }
            .onSuccess { s -> _state.update { it.copy(subscription = s) } }
    }

    internal fun loadReminderSettings() = viewModelScope.launch {
        runCatching { repo.getReminderSettings() }
            .onSuccess { r -> _state.update { it.copy(reminderSettings = r) } }
        // Best-effort: silently ignore failures (e.g. unauthenticated)
    }

    fun saveReminderSettings(update: ReminderSettingsUpdate) = viewModelScope.launch {
        _state.update { it.copy(isSavingReminder = true, reminderSaved = false) }
        runCatching { repo.updateReminderSettings(update) }
            .onSuccess { r -> _state.update { it.copy(isSavingReminder = false, reminderSettings = r, reminderSaved = true) } }
            .onFailure { e -> _state.update { it.copy(isSavingReminder = false, error = e.displayMessage()) } }
    }

    fun clearReminderSaved() = _state.update { it.copy(reminderSaved = false) }

    private fun tryRegisterFcmToken() = viewModelScope.launch {
        runCatching {
            val token = FirebaseMessaging.getInstance().token.await()
            repo.registerFcmToken(token)
        }
        // Best-effort: silently ignore if Firebase not configured
    }

    fun updateName(name: String) = viewModelScope.launch {
        _state.update { it.copy(isSaving = true) }
        runCatching { repo.updateMe(name, null) }
            .onSuccess { u -> _state.update { it.copy(isSaving = false, user = u) } }
            .onFailure { e -> _state.update { it.copy(isSaving = false, error = e.displayMessage()) } }
    }

    fun updateLocale(locale: String) = viewModelScope.launch {
        runCatching { repo.updateMe(null, locale) }
            .onSuccess { u -> _state.update { it.copy(user = u) } }
            .onFailure { e -> _state.update { it.copy(error = e.displayMessage()) } }
    }

    fun changePassword(currentPassword: String, newPassword: String) = viewModelScope.launch {
        _state.update { it.copy(isChangingPassword = true, error = null, passwordChanged = false) }
        runCatching { repo.changePassword(currentPassword, newPassword) }
            .onSuccess { _state.update { it.copy(isChangingPassword = false, passwordChanged = true) } }
            .onFailure { e -> _state.update { it.copy(isChangingPassword = false, error = e.displayMessage()) } }
    }

    fun deleteAccount() = viewModelScope.launch {
        _state.update { it.copy(isDeleting = true, error = null) }
        runCatching { repo.deleteAccount() }
            .onSuccess { _state.update { it.copy(isDeleting = false, deleted = true) } }
            .onFailure { e -> _state.update { it.copy(isDeleting = false, error = e.displayMessage()) } }
    }

    fun exportApiary(apiary: ApiaryOut, format: String) = viewModelScope.launch {
        _state.update { it.copy(isExporting = true, exportMessage = null) }
        runCatching { exportRepo.exportApiary(apiary.id, apiary.name, format) }
            .onSuccess { name -> _state.update { it.copy(isExporting = false, exportMessage = name) } }
            .onFailure { e -> _state.update { it.copy(isExporting = false, error = e.displayMessage()) } }
    }

    fun logout() = viewModelScope.launch {
        runCatching { repo.logout() }
        _state.update { it.copy(loggedOut = true) }
    }

    /** Swapped out in unit tests; the real one talks to the Sentry SDK. */
    internal var testReportSender: suspend () -> String? = { CrashReporting.sendTestReport() }

    fun sendTestReport() = viewModelScope.launch {
        _state.update { it.copy(isSendingTestReport = true, testReportId = null, testReportFailed = false) }
        runCatching { testReportSender() }
            // A null id means reporting is switched off in this build, which is a failure to
            // report honestly rather than a success with nothing to show.
            .onSuccess { id -> _state.update { it.copy(isSendingTestReport = false, testReportId = id, testReportFailed = id == null) } }
            .onFailure { _state.update { it.copy(isSendingTestReport = false, testReportFailed = true) } }
    }

    fun clearError() = _state.update { it.copy(error = null) }
    fun clearExportMessage() = _state.update { it.copy(exportMessage = null) }
    fun clearPasswordChanged() = _state.update { it.copy(passwordChanged = false) }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(
    onLogout: () -> Unit,
    onBack: () -> Unit,
    onAdminClick: () -> Unit = {},
    onCustomFieldsClick: () -> Unit = {},
    onSupporterClick: () -> Unit = {},
    onToursClick: () -> Unit = {},
    onNewsClick: () -> Unit = {},
    vm: SettingsViewModel = hiltViewModel(),
    newsVm: com.hivepulse.app.ui.news.NewsViewModel = hiltViewModel(),
    regionVm: com.hivepulse.app.ui.calendar.RegionViewModel = hiltViewModel(),
) {
    val state by vm.state.collectAsState()
    val news by newsVm.state.collectAsState()
    LaunchedEffect(Unit) { newsVm.load() }
    val context = androidx.compose.ui.platform.LocalContext.current
    LaunchedEffect(state.loggedOut) { if (state.loggedOut) onLogout() }
    LaunchedEffect(state.deleted)   { if (state.deleted) onLogout() }

    var editName      by remember { mutableStateOf("") }
    var editingName   by remember { mutableStateOf(false) }
    var showLogout    by remember { mutableStateOf(false) }
    var showDeleteConfirm by remember { mutableStateOf(false) }
    var showExport    by remember { mutableStateOf(false) }
    var exportFormat  by remember { mutableStateOf("json") }
    var exportApiary  by remember { mutableStateOf<ApiaryOut?>(null) }

    // Password change local state
    var currentPw  by remember { mutableStateOf("") }
    var newPw      by remember { mutableStateOf("") }
    var confirmPw  by remember { mutableStateOf("") }
    var pwError    by remember { mutableStateOf<String?>(null) }

    val snackbarHostState = remember { SnackbarHostState() }
    LaunchedEffect(state.exportMessage) {
        state.exportMessage?.let {
            snackbarHostState.showSnackbar(message = "Saved to Downloads: $it")
            vm.clearExportMessage()
        }
    }
    LaunchedEffect(state.passwordChanged) {
        if (state.passwordChanged) {
            currentPw = ""
            newPw = ""
            confirmPw = ""
            pwError = null
            snackbarHostState.showSnackbar(message = "Password changed successfully.")
            vm.clearPasswordChanged()
        }
    }
    LaunchedEffect(state.reminderSaved) {
        if (state.reminderSaved) {
            snackbarHostState.showSnackbar(message = "Reminder settings saved.")
            vm.clearReminderSaved()
        }
    }

    LaunchedEffect(state.user) {
        state.user?.let { if (editName.isEmpty()) editName = it.name }
    }

    val locales      = listOf("en", "fr", "de", "es", "pl")
    val localeLabels = listOf("English", "Français", "Deutsch", "Español", "Polski")

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(stringResource(R.string.screen_settings)) },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, null) } }
            )
        },
        snackbarHost = { SnackbarHost(snackbarHostState) }
    ) { padding ->
        when {
            state.isLoading -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
            else -> Column(
                Modifier.fillMaxSize().padding(padding).padding(16.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                state.error?.let {
                    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.errorContainer)) {
                        Text(it.asErrorText(), Modifier.padding(12.dp), color = MaterialTheme.colorScheme.onErrorContainer)
                    }
                }

                state.user?.let { user ->
                    // Custom fields
                    Text(stringResource(R.string.fielddefs_title), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                    OutlinedButton(
                        onClick  = onCustomFieldsClick,
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(Icons.Default.Tune, null, Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(stringResource(R.string.fielddefs_manage))
                    }

                    // Supporter. High up and its own row, because a store reviewer who cannot
                    // find the purchase rejects the build, and because somebody looking for what
                    // they pay for looks here first. Same position and same wording as the
                    // iPhone's: one button, the sentence underneath.
                    OutlinedButton(
                        onClick  = onSupporterClick,
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(Icons.Default.Star, null, Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(stringResource(R.string.supporter_title))
                    }
                    Text(
                        // Says which it is without a second request: the flag is on the account.
                        stringResource(
                            if (user.isSupporter) R.string.supporter_settings_active
                            else R.string.supporter_settings_inactive
                        ),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )

                    // News (#736): right under Supporter, the same place on the iPhone. The dot says
                    // there is something this device has not opened yet.
                    OutlinedButton(
                        onClick  = onNewsClick,
                        modifier = Modifier.fillMaxWidth().testTag("newsButton")
                    ) {
                        Icon(Icons.Default.Notifications, null, Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(stringResource(R.string.news_title))
                        if (news.unseenCount > 0) {
                            Spacer(Modifier.width(8.dp))
                            Badge(modifier = Modifier.testTag("newsUnreadDot")) { Text("${news.unseenCount}") }
                        }
                    }

                    // Account info
                    Text(stringResource(R.string.section_account), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                    OutlinedTextField(
                        value = user.email,
                        onValueChange = {},
                        readOnly = true,
                        label = { Text(stringResource(R.string.field_email)) },
                        modifier = Modifier.fillMaxWidth()
                    )

                    // Display name
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        OutlinedTextField(
                            value = editName,
                            onValueChange = { editName = it; editingName = true },
                            label = { Text(stringResource(R.string.field_display_name)) },
                            singleLine = true,
                            modifier = Modifier.weight(1f)
                        )
                        if (editingName) {
                            Spacer(Modifier.width(8.dp))
                            Button(
                                onClick  = { vm.updateName(editName); editingName = false },
                                enabled  = !state.isSaving && editName.isNotBlank()
                            ) {
                                if (state.isSaving) CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
                                else Text(stringResource(R.string.action_save))
                            }
                        }
                    }

                    // Locale
                    Text(stringResource(R.string.section_language), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                    ToggleButtonGroup(
                        label    = "",
                        options  = localeLabels,
                        // What the interface is in right now, not what the server has on file: the two
                        // differ on a phone set to another language than the account.
                        selected = locales.indexOf(AppLanguage.current(context) ?: user.locale).takeIf { it >= 0 },
                        onSelect = { idx ->
                            idx?.let {
                                // The server writes emails in this language; the app shows it.
                                vm.updateLocale(locales[it])
                                AppLanguage.apply(context, locales[it])
                            }
                        },
                    )

                    // An account made through Apple or Google has no password, so there is nothing to
                    // change, and asking the server to would only be refused.
                    if (user.canChangePassword) {
                        // Change Password
                        Text(stringResource(R.string.section_change_password), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                        OutlinedTextField(
                            value = currentPw,
                            onValueChange = { currentPw = it; pwError = null },
                            label = { Text(stringResource(R.string.field_current_password)) },
                            visualTransformation = PasswordVisualTransformation(),
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = newPw,
                            onValueChange = { newPw = it; pwError = null },
                            label = { Text(stringResource(R.string.field_new_password)) },
                            visualTransformation = PasswordVisualTransformation(),
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = confirmPw,
                            onValueChange = { confirmPw = it; pwError = null },
                            label = { Text(stringResource(R.string.field_confirm_password)) },
                            visualTransformation = PasswordVisualTransformation(),
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth()
                        )
                        pwError?.let {
                            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                        }
                        Button(
                            onClick = {
                                when {
                                    newPw != confirmPw  -> pwError = "Passwords do not match."
                                    newPw.length < 8    -> pwError = "Password must be at least 8 characters."
                                    else -> {
                                        pwError = null
                                        vm.changePassword(currentPw, newPw)
                                    }
                                }
                            },
                            enabled = !state.isChangingPassword && currentPw.isNotEmpty() && newPw.isNotEmpty() && confirmPw.isNotEmpty(),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            if (state.isChangingPassword) CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
                            else Text(stringResource(R.string.action_change_password))
                        }
                    }

                    // Inspection Reminders
                    var reminderEnabled by remember(state.reminderSettings) {
                        mutableStateOf(state.reminderSettings?.reminderEnabled ?: true)
                    }
                    var reminderInterval by remember(state.reminderSettings) {
                        mutableStateOf(state.reminderSettings?.reminderIntervalDays ?: 7)
                    }
                    var seasonStart by remember(state.reminderSettings) {
                        mutableStateOf(state.reminderSettings?.reminderSeasonStart ?: 4)
                    }
                    var seasonEnd by remember(state.reminderSettings) {
                        mutableStateOf(state.reminderSettings?.reminderSeasonEnd ?: 8)
                    }
                    var emailEnabled by remember(state.reminderSettings) {
                        mutableStateOf(state.reminderSettings?.reminderEmailEnabled ?: false)
                    }

                    Text(
                        stringResource(R.string.section_reminders),
                        style = MaterialTheme.typography.titleSmall,
                        color = MaterialTheme.colorScheme.primary
                    )
                    Row(
                        Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(stringResource(R.string.reminder_enabled), style = MaterialTheme.typography.bodyMedium)
                        Switch(
                            checked = reminderEnabled,
                            onCheckedChange = { reminderEnabled = it }
                        )
                    }
                    if (reminderEnabled) {
                        Row(
                            Modifier
                                .fillMaxWidth()
                                .toggleable(
                                    value = emailEnabled,
                                    role = Role.Switch,
                                    onValueChange = { emailEnabled = it }
                                ),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                stringResource(R.string.reminder_email_enabled),
                                style = MaterialTheme.typography.bodyMedium,
                                modifier = Modifier.weight(1f)
                            )
                            Switch(checked = emailEnabled, onCheckedChange = null)
                        }
                        Text(
                            stringResource(R.string.reminder_email_hint),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                        NumberStepper(
                            label         = stringResource(R.string.reminder_interval_label),
                            value         = reminderInterval,
                            onValueChange = { reminderInterval = it },
                            min           = 1,
                            max           = 365,
                        )

                        val monthNames = listOf(
                            "Jan","Feb","Mar","Apr","May","Jun",
                            "Jul","Aug","Sep","Oct","Nov","Dec"
                        )
                        Row(
                            Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                stringResource(R.string.reminder_season_start),
                                style = MaterialTheme.typography.bodyMedium,
                                modifier = Modifier.weight(1f)
                            )
                            var expandStart by remember { mutableStateOf(false) }
                            ExposedDropdownMenuBox(expanded = expandStart, onExpandedChange = { expandStart = it }) {
                                OutlinedTextField(
                                    value = monthNames[seasonStart - 1],
                                    onValueChange = {},
                                    readOnly = true,
                                    trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = expandStart) },
                                    modifier = Modifier.menuAnchor(MenuAnchorType.PrimaryNotEditable).width(110.dp)
                                )
                                ExposedDropdownMenu(expanded = expandStart, onDismissRequest = { expandStart = false }) {
                                    monthNames.forEachIndexed { i, name ->
                                        DropdownMenuItem(
                                            text = { Text(name) },
                                            onClick = { seasonStart = i + 1; expandStart = false }
                                        )
                                    }
                                }
                            }
                        }
                        Row(
                            Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                stringResource(R.string.reminder_season_end),
                                style = MaterialTheme.typography.bodyMedium,
                                modifier = Modifier.weight(1f)
                            )
                            var expandEnd by remember { mutableStateOf(false) }
                            ExposedDropdownMenuBox(expanded = expandEnd, onExpandedChange = { expandEnd = it }) {
                                OutlinedTextField(
                                    value = monthNames[seasonEnd - 1],
                                    onValueChange = {},
                                    readOnly = true,
                                    trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = expandEnd) },
                                    modifier = Modifier.menuAnchor(MenuAnchorType.PrimaryNotEditable).width(110.dp)
                                )
                                ExposedDropdownMenu(expanded = expandEnd, onDismissRequest = { expandEnd = false }) {
                                    monthNames.forEachIndexed { i, name ->
                                        DropdownMenuItem(
                                            text = { Text(name) },
                                            onClick = { seasonEnd = i + 1; expandEnd = false }
                                        )
                                    }
                                }
                            }
                        }
                    }
                    Button(
                        onClick = {
                            vm.saveReminderSettings(
                                ReminderSettingsUpdate(
                                    reminderEnabled   = reminderEnabled,
                                    reminderIntervalDays = reminderInterval,
                                    reminderSeasonStart  = seasonStart,
                                    reminderSeasonEnd    = seasonEnd,
                                    reminderEmailEnabled = emailEnabled
                                )
                            )
                        },
                        enabled  = !state.isSavingReminder,
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        if (state.isSavingReminder)
                            CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
                        else
                            Text(stringResource(R.string.reminder_save_button))
                    }

                    // Region: where the beekeeper's year is moved to
                    val region by regionVm.state.collectAsState()
                    if (region.isLoaded) {
                        Text(stringResource(R.string.region_title), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                        com.hivepulse.app.ui.calendar.RegionForm(regionVm)
                    }

                    // Data Export
                    if (state.apiaries.isNotEmpty()) {
                        Text(stringResource(R.string.section_export), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                        OutlinedButton(
                            onClick  = {
                                exportApiary = state.apiaries.first()
                                exportFormat = "json"
                                showExport = true
                            },
                            modifier = Modifier.fillMaxWidth(),
                            enabled  = !state.isExporting
                        ) {
                            if (state.isExporting)
                                CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
                            else
                                Text(stringResource(R.string.action_export_data))
                        }
                    }

                    // Admin dashboard
                    if (user.isAdmin) {
                        Text(stringResource(R.string.section_admin), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                        OutlinedButton(
                            onClick  = onAdminClick,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(Icons.Default.Build, null, Modifier.size(18.dp))
                            Spacer(Modifier.width(8.dp))
                            Text(stringResource(R.string.action_admin_dashboard))
                        }
                    }
                }

                Spacer(Modifier.weight(1f))

                // Help
                val helpLocale = AppLanguage.current(context) ?: state.user?.locale ?: "en"
                val helpUrl = "https://hivepulse.multihead.de/$helpLocale/help"
                OutlinedButton(
                    onClick = {
                        context.startActivity(
                            android.content.Intent(android.content.Intent.ACTION_VIEW,
                                android.net.Uri.parse(helpUrl))
                        )
                    },
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(stringResource(R.string.action_help))
                }
                // A closed test needs a way back, and the app had none. This opens the Play
                // Store page, because feedback sent from there is what lands on the Play
                // Console's testing feedback page -- the record Google reads when it judges
                // whether a closed test was real. A mail would reach us and not the console.
                OutlinedButton(
                    onClick = {
                        val id = context.packageName
                        val store = android.content.Intent(
                            android.content.Intent.ACTION_VIEW,
                            android.net.Uri.parse("market://details?id=$id"))
                        // A device without the Play Store -- an emulator, a sideloaded build --
                        // has nothing that answers market:, and the crash would be ours.
                        runCatching { context.startActivity(store) }.onFailure {
                            context.startActivity(android.content.Intent(
                                android.content.Intent.ACTION_VIEW,
                                android.net.Uri.parse(
                                    "https://play.google.com/store/apps/details?id=$id")))
                        }
                    },
                    modifier = Modifier.fillMaxWidth().testTag("feedbackButton")
                ) {
                    Text(stringResource(R.string.action_feedback))
                }
                OutlinedButton(
                    onClick  = onToursClick,
                    modifier = Modifier.fillMaxWidth().testTag("guidedToursButton")
                ) {
                    Text(stringResource(R.string.tour_list_title))
                }
                // What is new, and the full list of features: the same page on every platform.
                OutlinedButton(
                    onClick = {
                        context.startActivity(
                            android.content.Intent(android.content.Intent.ACTION_VIEW,
                                android.net.Uri.parse("https://hivepulse.multihead.de/$helpLocale/release-notes"))
                        )
                    },
                    modifier = Modifier.fillMaxWidth().testTag("releaseNotesButton")
                ) {
                    Text(stringResource(R.string.action_release_notes))
                }

                // Diagnostics — the version a tester reads out, and proof that crash
                // reporting actually leaves this device. Without the button, a silent
                // reporting channel is indistinguishable from a healthy one.
                Text(
                    stringResource(R.string.section_diagnostics),
                    style = MaterialTheme.typography.titleSmall,
                    color = MaterialTheme.colorScheme.primary
                )
                Text(
                    stringResource(R.string.diagnostics_version, BuildConfig.VERSION_NAME, BuildConfig.VERSION_CODE),
                    style = MaterialTheme.typography.bodySmall
                )
                // The button is for the person who runs the project: every tap is one more event in
                // Sentry, and a tester who took it for the feedback button filled the dashboard.
                if (CrashReporting.offersTestReport(BuildConfig.SENTRY_DSN, state.user?.isAdmin == true)) {
                    OutlinedButton(
                        onClick  = { vm.sendTestReport() },
                        modifier = Modifier.fillMaxWidth(),
                        enabled  = !state.isSendingTestReport
                    ) {
                        if (state.isSendingTestReport)
                            CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
                        else
                            Text(stringResource(R.string.action_send_test_report))
                    }
                    state.testReportId?.let { id ->
                        Text(
                            stringResource(R.string.diagnostics_test_report_sent, id),
                            style = MaterialTheme.typography.bodySmall
                        )
                    }
                    if (state.testReportFailed) {
                        Text(
                            stringResource(R.string.diagnostics_test_report_failed),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.error
                        )
                    }
                } else if (!CrashReporting.isConfigured(BuildConfig.SENTRY_DSN)) {
                    Text(
                        stringResource(R.string.diagnostics_reporting_off),
                        style = MaterialTheme.typography.bodySmall
                    )
                }

                // Log out, above the danger zone as on the iPhone
                OutlinedButton(
                    onClick  = { showLogout = true },
                    modifier = Modifier.fillMaxWidth(),
                    colors   = ButtonDefaults.outlinedButtonColors(contentColor = MaterialTheme.colorScheme.error)
                ) {
                    Icon(Icons.AutoMirrored.Filled.ExitToApp, null, Modifier.size(18.dp))
                    Spacer(Modifier.width(8.dp))
                    Text(stringResource(R.string.action_logout))
                }

                // Danger Zone
                Text(stringResource(R.string.section_danger_zone), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.error)
                OutlinedButton(
                    onClick  = { showDeleteConfirm = true },
                    modifier = Modifier.fillMaxWidth(),
                    enabled  = !state.isDeleting,
                    colors   = ButtonDefaults.outlinedButtonColors(contentColor = MaterialTheme.colorScheme.error)
                ) {
                    if (state.isDeleting) CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp, color = MaterialTheme.colorScheme.error)
                    else Text(stringResource(R.string.action_delete_account))
                }
            }
        }
    }

    if (showLogout) {
        AlertDialog(
            onDismissRequest = { showLogout = false },
            title   = { Text(stringResource(R.string.action_logout)) },
            text    = { Text(stringResource(R.string.alert_logout_confirm)) },
            confirmButton = {
                TextButton(onClick = { vm.logout(); showLogout = false },
                    colors = ButtonDefaults.textButtonColors(contentColor = MaterialTheme.colorScheme.error)) {
                    Text(stringResource(R.string.action_logout))
                }
            },
            dismissButton = { TextButton(onClick = { showLogout = false }) { Text(stringResource(R.string.action_cancel)) } }
        )
    }

    if (showDeleteConfirm) {
        AlertDialog(
            onDismissRequest = { showDeleteConfirm = false },
            title   = { Text(stringResource(R.string.alert_delete_account_confirm)) },
            text    = {
                // Named, not listed. The account knows where the subscription was bought;
                // telling somebody to check all three stores is how a warning becomes wallpaper.
                val extra = state.subscription?.takeIf { it.grantsAccess }?.let { s ->
                    stringResource(
                        when (s.source) {
                            "apple"  -> R.string.delete_sub_apple
                            "google" -> R.string.delete_sub_google
                            "manual" -> R.string.delete_sub_manual
                            else     -> R.string.delete_sub_web
                        }
                    )
                }
                Text(
                    stringResource(R.string.alert_delete_account_message) +
                        (extra?.let { "\n\n" + it } ?: "")
                )
            },
            confirmButton = {
                TextButton(
                    onClick = { vm.deleteAccount(); showDeleteConfirm = false },
                    colors  = ButtonDefaults.textButtonColors(contentColor = MaterialTheme.colorScheme.error)
                ) {
                    Text(stringResource(R.string.alert_delete_account_action))
                }
            },
            dismissButton = { TextButton(onClick = { showDeleteConfirm = false }) { Text(stringResource(R.string.action_cancel)) } }
        )
    }

    if (showExport) {
        AlertDialog(
            onDismissRequest = { showExport = false },
            title = { Text(stringResource(R.string.action_export_data)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    // Apiary picker
                    if (state.apiaries.size > 1) {
                        Text(stringResource(R.string.label_select_apiary), style = MaterialTheme.typography.bodySmall)
                        state.apiaries.forEach { apiary ->
                            Row(
                                Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                RadioButton(
                                    selected = exportApiary?.id == apiary.id,
                                    onClick = { exportApiary = apiary }
                                )
                                Spacer(Modifier.width(4.dp))
                                Text(apiary.name)
                            }
                        }
                        HorizontalDivider()
                    }

                    // Format picker
                    Text(stringResource(R.string.label_select_format), style = MaterialTheme.typography.bodySmall)
                    SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                        listOf("json", "csv").forEachIndexed { idx, fmt ->
                            SegmentedButton(
                                selected = exportFormat == fmt,
                                onClick  = { exportFormat = fmt },
                                shape    = SegmentedButtonDefaults.itemShape(idx, 2)
                            ) { Text(fmt.uppercase()) }
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        exportApiary?.let { vm.exportApiary(it, exportFormat) }
                        showExport = false
                    },
                    enabled = exportApiary != null
                ) { Text(stringResource(R.string.action_download)) }
            },
            dismissButton = { TextButton(onClick = { showExport = false }) { Text(stringResource(R.string.action_cancel)) } }
        )
    }
}
