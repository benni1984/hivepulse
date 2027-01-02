import UserNotifications
import XCTest
@testable import HivePulse

@MainActor
final class AuthViewModelTests: XCTestCase {

    private var svc: MockAuthService!
    private var vm: AuthViewModel!

    override func setUp() {
        super.setUp()
        KeychainService.shared.clearAll()
        svc = MockAuthService()
        vm = AuthViewModel(service: svc)
    }

    override func tearDown() {
        KeychainService.shared.clearAll()
        super.tearDown()
    }

    func test_login_success_setsAuthenticated() async {
        await vm.login(email: "a@b.com", password: "pass")
        XCTAssertTrue(vm.isAuthenticated)
        XCTAssertNil(vm.errorMessage)
    }

    func test_login_failure_setsErrorMessage() async {
        svc.loginResult = .failure(NSError(domain: "test", code: 1,
            userInfo: [NSLocalizedDescriptionKey: "Invalid credentials"]))
        await vm.login(email: "a@b.com", password: "wrong")
        XCTAssertFalse(vm.isAuthenticated)
        XCTAssertEqual(vm.errorMessage, "Invalid credentials")
    }

    func test_register_success_setsAuthenticated() async {
        await vm.register(email: "a@b.com", password: "pass", name: "Alice", locale: "en")
        XCTAssertTrue(vm.isAuthenticated)
        XCTAssertNil(vm.errorMessage)
    }

    func test_register_failure_setsErrorMessage() async {
        svc.registerResult = .failure(NSError(domain: "test", code: 1,
            userInfo: [NSLocalizedDescriptionKey: "Email already taken"]))
        await vm.register(email: "a@b.com", password: "pass", name: "Alice", locale: "en")
        XCTAssertEqual(vm.errorMessage, "Email already taken")
    }

    func test_logout_clearsAuthentication() async {
        await vm.login(email: "a@b.com", password: "pass")
        XCTAssertTrue(vm.isAuthenticated)
        await vm.logout()
        XCTAssertFalse(vm.isAuthenticated)
        XCTAssertNil(vm.currentUser)
    }

    func test_loadProfile_populatesCurrentUser() async {
        let user = makeUser(id: "u-42", name: "Alice")
        svc.getMeResult = .success(user)
        await vm.loadProfile()
        XCTAssertEqual(vm.currentUser?.id, "u-42")
        XCTAssertEqual(vm.currentUser?.name, "Alice")
    }

    func test_updateProfile_updatesCurrentUser() async {
        let updated = makeUser(name: "New Name")
        svc.updateMeResult = .success(updated)
        await vm.updateProfile(name: "New Name", locale: "fr")
        XCTAssertEqual(vm.currentUser?.name, "New Name")
    }

    func test_updateProfile_failure_setsErrorMessage() async {
        svc.updateMeResult = .failure(NSError(domain: "test", code: 1,
            userInfo: [NSLocalizedDescriptionKey: "Update failed"]))
        await vm.updateProfile(name: "Bad", locale: "en")
        XCTAssertEqual(vm.errorMessage, "Update failed")
    }

    func test_isAuthenticated_falseWhenNoToken() {
        KeychainService.shared.clearAll()
        let freshVM = AuthViewModel(service: svc)
        XCTAssertFalse(freshVM.isAuthenticated)
    }

    func test_isAuthenticated_trueWhenTokenPresent() {
        KeychainService.shared.accessToken = "existing-token"
        let freshVM = AuthViewModel(service: svc)
        XCTAssertTrue(freshVM.isAuthenticated)
    }

    func test_changePassword_success_updatesCurrentUser() async {
        let updated = makeUser(id: "u-42", name: "Alice")
        svc.changePasswordResult = .success(updated)
        await vm.changePassword(currentPassword: "oldpass", newPassword: "newpass1")
        XCTAssertNil(vm.errorMessage)
        XCTAssertEqual(vm.currentUser?.id, "u-42")
    }

    func test_changePassword_failure_setsErrorMessage() async {
        svc.changePasswordResult = .failure(NSError(domain: "test", code: 400,
            userInfo: [NSLocalizedDescriptionKey: "Current password is incorrect"]))
        await vm.changePassword(currentPassword: "wrong", newPassword: "newpass1")
        XCTAssertEqual(vm.errorMessage, "Current password is incorrect")
    }

    func test_deleteAccount_success_clearsAuthentication() async {
        await vm.login(email: "a@b.com", password: "pass")
        XCTAssertTrue(vm.isAuthenticated)
        await vm.deleteAccount()
        XCTAssertFalse(vm.isAuthenticated)
        XCTAssertNil(vm.currentUser)
        XCTAssertNil(KeychainService.shared.accessToken)
    }

    func test_deleteAccount_failure_keepsUserAuthenticated() async {
        await vm.login(email: "a@b.com", password: "pass")
        XCTAssertTrue(vm.isAuthenticated)
        svc.deleteMeError = NSError(domain: "test", code: 500,
            userInfo: [NSLocalizedDescriptionKey: "Server error"])
        await vm.deleteAccount()
        XCTAssertEqual(vm.errorMessage, "Server error")
        // Server error must not log the user out
        XCTAssertTrue(vm.isAuthenticated)
    }

    // MARK: - Reminder settings

    func test_loadReminderSettings_populatesReminderSettings() async {
        let settings = makeReminderSettings(enabled: true, intervalDays: 14, seasonStart: 3, seasonEnd: 9)
        svc.getReminderResult = .success(settings)
        await vm.loadReminderSettings()
        XCTAssertNotNil(vm.reminderSettings)
        XCTAssertEqual(vm.reminderSettings?.reminderEnabled, true)
        XCTAssertEqual(vm.reminderSettings?.reminderIntervalDays, 14)
        XCTAssertEqual(vm.reminderSettings?.reminderSeasonStart, 3)
        XCTAssertEqual(vm.reminderSettings?.reminderSeasonEnd, 9)
    }

    func test_loadReminderSettings_failure_doesNotSetErrorMessage() async {
        svc.getReminderResult = .failure(NSError(domain: "test", code: 500,
            userInfo: [NSLocalizedDescriptionKey: "Server error"]))
        await vm.loadReminderSettings()
        // loadReminderSettings is best-effort — should not surface error to UI
        XCTAssertNil(vm.reminderSettings)
        XCTAssertNil(vm.errorMessage)
    }

    func test_updateReminderSettings_updatesPublishedSettings() async {
        let updated = makeReminderSettings(enabled: false, intervalDays: 30)
        svc.updateReminderResult = .success(updated)
        let body = ReminderSettingsUpdate(reminderEnabled: false, reminderIntervalDays: 30,
                                          reminderSeasonStart: nil, reminderSeasonEnd: nil)
        await vm.updateReminderSettings(body)
        XCTAssertNil(vm.errorMessage)
        XCTAssertEqual(vm.reminderSettings?.reminderEnabled, false)
        XCTAssertEqual(vm.reminderSettings?.reminderIntervalDays, 30)
    }

    func test_updateReminderSettings_failure_setsErrorMessage() async {
        svc.updateReminderResult = .failure(NSError(domain: "test", code: 500,
            userInfo: [NSLocalizedDescriptionKey: "Update failed"]))
        let body = ReminderSettingsUpdate(reminderEnabled: true, reminderIntervalDays: 7,
                                          reminderSeasonStart: nil, reminderSeasonEnd: nil)
        await vm.updateReminderSettings(body)
        XCTAssertEqual(vm.errorMessage, "Update failed")
    }

    func test_updateReminderSettings_sendsEmailChannelFlag() async {
        svc.updateReminderResult = .success(makeReminderSettings(emailEnabled: true))
        let body = ReminderSettingsUpdate(reminderEnabled: true, reminderIntervalDays: 7,
                                          reminderSeasonStart: 4, reminderSeasonEnd: 8,
                                          reminderEmailEnabled: true)
        await vm.updateReminderSettings(body)
        XCTAssertEqual(svc.lastReminderUpdate?.reminderEmailEnabled, true)
        XCTAssertEqual(vm.reminderSettings?.reminderEmailEnabled, true)
        XCTAssertNil(vm.errorMessage)
    }

    func test_registerAPNsToken_success_doesNotSetError() async {
        let tokenData = Data([0xAB, 0xCD, 0xEF])
        await vm.registerAPNsToken(tokenData)
        XCTAssertNil(vm.errorMessage)
    }

    func test_registerAPNsToken_failure_isSilent() async {
        svc.registerPushTokenError = NSError(domain: "test", code: 500,
            userInfo: [NSLocalizedDescriptionKey: "Token registration failed"])
        let tokenData = Data([0x01, 0x02])
        await vm.registerAPNsToken(tokenData)
        // Should be silent — push token registration is best-effort
        XCTAssertNil(vm.errorMessage)
    }

    // MARK: - A session that ends without anybody ending it (#467)

    func test_sessionExpired_dropsTheTokensAndKeepsTheAppOpen() async {
        await vm.login(email: "a@b.com", password: "pass")

        vm.sessionExpired()

        XCTAssertTrue(vm.isAuthenticated)
        XCTAssertTrue(vm.sessionHasExpired)
        XCTAssertTrue(KeychainService.shared.sessionExpired)
        XCTAssertNil(KeychainService.shared.accessToken)
        XCTAssertNil(KeychainService.shared.refreshToken)
        // The next launch is still inside the app.
        XCTAssertTrue(AuthViewModel(service: svc).isAuthenticated)
    }

    func test_signingInAgain_endsTheExpiredStateAndBuildsTheTabsAnew() async {
        await vm.login(email: "a@b.com", password: "pass")
        vm.sessionExpired()
        vm.askSignIn()
        XCTAssertTrue(vm.showSignIn)
        let before = vm.signInGeneration

        await vm.login(email: "a@b.com", password: "pass")

        XCTAssertFalse(vm.sessionHasExpired)
        XCTAssertFalse(vm.showSignIn)
        XCTAssertFalse(KeychainService.shared.sessionExpired)
        XCTAssertEqual(vm.signInGeneration, before + 1)
    }

    func test_anExpiredSession_isOfflineToTheAppAndSaysWhatItIs() {
        let failure = APIError.network(SessionExpiredError())

        XCTAssertTrue(failure.isOffline)
        XCTAssertEqual(failure.errorDescription, NSLocalizedString("error.unauthorized", comment: ""))
    }

    func test_sessionExpired_doesNothingWhenNobodyIsSignedIn() {
        // It is posted from the network layer, where several calls can fail at once, and it can
        // arrive after the user has already signed out by hand.
        vm.sessionExpired()

        XCTAssertFalse(vm.isAuthenticated)
        XCTAssertNil(vm.errorMessage)
    }

    func test_deleteAccount_removesTheOfflineData() async {
        defer { OfflineStore.shared.deleteCurrent() }
        await vm.login(email: "a@b.com", password: "pass")
        OfflineStore.shared.replaceApiaries([makeApiary(id: "a-1")])
        try? OfflineStore.shared.savePending(queuedVisit())

        await vm.deleteAccount()

        XCTAssertTrue(OfflineStore.shared.apiaries().isEmpty)
        XCTAssertEqual(try? OfflineStore.shared.pendingInspections().count, 0)
    }

    func test_deleteAccount_refused_keepsTheOfflineData() async {
        defer { OfflineStore.shared.deleteCurrent() }
        await vm.login(email: "a@b.com", password: "pass")
        try? OfflineStore.shared.savePending(queuedVisit())
        svc.deleteMeError = APIError.server("down")

        await vm.deleteAccount()

        XCTAssertEqual(try? OfflineStore.shared.pendingInspections().count, 1)
    }

    func test_sessionExpired_keepsTheOfflineData() async {
        // The opposite of logout(), and deliberately so: the same beekeeper is about to sign back
        // in, and a visit waiting in the queue exists nowhere else (#469). What keeps it from the
        // next account is the owner check at sign-in, not this.
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("AuthViewModelTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = OfflineStore(directory: directory)
        store.adopt(userId: "u-1")
        try? store.savePending(queuedVisit())

        await vm.login(email: "a@b.com", password: "pass")
        vm.sessionExpired()

        XCTAssertEqual(try? store.pendingInspections().count, 1)
    }

    // MARK: - Signing out with visits not uploaded yet

    private func queuedVisit() -> PendingInspection {
        PendingInspection(
            clientId: "c-1", hiveId: "h-1",
            request: InspectionCreateRequest(
                date: "2026-04-23", queenSeen: nil, queenColor: nil, broodFrames: nil,
                honeyFrames: nil, mood: nil, populationStrength: nil, varroaLevel: nil,
                swarmCellsSeen: nil, treatmentApplied: nil, feedingDone: nil,
                feedingType: nil, weightKg: nil, notes: nil, customFields: [:]
            ),
            createdAt: Date()
        )
    }

    private func viewModelWithQueue(_ inspections: MockInspectionService) -> (AuthViewModel, OfflineStore, URL) {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("AuthViewModelTests-\(UUID().uuidString)", isDirectory: true)
        let store = OfflineStore(directory: directory)
        let queue = OfflineInspectionQueue(store: store, service: inspections)
        return (AuthViewModel(service: svc, queue: queue, store: store), store, directory)
    }

    func test_askingToSignOutNamesWhatIsNotUploaded() async {
        let (vm, store, directory) = viewModelWithQueue(MockInspectionService())
        defer { try? FileManager.default.removeItem(at: directory) }
        try? store.savePending(queuedVisit())

        await vm.askLogout()

        XCTAssertEqual(vm.logoutPending, 1)
    }

    func test_anUploadThatLeavesSomethingBehindDoesNotSignOut() async {
        let inspections = MockInspectionService()
        inspections.createResult = .failure(URLError(.notConnectedToInternet))
        let (vm, store, directory) = viewModelWithQueue(inspections)
        defer { try? FileManager.default.removeItem(at: directory) }
        await vm.login(email: "a@b.com", password: "pass")
        try? store.savePending(queuedVisit())

        await vm.uploadThenLogout()

        XCTAssertTrue(vm.isAuthenticated)
        XCTAssertTrue(vm.uploadIncomplete)
        XCTAssertEqual(vm.logoutPending, 1)
    }

    func test_uploadingEverythingSignsOut() async {
        let (vm, store, directory) = viewModelWithQueue(MockInspectionService())
        defer { try? FileManager.default.removeItem(at: directory) }
        await vm.login(email: "a@b.com", password: "pass")
        try? store.savePending(queuedVisit())

        await vm.uploadThenLogout()

        XCTAssertFalse(vm.isAuthenticated)
        XCTAssertNil(vm.logoutPending)
    }
}

final class ReminderSeasonTests: XCTestCase {
    func test_aFirstMonthRightAfterTheLastOneIsTheWholeYear() {
        XCTAssertEqual(ReminderSeason(start: 1, end: 12).kind, .allYear)
        XCTAssertEqual(ReminderSeason(start: 4, end: 3).kind, .allYear)
    }

    func test_oneMonthARangeAndASeasonAcrossTheNewYearDiffer() {
        XCTAssertEqual(ReminderSeason(start: 4, end: 4).kind, .one)
        XCTAssertEqual(ReminderSeason(start: 4, end: 8).kind, .range)
        XCTAssertEqual(ReminderSeason(start: 10, end: 2).kind, .wraps)
    }

    func test_bothEndsCountAlsoAcrossTheNewYear() {
        XCTAssertTrue(ReminderSeason(start: 4, end: 4).contains(month: 4))
        XCTAssertFalse(ReminderSeason(start: 4, end: 4).contains(month: 12))
        XCTAssertTrue(ReminderSeason(start: 10, end: 2).contains(month: 12))
        XCTAssertFalse(ReminderSeason(start: 10, end: 2).contains(month: 5))
    }
}

final class PushPresentationTests: XCTestCase {
    /// Without these iOS shows nothing while the app is open (#875).
    func test_aPushShowsAsABannerWithSoundWhileTheAppIsOpen() {
        XCTAssertTrue(AppDelegate.foregroundPresentation.contains(.banner))
        XCTAssertTrue(AppDelegate.foregroundPresentation.contains(.sound))
    }
}
