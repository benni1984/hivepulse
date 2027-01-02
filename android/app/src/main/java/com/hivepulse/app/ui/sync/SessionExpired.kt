package com.hivepulse.app.ui.sync

import androidx.compose.foundation.layout.*
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.R
import com.hivepulse.app.data.local.TokenStore
import com.hivepulse.app.data.session.SessionEvents
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

/** Whether the app runs on the local copy because the session is over (#882). */
@HiltViewModel
class SessionViewModel @Inject constructor(
    tokenStore: TokenStore,
    events: SessionEvents,
) : ViewModel() {

    private val _expired = MutableStateFlow(tokenStore.sessionExpired)
    val expired = _expired.asStateFlow()

    init {
        viewModelScope.launch { events.expired.collect { _expired.value = true } }
    }
}

/** Says why nothing new arrives, and is the way back in. */
@Composable
fun SessionExpiredCard(onSignIn: () -> Unit, modifier: Modifier = Modifier) {
    Card(
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer),
        modifier = modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp).testTag("sessionExpired"),
    ) {
        Row(Modifier.padding(start = 12.dp, top = 4.dp, bottom = 4.dp, end = 4.dp),
            verticalAlignment = Alignment.CenterVertically) {
            Text(
                stringResource(R.string.session_expired_banner),
                modifier = Modifier.weight(1f).padding(vertical = 8.dp),
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSecondaryContainer,
            )
            TextButton(onClick = onSignIn, modifier = Modifier.testTag("sessionSignIn")) {
                Text(stringResource(R.string.action_login))
            }
        }
    }
}
