package com.hivepulse.app

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat
import com.hivepulse.app.data.local.OnboardingStore

/** The channel of the inspection reminders; the manifest names it for pushes that arrive in the background. */
const val REMINDER_CHANNEL_ID = "reminders"

/** High importance is what makes a reminder pop up instead of only marking the app icon (#875). */
fun createReminderChannel(context: Context) {
    val channel = NotificationChannel(
        REMINDER_CHANNEL_ID,
        context.getString(R.string.push_channel_reminders),
        NotificationManager.IMPORTANCE_HIGH,
    )
    context.getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
}

/** Android 13 introduced the permission; before it, notifications are on. */
fun shouldAskForNotifications(sdk: Int, granted: Boolean, asked: Boolean): Boolean =
    sdk >= Build.VERSION_CODES.TIRAMISU && !granted && !asked

fun mayNotify(context: Context): Boolean =
    Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
        ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) ==
        PackageManager.PERMISSION_GRANTED

/** Asks once, when a signed-in beekeeper is on the apiary list - as the iPhone does after sign-in. */
@Composable
fun AskForNotifications(signedInOnHome: Boolean, store: OnboardingStore) {
    val context = LocalContext.current
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {}
    LaunchedEffect(signedInOnHome) {
        if (signedInOnHome &&
            shouldAskForNotifications(Build.VERSION.SDK_INT, mayNotify(context), store.hasAskedForNotifications)
        ) {
            store.hasAskedForNotifications = true
            launcher.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
    }
}
