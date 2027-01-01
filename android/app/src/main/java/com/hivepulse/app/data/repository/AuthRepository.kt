package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.data.sync.SyncScheduler
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Signing in, registering, and the Google identity.
 *
 * Every call here goes through [withServerMessage]: the server answers a refusal with a sentence
 * in the app's language ("Invalid email or password."), and without it a Retrofit `HttpException`
 * reaches the screen as its own `message` -- "HTTP 401 Unauthorized", which tells the person
 * nothing and reads like a fault in the app. Issue 422.
 */
@Singleton
class AuthRepository @Inject constructor(
    private val api: ApiService,
    private val tokenStore: TokenStore,
    private val storage: OfflineStorage,
    private val queue: OfflineInspectionQueue,
    private val syncScheduler: SyncScheduler,
    /** Only to bind and unbind the store account; nothing here ever asks it about access. With no
     *  key configured every call on it is a no-op, which is the state in CI and in every test. */
    private val purchases: PurchaseGateway,
) {
    val isLoggedIn get() = tokenStore.isLoggedIn

    suspend fun register(email: String, password: String, name: String, locale: String): UserOut {
        val resp = withServerMessage { api.register(RegisterRequest(email, password, name, locale)) }
        return store(resp)
    }

    suspend fun login(email: String, password: String): UserOut {
        val resp = withServerMessage { api.login(LoginRequest(email, password)) }
        return store(resp)
    }

    suspend fun signInWithGoogle(idToken: String): UserOut {
        val resp = withServerMessage {
            api.signInWithGoogle(SocialSignInRequest(provider = "google", idToken = idToken))
        }
        return store(resp)
    }

    /**
     * What every way in has to do, in one place so none of them can forget the first line.
     */
    private suspend fun store(resp: TokenResponse): UserOut {
        // Each account has its own database: a different one can read and upload nothing of this
        // one's, and the same one finds its queue again after an expired session (#467, #469).
        storage.switchTo(resp.user.id)
        // Also forgets that a session had expired.
        tokenStore.clear()
        tokenStore.accessToken  = resp.accessToken
        tokenStore.refreshToken = resp.refreshToken
        // What waited for this sign-in goes now, not when an earlier attempt's back-off ends.
        syncScheduler.cancel()
        syncScheduler.requestSync()
        // The store account is this account. RevenueCat's app_user_id has to be the HivePulse
        // user.id, because the webhook matches purchases on it -- a purchase made while the SDK
        // still holds an anonymous id is a payment that reaches nobody (#17). Here for the same
        // reason the line above is here: this is the one place every way in goes through.
        purchases.identify(resp.user.id)
        return resp.user
    }

    /**
     * The client id a Google sign-in must be requested with, or null when the server accepts
     * none.
     *
     * Blank counts as none. A relaxed mock in the instrumented tests returns an empty string
     * rather than null, and a button built on an empty id would fail at the tap.
     */
    suspend fun googleClientId(): String? =
        runCatching { api.signInProviders().google?.clientId }
            .getOrNull()
            ?.takeIf { it.isNotBlank() }

    suspend fun logout() {
        tokenStore.refreshToken?.let { runCatching { api.logout(LogoutRequest(it)) } }
        tokenStore.clear()
        // And the store account, or the next person to use this phone inherits the subscription.
        // Only on a deliberate sign-out, not on an expiry: an expiry is the same beekeeper about
        // to sign back in, and signing in rebinds anyway (#17).
        purchases.forget()
        // What is still queued could no longer be uploaded with the signed-out session; the
        // screen asked about it before calling this.
        syncScheduler.cancel()
        storage.delete()
    }

    /** Inspections recorded here that the server does not have yet. */
    suspend fun pendingCount(): Int = queue.count()

    /** Tries to upload them now and returns how many are still waiting. */
    suspend fun uploadPending(): Int {
        queue.flush()
        return queue.count()
    }

    suspend fun getMe(): UserOut = api.getMe()

    suspend fun updateMe(name: String?, locale: String?): UserOut =
        api.updateMe(UserUpdateRequest(name, locale))

    suspend fun changePassword(currentPassword: String, newPassword: String): UserOut =
        api.changePassword(PasswordChangeRequest(newPassword, currentPassword))

    /**
     * Returns normally for every server answer (the API answers 204 either way), so callers can't
     * tell whether the address is registered. Only network failures throw.
     */
    suspend fun forgotPassword(email: String) {
        api.forgotPassword(ForgotPasswordRequest(email))
    }

    suspend fun deleteAccount() {
        api.deleteMe()
        tokenStore.clear()
        // Only after the server said yes: until then the account exists and so does its queue.
        syncScheduler.cancel()
        storage.delete()
    }

    suspend fun getReminderSettings(): ReminderSettingsOut = api.getReminderSettings()

    suspend fun updateReminderSettings(update: ReminderSettingsUpdate): ReminderSettingsOut =
        api.updateReminderSettings(update)

    suspend fun registerFcmToken(token: String) {
        if (!isLoggedIn) return
        runCatching { api.registerPushToken(PushTokenRegister("android", token)) }
        // Best-effort: silently ignore failures
    }
}
