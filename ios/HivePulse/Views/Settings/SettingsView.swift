import SwiftUI
import UIKit

struct SettingsView: View {
    @EnvironmentObject var authVM: AuthViewModel
    @StateObject private var newsVM = NewsViewModel()
    /// Only to warn before deleting: a subscription this app cannot cancel (#494).
    @State private var subscription: SubscriptionOut?
    @State private var name = ""
    @State private var locale = "en"
    /// What the picker said when the profile loaded, so that saving a changed *name* is not
    /// mistaken for choosing a language: the profile's locale is not what the phone shows.
    @State private var loadedLocale = ""
    @State private var isSaving = false

    // Password change
    @State private var currentPassword = ""
    @State private var newPassword = ""
    @State private var confirmPassword = ""
    @State private var isChangingPassword = false
    @State private var passwordError: String?
    @State private var passwordSuccess = false

    // Delete account
    @State private var showDeleteConfirm = false
    @State private var isDeleting = false

    @StateObject private var regionVM = RegionViewModel()

    // Reminder settings
    @State private var reminderEnabled = true
    @State private var reminderIntervalDays = 7
    @State private var reminderSeasonStart = 4
    @State private var reminderSeasonEnd = 8
    @State private var reminderEmailEnabled = false
    @State private var reminderAllYear = false
    @State private var isSavingReminder = false
    @State private var reminderSaveSuccess = false

    // Export
    @State private var apiaries: [ApiaryOut] = []
    @State private var showExportSheet = false
    @State private var exportApiaryIndex = 0
    @State private var exportFormat = "json"
    @State private var isExporting = false
    @State private var exportError: String?
    @State private var shareItems: [Any] = []
    @State private var showShareSheet = false

    // Diagnostics
    @State private var isSendingTestReport = false
    /// Sentry's id for the test report, so it can be found again in the dashboard.
    @State private var testReportId: String?
    @State private var testReportFailed = false

    private let locales = [("en", "English"), ("fr", "Français"), ("de", "Deutsch"), ("es", "Español"), ("pl", "Polski")]
    private let apiaryService = ApiaryService()
    private let exportService = ExportService()

    var body: some View {
        Form {
            // MARK: - QR Codes
            Section {
                NavigationLink(destination: FieldDefinitionsView()) {
                    Label(NSLocalizedString("fielddefs.title", comment: ""), systemImage: "slider.horizontal.3")
                }
            }

            // MARK: - Supporter
            // High up and its own row, because a store reviewer who cannot find the purchase
            // rejects the build, and because somebody looking for what they pay for looks here
            // first. The same position on Android.
            Section {
                NavigationLink {
                    SupporterView(userID: authVM.currentUser?.id) {
                        Task { await authVM.loadProfile() }
                    }
                } label: {
                    Label(NSLocalizedString("supporter.title", comment: ""),
                          systemImage: "star.circle")
                }
                .accessibilityIdentifier("settingsSupporter")
            } footer: {
                // Says which it is without a second request: the flag is already on the account.
                Text(NSLocalizedString(isSupporter ? "supporter.settings.active"
                                                   : "supporter.settings.inactive", comment: ""))
            }

            // MARK: - News (#736)
            // Right under Supporter, the same place on Android. The count says there is
            // something this device has not opened yet.
            Section {
                NavigationLink {
                    NewsView()
                } label: {
                    HStack {
                        Label(NSLocalizedString("news.title", comment: ""), systemImage: "bell")
                        if newsVM.unseenCount > 0 {
                            Spacer()
                            Text("\(newsVM.unseenCount)")
                                .font(.caption.weight(.bold))
                                .foregroundColor(.white)
                                .padding(.horizontal, 7).padding(.vertical, 2)
                                .background(Color.hpAmberDark)
                                .clipShape(Capsule())
                                .accessibilityIdentifier("newsUnreadDot")
                        }
                    }
                }
                .accessibilityIdentifier("settingsNews")
            }

            // MARK: - Profile
            Section(NSLocalizedString("section.profile", comment: "")) {
                if let user = authVM.currentUser {
                    Text(user.email).foregroundColor(.secondary)
                }
                TextField(NSLocalizedString("field.name", comment: ""), text: $name)
                Picker(NSLocalizedString("field.language", comment: ""), selection: $locale) {
                    ForEach(locales, id: \.0) { code, label in
                        Text(label).tag(code)
                    }
                }
            }

            Section {
                Button {
                    Task { await save() }
                } label: {
                    HStack {
                        if isSaving { ProgressView() }
                        Text(NSLocalizedString("action.saveProfile", comment: ""))
                    }
                }
                .disabled(isSaving)
            }

            // MARK: - Change Password
            // An account made through Apple or Google has no password, so there is nothing to
            // change, and asking the server to would only be refused.
            if authVM.currentUser?.canChangePassword ?? true {
                Section(NSLocalizedString("section.changePassword", comment: "")) {
                    SecureField(NSLocalizedString("field.currentPassword", comment: ""), text: $currentPassword)
                    SecureField(NSLocalizedString("field.newPassword", comment: ""), text: $newPassword)
                        .accessibilityIdentifier("newPasswordField")
                    SecureField(NSLocalizedString("field.confirmPassword", comment: ""), text: $confirmPassword)
                        .accessibilityIdentifier("confirmPasswordField")

                    if let err = passwordError {
                        Text(err).foregroundColor(.red).font(.caption)
                    }
                    if passwordSuccess {
                        Text(NSLocalizedString("alert.passwordChanged", comment: ""))
                            .foregroundColor(.green).font(.caption)
                    }
                }

                Section {
                    Button {
                        Task { await doChangePassword() }
                    } label: {
                        HStack {
                            if isChangingPassword { ProgressView() }
                            Text(NSLocalizedString("action.changePassword", comment: ""))
                        }
                    }
                    .disabled(isChangingPassword || currentPassword.isEmpty || newPassword.isEmpty || confirmPassword.isEmpty)
                }
            }

            // MARK: - Inspection Reminders
            Section(NSLocalizedString("section.reminders", comment: "")) {
                Toggle(NSLocalizedString("reminder.enabled", comment: ""), isOn: $reminderEnabled)
                    .accessibilityIdentifier("reminderEnabledToggle")
                if reminderEnabled {
                    Toggle(NSLocalizedString("reminder.emailEnabled", comment: ""), isOn: $reminderEmailEnabled)
                        .accessibilityIdentifier("reminderEmailToggle")
                    Text(NSLocalizedString("reminder.emailHint", comment: ""))
                        .font(.caption)
                        .foregroundColor(.secondary)
                    Stepper(
                        String(format: NSLocalizedString("reminder.intervalFormat", comment: ""), reminderIntervalDays),
                        value: $reminderIntervalDays, in: 1...365
                    )
                    Toggle(NSLocalizedString("reminder.allYear", comment: ""), isOn: $reminderAllYear)
                        .accessibilityIdentifier("reminderAllYearToggle")
                    if !reminderAllYear {
                        Picker(NSLocalizedString("reminder.seasonStart", comment: ""), selection: $reminderSeasonStart) {
                            ForEach(1...12, id: \.self) { m in Text(monthName(m)).tag(m) }
                        }
                        Picker(NSLocalizedString("reminder.seasonEnd", comment: ""), selection: $reminderSeasonEnd) {
                            ForEach(1...12, id: \.self) { m in Text(monthName(m)).tag(m) }
                        }
                    }
                    Text(seasonSummary)
                        .font(.caption)
                        .foregroundColor(.secondary)
                    if !season.contains(month: ReminderSeason.serverMonth()) {
                        Text(String(format: NSLocalizedString("reminder.seasonNone", comment: ""),
                                    monthName(ReminderSeason.serverMonth())))
                            .font(.caption)
                            .foregroundColor(.orange)
                    }
                }
                if reminderSaveSuccess {
                    Text(NSLocalizedString("reminder.saved", comment: ""))
                        .foregroundColor(.green).font(.caption)
                }
            }

            Section {
                Button {
                    Task { await saveReminderSettings() }
                } label: {
                    HStack {
                        if isSavingReminder { ProgressView() }
                        Text(NSLocalizedString("reminder.saveButton", comment: ""))
                    }
                }
                .disabled(isSavingReminder)
                .accessibilityIdentifier("saveReminderButton")
            }

            // MARK: - Region (where the beekeeper's year is moved to)
            RegionSettingsSections(vm: regionVM)

            // MARK: - Export
            if !apiaries.isEmpty {
                Section(NSLocalizedString("section.export", comment: "")) {
                    Button {
                        showExportSheet = true
                    } label: {
                        Label(NSLocalizedString("action.exportData", comment: ""), systemImage: "square.and.arrow.up")
                    }
                }
            }

            if let err = exportError {
                Section {
                    Text(err).foregroundColor(.red).font(.caption)
                }
            }

            // MARK: - Admin
            if authVM.currentUser?.isAdmin == true {
                Section {
                    NavigationLink(destination: AdminView()) {
                        Label(NSLocalizedString("admin.title", comment: ""), systemImage: "shield.lefthalf.filled")
                    }
                }
            }

            // MARK: - Help
            Section {
                Link(destination: URL(string: "https://hivepulse.multihead.de/\(locale)/help")!) {
                    Label(NSLocalizedString("action.help", comment: ""), systemImage: "questionmark.circle")
                }
                // A tester needs a way back, and the app had none. TestFlight's own feedback
                // cannot be opened from inside an app, so this is a mail with the build
                // already in it -- otherwise every report starts by asking which one it was.
                Link(destination: feedbackMail) {
                    Label(NSLocalizedString("action.feedback", comment: ""), systemImage: "envelope")
                }
                .accessibilityIdentifier("feedbackLink")
                // What is new, and the full list of features: the same page on every platform.
                Link(destination: URL(string: "https://hivepulse.multihead.de/\(locale)/release-notes")!) {
                    Label(NSLocalizedString("action.releaseNotes", comment: ""), systemImage: "list.bullet.rectangle")
                }
                .accessibilityIdentifier("releaseNotesLink")
                NavigationLink(destination: TourListView()) {
                    Label(NSLocalizedString("tour.listTitle", comment: ""), systemImage: "sparkles")
                }
                .accessibilityIdentifier("guidedToursLink")
            }

            // MARK: - Diagnostics
            // The version a tester reads out, and proof that crash reporting actually leaves
            // this iPhone. Without the button, a silent reporting channel is
            // indistinguishable from a healthy one.
            Section(NSLocalizedString("diagnostics.title", comment: "")) {
                Text(String(format: NSLocalizedString("diagnostics.version", comment: ""), appVersion, appBuild))
                    .font(.footnote)
                    .foregroundStyle(Color.hpStone500)

                let sentryDsn = Bundle.main.object(forInfoDictionaryKey: "SENTRY_DSN") as? String
                if CrashReporting.offersTestReport(dsn: sentryDsn, isAdmin: authVM.currentUser?.isAdmin == true) {
                    Button {
                        Task { await sendTestReport() }
                    } label: {
                        HStack {
                            if isSendingTestReport { ProgressView() }
                            Label(NSLocalizedString("diagnostics.sendTestReport", comment: ""),
                                  systemImage: "paperplane")
                        }
                    }
                    .disabled(isSendingTestReport)
                    .accessibilityIdentifier("sendTestReportButton")

                    if let testReportId {
                        Text(String(format: NSLocalizedString("diagnostics.sent", comment: ""), testReportId))
                            .font(.footnote)
                            .foregroundStyle(Color.hpStone500)
                    }
                    if testReportFailed {
                        Text(NSLocalizedString("diagnostics.failed", comment: ""))
                            .font(.footnote)
                            .foregroundStyle(Color.hpRed)
                    }
                } else if !CrashReporting.isConfigured(sentryDsn) {
                    Text(NSLocalizedString("diagnostics.off", comment: ""))
                        .font(.footnote)
                        .foregroundStyle(Color.hpStone500)
                }
            }

            // MARK: - Log Out
            Section {
                Button(role: .destructive) {
                    Task { await authVM.askLogout() }
                } label: {
                    Label(NSLocalizedString("action.logout", comment: ""), systemImage: "rectangle.portrait.and.arrow.right")
                }
            }

            // MARK: - Danger Zone
            Section(NSLocalizedString("section.dangerZone", comment: "")) {
                Button(role: .destructive) {
                    showDeleteConfirm = true
                } label: {
                    HStack {
                        if isDeleting { ProgressView() }
                        Label(NSLocalizedString("action.deleteAccount", comment: ""),
                              systemImage: "trash")
                    }
                }
                .disabled(isDeleting)
            }

            Section {
                HStack {
                    Text("HivePulse").foregroundColor(.secondary)
                    Spacer()
                    Text(String(format: NSLocalizedString("diagnostics.version", comment: ""), appVersion, appBuild))
                        .foregroundColor(.secondary)
                        .accessibilityIdentifier("appVersionLabel")
                }
            }
        }
        .navigationTitle(NSLocalizedString("tab.settings", comment: ""))
        .task { await newsVM.load() }
        .hpScreenBackground()
        .task {
            name   = authVM.currentUser?.name ?? ""
            locale = AppLanguage.effective(profileLocale: authVM.currentUser?.locale)
            loadedLocale = locale
            apiaries = (try? await apiaryService.list().items) ?? []
            // Silently. Not knowing about a subscription is no reason to spoil Settings, and the
            // public delete-account page covers the general case anyway.
            subscription = try? await SubscriptionService().mine()
            await authVM.loadReminderSettings()
            if let r = authVM.reminderSettings {
                reminderEnabled       = r.reminderEnabled
                reminderIntervalDays  = r.reminderIntervalDays
                // A whole year keeps the default months, for whoever switches "all year" off again.
                reminderAllYear       = ReminderSeason(start: r.reminderSeasonStart, end: r.reminderSeasonEnd).kind == .allYear
                if !reminderAllYear {
                    reminderSeasonStart = r.reminderSeasonStart
                    reminderSeasonEnd   = r.reminderSeasonEnd
                }
                reminderEmailEnabled  = r.reminderEmailEnabled ?? false
            }
        }
        .confirmationDialog(
            logoutQuestion,
            isPresented: Binding(
                get: { authVM.logoutPending != nil && !authVM.isUploadingPending },
                // Dismissing answers the question; an upload that is running keeps it.
                set: { if !$0 && !authVM.isUploadingPending { authVM.logoutPending = nil } }
            ),
            titleVisibility: .visible
        ) {
            if (authVM.logoutPending ?? 0) == 0 {
                Button(NSLocalizedString("action.logout", comment: ""), role: .destructive) {
                    Task { await authVM.logout() }
                }
            } else {
                Button(NSLocalizedString("action.uploadNow", comment: "")) {
                    authVM.isUploadingPending = true
                    Task {
                        // The dialog has to be gone before it can ask again.
                        try? await Task.sleep(nanoseconds: 600_000_000)
                        await authVM.uploadThenLogout()
                    }
                }
                Button(NSLocalizedString("action.discardLogout", comment: ""), role: .destructive) {
                    Task { await authVM.logout() }
                }
            }
        }
        .alert(
            NSLocalizedString("alert.deleteAccountConfirm", comment: ""),
            isPresented: $showDeleteConfirm
        ) {
            Button(NSLocalizedString("alert.deleteAccountAction", comment: ""), role: .destructive) {
                Task { await doDeleteAccount() }
            }
            Button(NSLocalizedString("action.cancel", comment: ""), role: .cancel) {}
        } message: {
            // Named, not listed. The account knows where the subscription was bought; telling
            // somebody to go and check all three stores is how a warning becomes wallpaper.
            Text(NSLocalizedString("alert.deleteAccountMessage", comment: "")
                 + (deleteSubscriptionWarning.map { "\n\n" + $0 } ?? ""))
        }
        .sheet(isPresented: $showExportSheet) {
            ExportPickerView(
                apiaries: apiaries,
                selectedIndex: $exportApiaryIndex,
                format: $exportFormat,
                isExporting: isExporting,
                onExport: {
                    Task { await doExport() }
                }
            )
        }
        .sheet(isPresented: $showShareSheet) {
            ShareSheet(items: shareItems)
        }
    }

    // MARK: - Actions

    private func save() async {
        isSaving = true
        await authVM.updateProfile(name: name, locale: locale)
        isSaving = false
        // Only when the server accepted it: the picker says what language the app speaks, and
        // it should not change on a save that failed.
        if authVM.errorMessage == nil {
            if locale != loadedLocale { AppLanguage.choose(locale) }
            loadedLocale = locale
        }
    }

    private func doChangePassword() async {
        passwordError = nil
        passwordSuccess = false

        guard newPassword == confirmPassword else {
            passwordError = NSLocalizedString("alert.passwordMismatch", comment: "")
            return
        }
        guard newPassword.count >= 8 else {
            passwordError = NSLocalizedString("alert.passwordTooShort", comment: "")
            return
        }

        isChangingPassword = true
        await authVM.changePassword(currentPassword: currentPassword, newPassword: newPassword)
        isChangingPassword = false

        if authVM.errorMessage == nil {
            passwordSuccess = true
            currentPassword = ""
            newPassword = ""
            confirmPassword = ""
        } else {
            passwordError = authVM.errorMessage
            authVM.errorMessage = nil
        }
    }

    /// The one sentence that fits this account, or none. A courtesy grant costs nothing, so
    /// "cancel it or you keep being charged" would be a lie there.
    /// An admin grant counts, the way it does everywhere else: `is_supporter` is derived from
    /// all four sources, and the row must not tell a contributor they are not one.
    private var isSupporter: Bool {
        authVM.currentUser?.isSupporter == true
    }

    private var deleteSubscriptionWarning: String? {
        guard let subscription, subscription.grantsAccess else { return nil }
        switch subscription.source {
        case "apple":  return NSLocalizedString("delete.subApple", comment: "")
        case "google": return NSLocalizedString("delete.subGoogle", comment: "")
        case "manual": return NSLocalizedString("delete.subManual", comment: "")
        default:       return NSLocalizedString("delete.subWeb", comment: "")
        }
    }

    private var logoutQuestion: String {
        let pending = authVM.logoutPending ?? 0
        if pending == 0 { return NSLocalizedString("alert.logoutConfirm", comment: "") }
        let key = authVM.uploadIncomplete ? "alert.logoutUploadIncomplete" : "alert.logoutPending"
        return String(format: NSLocalizedString(key, comment: ""), pending)
    }

    private func doDeleteAccount() async {
        isDeleting = true
        await authVM.deleteAccount()
        isDeleting = false
    }

    private var appVersion: String { FeedbackMail.appVersion }

    private var appBuild: String { FeedbackMail.appBuild }

    /// A mail with the build already in the subject, so a report does not start by asking
    /// which one it came from. Built in `FeedbackMail`, because the card on the apiary list
    /// offers the same mail and two copies of an address drift (#546).
    private var feedbackMail: URL { FeedbackMail.url }

    private func sendTestReport() async {
        isSendingTestReport = true
        testReportId = nil
        testReportFailed = false

        let id = await CrashReporting.sendTestReport()

        isSendingTestReport = false
        // No id means reporting is off in this build, which is a failure to report honestly
        // rather than a success with nothing to show.
        testReportId = id
        testReportFailed = id == nil
    }

    /// What gets saved: "all year" is January to December.
    private var season: ReminderSeason {
        reminderAllYear ? ReminderSeason(start: 1, end: 12)
                        : ReminderSeason(start: reminderSeasonStart, end: reminderSeasonEnd)
    }

    private var seasonSummary: String {
        let from = monthName(season.start)
        let to = monthName(season.end)
        switch season.kind {
        case .allYear: return NSLocalizedString("reminder.seasonAllYear", comment: "")
        case .one:     return String(format: NSLocalizedString("reminder.seasonOne", comment: ""), from)
        case .range:   return String(format: NSLocalizedString("reminder.seasonRange", comment: ""), from, to)
        case .wraps:   return String(format: NSLocalizedString("reminder.seasonWraps", comment: ""), from, to)
        }
    }

    private func saveReminderSettings() async {
        isSavingReminder = true
        reminderSaveSuccess = false
        let update = ReminderSettingsUpdate(
            reminderEnabled:      reminderEnabled,
            reminderIntervalDays: reminderIntervalDays,
            reminderSeasonStart:  season.start,
            reminderSeasonEnd:    season.end,
            reminderEmailEnabled: reminderEmailEnabled
        )
        await authVM.updateReminderSettings(update)
        isSavingReminder = false
        if authVM.errorMessage == nil {
            reminderSaveSuccess = true
        }
    }

    private func monthName(_ month: Int) -> String {
        let fmt = DateFormatter()
        fmt.locale = Locale.current
        return fmt.standaloneMonthSymbols[month - 1]
    }

    private func doExport() async {
        guard exportApiaryIndex < apiaries.count else { return }
        let apiary = apiaries[exportApiaryIndex]
        isExporting = true
        exportError = nil
        showExportSheet = false
        do {
            let data = try await exportService.exportApiary(apiaryId: apiary.id, format: exportFormat)
            let ext = exportFormat == "csv" ? "csv" : "json"
            let safe = apiary.name.replacingOccurrences(of: "[^a-zA-Z0-9_-]", with: "_", options: .regularExpression)
            let filename = "HivePulse_\(safe)_inspections.\(ext)"
            let url = FileManager.default.temporaryDirectory.appendingPathComponent(filename)
            try data.write(to: url)
            shareItems = [url]
            showShareSheet = true
        } catch {
            exportError = error.localizedDescription
        }
        isExporting = false
    }
}

// MARK: - Export picker sheet

private struct ExportPickerView: View {
    let apiaries: [ApiaryOut]
    @Binding var selectedIndex: Int
    @Binding var format: String
    let isExporting: Bool
    let onExport: () -> Void
    @Environment(\.dismiss) var dismiss

    var body: some View {
        NavigationStack {
            Form {
                if apiaries.count > 1 {
                    Section(NSLocalizedString("label.selectApiary", comment: "")) {
                        Picker("", selection: $selectedIndex) {
                            ForEach(apiaries.indices, id: \.self) { i in
                                Text(apiaries[i].name).tag(i)
                            }
                        }
                        .pickerStyle(.wheel)
                        .labelsHidden()
                    }
                }

                Section(NSLocalizedString("label.selectFormat", comment: "")) {
                    Picker("", selection: $format) {
                        Text("JSON").tag("json")
                        Text("CSV").tag("csv")
                    }
                    .pickerStyle(.segmented)
                    .labelsHidden()
                }

                Section {
                    Button {
                        onExport()
                    } label: {
                        HStack {
                            if isExporting { ProgressView() }
                            Text(NSLocalizedString("action.download", comment: ""))
                        }
                    }
                    .disabled(isExporting)
                }
            }
            .navigationTitle(NSLocalizedString("action.exportData", comment: ""))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(NSLocalizedString("action.cancel", comment: "")) { dismiss() }
                }
            }
        }
    }
}

// MARK: - UIActivityViewController wrapper

struct ShareSheet: UIViewControllerRepresentable {
    let items: [Any]

    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }

    func updateUIViewController(_ uiViewController: UIActivityViewController, context: Context) {}
}

/// The reminder season: a first and a last month, both included. A first month after the last one is
/// a season across the new year, which is how the server reads it.
struct ReminderSeason: Equatable {
    enum Kind: Equatable { case allYear, one, range, wraps }

    let start: Int
    let end: Int

    var kind: Kind {
        if end % 12 + 1 == start { return .allYear }
        if start == end { return .one }
        return start < end ? .range : .wraps
    }

    func contains(month: Int) -> Bool {
        start <= end ? (month >= start && month <= end) : (month >= start || month <= end)
    }

    /// The server decides by the UTC month.
    static func serverMonth(_ now: Date = Date()) -> Int {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(identifier: "UTC") ?? .current
        return calendar.component(.month, from: now)
    }
}
