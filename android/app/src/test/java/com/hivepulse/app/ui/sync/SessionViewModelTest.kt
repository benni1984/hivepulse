package com.hivepulse.app.ui.sync

import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.data.session.SessionEvents
import io.mockk.every
import io.mockk.mockk
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class SessionViewModelTest {

    private val tokenStore = mockk<TokenStore>()
    private val events = SessionEvents()

    @Before
    fun setUp() = Dispatchers.setMain(UnconfinedTestDispatcher())

    @After
    fun tearDown() = Dispatchers.resetMain()

    @Test
    fun `a session that expired earlier is said at once`() {
        every { tokenStore.sessionExpired } returns true

        assertTrue(SessionViewModel(tokenStore, events).expired.value)
    }

    @Test
    fun `a session that expires while the app is open is said then`() {
        every { tokenStore.sessionExpired } returns false
        val vm = SessionViewModel(tokenStore, events)
        assertFalse(vm.expired.value)

        events.signalExpired()

        assertTrue(vm.expired.value)
    }
}
