package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.*
import com.hivepulse.app.data.local.TokenStore
import retrofit2.HttpException
import retrofit2.Response
import okhttp3.ResponseBody.Companion.toResponseBody
import io.mockk.*
import kotlinx.coroutines.test.runTest
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import com.hivepulse.app.data.local.OfflineStorage
import com.hivepulse.app.data.repository.OfflineInspectionQueue
import com.hivepulse.app.data.sync.SyncScheduler

class AuthRepositoryTest {

    private val api = mockk<ApiService>()
    private val tokenStore = mockk<TokenStore>(relaxed = true)
    private val storage = mockk<OfflineStorage>(relaxed = true)
    private val queue = mockk<OfflineInspectionQueue>(relaxed = true)
    private val syncScheduler = mockk<SyncScheduler>(relaxed = true)
    private val purchases = mockk<PurchaseGateway>(relaxed = true)
    private lateinit var repo: AuthRepository

    @Before
    fun setUp() {
        repo = AuthRepository(api, tokenStore, storage, queue, syncScheduler, purchases)
    }

    @After
    fun tearDown() = clearAllMocks()

    @Test
    fun `a refused login carries the sentence the server wrote, not the status line`() = runTest {
        // The server answers a bad password with a translated sentence. Retrofit's own
        // HttpException.message is "HTTP 401 Unauthorized", and that is what reached the screen
        // until these calls went through `withServerMessage` -- it tells a person nothing and
        // reads like a fault in the app. Issue 422.
        val body = """{"detail":{"code":"INVALID_CREDENTIALS","message":"Ungültige E-Mail oder Passwort."}}"""
        coEvery { api.login(any()) } throws
            HttpException(Response.error<TokenResponse>(401, body.toResponseBody()))

        val failure = runCatching { repo.login("a@b.com", "wrong") }.exceptionOrNull()

        assertEquals("Ungültige E-Mail oder Passwort.", failure?.message)
    }

    @Test
    fun `a refused registration does the same`() = runTest {
        val body = """{"detail":{"code":"EMAIL_TAKEN","message":"Diese E-Mail ist bereits vergeben."}}"""
        coEvery { api.register(any()) } throws
            HttpException(Response.error<TokenResponse>(409, body.toResponseBody()))

        val failure = runCatching { repo.register("a@b.com", "secret", "A", "de") }.exceptionOrNull()

        assertEquals("Diese E-Mail ist bereits vergeben.", failure?.message)
    }

    @Test
    fun `a refused Google identity does the same`() = runTest {
        val body = """{"detail":{"code":"INVALID_IDENTITY_TOKEN","message":"Anmeldung fehlgeschlagen."}}"""
        coEvery { api.signInWithGoogle(any()) } throws
            HttpException(Response.error<TokenResponse>(401, body.toResponseBody()))

        val failure = runCatching { repo.signInWithGoogle("token") }.exceptionOrNull()

        assertEquals("Anmeldung fehlgeschlagen.", failure?.message)
    }

    @Test
    fun `a refusal with no readable body still says something`() = runTest {
        // A proxy or a gateway answers with HTML or nothing at all. Falling back to the status
        // is poor, but it is better than an empty banner, and it must not throw.
        coEvery { api.login(any()) } throws
            HttpException(Response.error<TokenResponse>(502, "<html>oops</html>".toResponseBody()))

        val failure = runCatching { repo.login("a@b.com", "secret") }.exceptionOrNull()

        assertTrue(failure?.message?.isNotBlank() == true)
    }

    @Test
    fun `signing in forgets the expired session and uploads what waited for it`() = runTest {
        coEvery { api.login(any()) } returns TokenResponse("at", "rt", user())

        repo.login("a@b.com", "secret")

        coVerifyOrder {
            tokenStore.clear()
            tokenStore.accessToken = "at"
            syncScheduler.cancel()
            syncScheduler.requestSync()
        }
    }

    @Test
    fun `login stores tokens and returns user`() = runTest {
        val user = user()
        coEvery { api.login(LoginRequest("a@b.com", "secret")) } returns
            TokenResponse("at", "rt", user)

        val result = repo.login("a@b.com", "secret")

        assertEquals(user, result)
        verify { tokenStore.accessToken = "at" }
        verify { tokenStore.refreshToken = "rt" }
    }

    @Test
    fun `register stores tokens and returns user`() = runTest {
        val user = user()
        coEvery { api.register(RegisterRequest("a@b.com", "secret", "Alice", "en")) } returns
            TokenResponse("at2", "rt2", user)

        val result = repo.register("a@b.com", "secret", "Alice", "en")

        assertEquals(user, result)
        verify { tokenStore.accessToken = "at2" }
        verify { tokenStore.refreshToken = "rt2" }
    }

    @Test
    fun `logout calls api with refresh token then clears store`() = runTest {
        every { tokenStore.refreshToken } returns "rt"
        coEvery { api.logout(LogoutRequest("rt")) } returns mockk(relaxed = true)

        repo.logout()

        coVerify { api.logout(LogoutRequest("rt")) }
        verify { tokenStore.clear() }
    }

    @Test
    fun `logout clears store even when api throws`() = runTest {
        every { tokenStore.refreshToken } returns "rt"
        coEvery { api.logout(any()) } throws RuntimeException("network error")

        repo.logout()

        verify { tokenStore.clear() }
    }

    @Test
    fun `logout skips api call when refresh token is absent`() = runTest {
        every { tokenStore.refreshToken } returns null

        repo.logout()

        coVerify(exactly = 0) { api.logout(any()) }
        verify { tokenStore.clear() }
    }

    @Test
    fun `isLoggedIn reflects tokenStore value`() {
        every { tokenStore.isLoggedIn } returns true
        assertTrue(repo.isLoggedIn)

        every { tokenStore.isLoggedIn } returns false
        assertFalse(repo.isLoggedIn)
    }

    @Test
    fun `getMe delegates to api`() = runTest {
        val user = user()
        coEvery { api.getMe() } returns user

        val result = repo.getMe()

        assertEquals(user, result)
    }

    @Test
    fun `updateMe delegates to api`() = runTest {
        val updated = user().copy(name = "Bob")
        coEvery { api.updateMe(UserUpdateRequest("Bob", null)) } returns updated

        val result = repo.updateMe("Bob", null)

        assertEquals("Bob", result.name)
    }

    @Test
    fun `changePassword calls api with correct request and returns user`() = runTest {
        val updated = user()
        coEvery { api.changePassword(PasswordChangeRequest("new1234", "oldpass")) } returns updated

        val result = repo.changePassword("oldpass", "new1234")

        assertEquals(updated, result)
        coVerify { api.changePassword(PasswordChangeRequest("new1234", "oldpass")) }
    }

    @Test
    fun `deleteAccount calls api and clears token store`() = runTest {
        coEvery { api.deleteMe() } returns mockk(relaxed = true)

        repo.deleteAccount()

        coVerify { api.deleteMe() }
        verify { tokenStore.clear() }
    }

    @Test
    fun `deleteAccount removes the offline cache and the queue`() = runTest {
        coEvery { api.deleteMe() } returns mockk(relaxed = true)

        repo.deleteAccount()

        verify { storage.delete() }
        verify { syncScheduler.cancel() }
    }

    @Test
    fun `signing out removes the database of this account`() = runTest {
        every { tokenStore.refreshToken } returns null

        repo.logout()

        verify { storage.delete() }
    }

    @Test
    fun `uploading before signing out reports what is still waiting`() = runTest {
        coEvery { queue.flush() } returns 0
        coEvery { queue.count() } returns 2

        assertEquals(2, repo.uploadPending())

        coVerify { queue.flush() }
    }

    @Test
    fun `a refused deletion keeps the offline data`() = runTest {
        coEvery { api.deleteMe() } throws RuntimeException("server down")

        runCatching { repo.deleteAccount() }

        verify(exactly = 0) { storage.delete() }
        verify(exactly = 0) { tokenStore.clear() }
    }

    @Test
    fun `getReminderSettings delegates to api`() = runTest {
        val r = reminder()
        coEvery { api.getReminderSettings() } returns r

        val result = repo.getReminderSettings()

        assertEquals(r, result)
    }

    @Test
    fun `updateReminderSettings delegates to api`() = runTest {
        val update = ReminderSettingsUpdate(false, 14, 3, 9)
        val updated = reminder().copy(reminderEnabled = false, reminderIntervalDays = 14)
        coEvery { api.updateReminderSettings(update) } returns updated

        val result = repo.updateReminderSettings(update)

        assertEquals(updated, result)
        coVerify { api.updateReminderSettings(update) }
    }

    @Test
    fun `registerFcmToken calls api when logged in`() = runTest {
        every { tokenStore.isLoggedIn } returns true
        coEvery { api.registerPushToken(PushTokenRegister("android", "tok123")) } returns mapOf("ok" to true)

        repo.registerFcmToken("tok123")

        coVerify { api.registerPushToken(PushTokenRegister("android", "tok123")) }
    }

    @Test
    fun `registerFcmToken skips api when not logged in`() = runTest {
        every { tokenStore.isLoggedIn } returns false

        repo.registerFcmToken("tok123")

        coVerify(exactly = 0) { api.registerPushToken(any()) }
    }

    @Test
    fun `forgotPassword posts the email`() = runTest {
        coEvery { api.forgotPassword(any()) } returns Response.success(Unit)

        repo.forgotPassword("a@b.com")

        coVerify { api.forgotPassword(ForgotPasswordRequest("a@b.com")) }
    }

    @Test
    fun `forgotPassword does not throw for an error response`() = runTest {
        coEvery { api.forgotPassword(any()) } returns Response.error(429, "{}".toResponseBody(null))

        repo.forgotPassword("a@b.com")   // must not throw — never reveal anything about the address
    }

    private fun user() = UserOut("u1", "a@b.com", "Alice", "en", "2024-01-01")
    private fun reminder() = ReminderSettingsOut(
        reminderEnabled      = true,
        reminderIntervalDays = 7,
        reminderSeasonStart  = 4,
        reminderSeasonEnd    = 8,
        pushTokenApns        = null,
        pushTokenFcm         = null
    )

    // MARK: - Whose offline data this is (#469, #882)

    @Test
    fun `every way in switches to the database of that account`() = runTest {
        coEvery { api.login(any()) } returns TokenResponse("at", "rt", user())
        coEvery { api.register(any()) } returns TokenResponse("at", "rt", user())
        coEvery { api.signInWithGoogle(any()) } returns TokenResponse("at", "rt", user())

        repo.login("a@b.com", "secret")
        repo.register("a@b.com", "secret", "Alice", "en")
        repo.signInWithGoogle("identity-token")

        verify(exactly = 3) { storage.switchTo("u1") }
        verify(exactly = 0) { storage.delete() }
    }
}
