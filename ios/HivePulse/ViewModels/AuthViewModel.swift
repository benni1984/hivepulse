import Foundation
import SwiftUI

@MainActor
final class AuthViewModel: ObservableObject {
    @Published var isAuthenticated = false
    /// Still signed in on this device, but the server refused the session: the app shows the
    /// local copy and offers to sign in (#882).
    @Published var sessionHasExpired = false
    /// The sign-in form over the app, opened from that offer.
    @Published var showSignIn = false
    /// Counts up with each sign-in that ends an expired session, so the tabs are built anew.
    @Published private(set) var signInGeneration = 0
    @Published var currentUser: UserOut?
    @Published var reminderSettings: ReminderSettingsOut?
    @Published var isLoading = false
    @Published var errorMessage: String?
    /// Shown once after the first successful sign-in or registration on this device (and on demand from Settings).
    @Published var showGuidedTour = false
    /// Whether the server accepts Sign in with Apple. The button stays hidden until it says
    /// yes, so it can never offer a sign-in that would be refused on arrival.
    @Published var appleSignInAvailable = false
    /// Google on the iPhone is about account continuity: somebody who signed in with Google
    /// on Android must reach the same account here. Without it, hiding their address behind
    /// Apple's relay would hand them a second, empty one.
    @Published var googleSignInAvailable = false
    /// False until the server has answered, or the wait ran out. "Not yet known" must not look
    /// like "none": the email form used to appear at once and fold away behind its link the
    /// moment a provider turned up, which showed as a flicker at every start.
    @Published var providersLoaded = false
    /// The sign-out question: nil when it is not asked, otherwise the inspections not uploaded yet.
    @Published var logoutPending: Int?
    @Published var isUploadingPending = false
    /// "Upload now" left some behind, so the question says so.
    @Published var uploadIncomplete = false

    private let service: any AuthServiceProtocol
    private let onboarding: OnboardingStore
    private let queue: OfflineInspectionQueue
    private let store: OfflineStore

    init(service: any AuthServiceProtocol = AuthService(), onboarding: OnboardingStore = OnboardingStore(),
         queue: OfflineInspectionQueue = .shared, store: OfflineStore = .shared) {
        self.service = service
        self.onboarding = onboarding
        self.queue = queue
        self.store = store
        sessionHasExpired = KeychainService.shared.sessionExpired
        isAuthenticated = KeychainService.shared.accessToken != nil || sessionHasExpired
    }

    func login(email: String, password: String) async {
        isLoading = true
        errorMessage = nil
        do {
            let resp = try await service.login(email: email, password: password)
            store(resp)
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func register(email: String, password: String, name: String, locale: String) async {
        isLoading = true
        errorMessage = nil
        do {
            let resp = try await service.register(email: email, password: password, name: name, locale: locale)
            store(resp)
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    /// Signs in with the identity token Apple handed the app.
    ///
    /// Takes the token and the name rather than Apple's credential object, so the decision
    /// this method makes can be tested without the framework that produces one.
    ///
    /// `fullName` arrives only on the very first authorization for this app — never again,
    /// and never inside the token. Passing it on is the only chance to learn what to call
    /// somebody.
    ///
    /// `authorizationCode` is Apple's one-time code from the same authorization. The server
    /// keeps the token it buys with it, so it can revoke it when the account is deleted.
    func signInWithApple(identityToken: String, fullName: String?,
                         authorizationCode: String? = nil) async {
        isLoading = true
        errorMessage = nil
        do {
            let resp = try await service.signInWithApple(
                idToken: identityToken, name: fullName, authorizationCode: authorizationCode)
            store(resp)
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    /// Signs in with the identity token Google handed the app.
    ///
    /// No name is passed: Google puts it inside the token, so the server reads it there and
    /// the client has nothing to hand over. Apple is the exception, not the rule.
    func signInWithGoogle(identityToken: String) async {
        isLoading = true
        errorMessage = nil
        do {
            store(try await service.signInWithGoogle(idToken: identityToken))
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    /// Asks the server which sign-ins it accepts. Failure is silence: the password form is
    /// still there, and a button that cannot work is worse than no button.
    ///
    /// Bounded, because the login form waits for this: a server that never answers must not
    /// leave the only way in hidden. Whichever finishes first wins, the answer or the clock.
    func loadSignInProviders(timeout: UInt64 = 4_000_000_000) async {
        let service = self.service
        let providers: SignInProviders? = await withTaskGroup(of: SignInProviders?.self) { group in
            group.addTask { try? await service.signInProviders() }
            group.addTask {
                try? await Task.sleep(nanoseconds: timeout)
                return nil
            }
            let first = await group.next() ?? nil
            group.cancelAll()
            return first
        }
        appleSignInAvailable = providers?.apple != nil
        googleSignInAvailable = providers?.google != nil
        providersLoaded = true
    }

    /// Signing out removes this account's data, so what is not uploaded yet is named first.
    func askLogout() async {
        uploadIncomplete = false
        logoutPending = await queue.count
    }

    func uploadThenLogout() async {
        isUploadingPending = true
        await queue.flush()
        let left = await queue.count
        isUploadingPending = false
        if left == 0 {
            await logout()
        } else {
            uploadIncomplete = true
            logoutPending = left
        }
    }

    func logout() async {
        logoutPending = nil
        if let refresh = KeychainService.shared.refreshToken {
            try? await service.logout(refreshToken: refresh)
        }
        KeychainService.shared.clearAll()
        // And the store account, or the next person to use this phone inherits the
        // subscription. Only here, not in `sessionExpired()`: an expiry is the same
        // beekeeper about to sign back in, and signing in rebinds anyway.
        await PurchaseServices.current.forget()
        // What is still queued could no longer be uploaded with the signed-out session; the
        // screen asked about it before calling this.
        store.deleteCurrent()
        currentUser = nil
        isAuthenticated = false
        sessionHasExpired = false
        showGuidedTour = false
    }

    /// The session ended without anybody ending it: the refresh token was refused, which after
    /// thirty days is simply what happens.
    ///
    /// Nobody is thrown out. The app stays on the local copy, what is recorded waits in the
    /// queue, and the apiary list offers to sign in (#882). What keeps the data from the *next*
    /// account is that every account has a database of its own, which `OfflineStore.adopt`
    /// switches to at sign-in (#469).
    func sessionExpired() {
        guard isAuthenticated else { return }
        KeychainService.shared.expire()
        sessionHasExpired = true
        showGuidedTour = false
    }

    func askSignIn() {
        errorMessage = nil
        showSignIn = true
    }

    func loadProfile() async {
        do {
            currentUser = try await service.getMe()
        } catch {}
    }

    func updateProfile(name: String, locale: String) async {
        isLoading = true
        do {
            currentUser = try await service.updateMe(name: name, locale: locale)
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func changePassword(currentPassword: String, newPassword: String) async {
        isLoading = true
        errorMessage = nil
        do {
            currentUser = try await service.changePassword(currentPassword: currentPassword, newPassword: newPassword)
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func deleteAccount() async {
        isLoading = true
        errorMessage = nil
        do {
            try await service.deleteMe()
            KeychainService.shared.clearAll()
            // Only after the server said yes: until then the account exists and so does its queue.
            store.deleteCurrent()
            currentUser = nil
            isAuthenticated = false
            sessionHasExpired = false
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func loadReminderSettings() async {
        do {
            reminderSettings = try await service.getReminderSettings()
        } catch {
            // Non-fatal — reminder settings are best-effort
        }
    }

    func updateReminderSettings(_ update: ReminderSettingsUpdate) async {
        isLoading = true
        errorMessage = nil
        do {
            reminderSettings = try await service.updateReminderSettings(update)
        } catch {
            errorMessage = error.localizedDescription
        }
        isLoading = false
    }

    func registerAPNsToken(_ tokenData: Data) async {
        let tokenString = tokenData.map { String(format: "%02x", $0) }.joined()
        do {
            try await service.registerPushToken(platform: "ios", token: tokenString)
        } catch {
            // Non-fatal — push token registration is best-effort
        }
    }

    func finishGuidedTour() {
        onboarding.hasSeenGuidedTour = true
        showGuidedTour = false
    }

    private func store(_ resp: TokenResponse) {
        // Before anything is read or uploaded: from here on this account's database is used, and
        // no other account can read or upload what is in it (#469, #882).
        store.adopt(userId: resp.user.id)
        // The store account is this account, bound here for the same reason the line above is
        // here: this is the one place every way in goes through. RevenueCat's app_user_id has to
        // be the HivePulse user.id, because the webhook matches purchases on it -- a purchase made
        // while the SDK still holds an anonymous id is a payment that reaches nobody (#17).
        let userID = resp.user.id
        Task { await PurchaseServices.current.identify(userID: userID) }
        // Also forgets that a session had expired.
        KeychainService.shared.clearAll()
        KeychainService.shared.accessToken  = resp.accessToken
        KeychainService.shared.refreshToken = resp.refreshToken
        currentUser = resp.user
        isAuthenticated = true
        if sessionHasExpired {
            sessionHasExpired = false
            signInGeneration += 1
        }
        showSignIn = false
        showGuidedTour = !onboarding.hasSeenGuidedTour
        UserDefaults.standard.set(resp.user.locale, forKey: "appLocale")
    }
}
