package com.hivepulse.app.ui.common

import androidx.compose.runtime.Composable
import androidx.compose.ui.res.stringResource
import com.hivepulse.app.R
import com.hivepulse.app.data.local.isOffline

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
fun Throwable.displayMessage(): String? =
    if (isOffline()) OFFLINE_ERROR else message ?: cause?.message

val String.isOfflineError: Boolean get() = this == OFFLINE_ERROR

/** The words to show for an `error` string: the notice for [OFFLINE_ERROR], the message otherwise. */
@Composable
fun String.asErrorText(): String =
    if (isOfflineError) stringResource(R.string.offline_notice) else this
