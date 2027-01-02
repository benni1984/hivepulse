package com.hivepulse.app.ui.common

import androidx.compose.runtime.Composable
import androidx.compose.ui.res.stringResource
import com.hivepulse.app.R
import com.hivepulse.app.data.local.isOffline
import com.hivepulse.app.data.session.SessionExpiredException

/**
 * What a screen's `error` holds when the phone has no connection (#704).
 *
 * A view model has no way to word anything in the user's language, and the exception's own text is
 * `Unable to resolve host "hivepulse.multihead.de": No address associated with hostname`, which reads as
 * if the app were broken. So the view model stores this marker and the screen turns it into a calm
 * sentence with [asErrorText] when it draws it.
 */
const val OFFLINE_ERROR = "​offline"

/** The text a view model keeps for a failure: the marker when there is no connection, else the message. */
fun Throwable.displayMessage(): String? = when {
    this is SessionExpiredException || cause is SessionExpiredException -> SESSION_EXPIRED_ERROR
    isOffline() -> OFFLINE_ERROR
    else -> message ?: cause?.message
}

/** The same for a request that needs a session there no longer is. */
const val SESSION_EXPIRED_ERROR = "\u200Bsession_expired"

val String.isOfflineError: Boolean get() = this == OFFLINE_ERROR

/** The words to show for an `error` string: the notice for [OFFLINE_ERROR], the message otherwise. */
@Composable
fun String.asErrorText(): String =
    when {
        isOfflineError -> stringResource(R.string.offline_notice)
        this == SESSION_EXPIRED_ERROR -> stringResource(R.string.session_expired)
        else -> this
    }
