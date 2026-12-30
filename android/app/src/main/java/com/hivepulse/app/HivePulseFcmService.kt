package com.hivepulse.app

import android.annotation.SuppressLint
import android.app.PendingIntent
import android.content.Intent
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import com.hivepulse.app.data.repository.AuthRepository
import dagger.hilt.android.AndroidEntryPoint
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import javax.inject.Inject

/**
 * Handles FCM token refresh events and messages that arrive while the app is open.
 * When a new token is issued, registers it with the HivePulse backend (best-effort).
 */
@AndroidEntryPoint
class HivePulseFcmService : FirebaseMessagingService() {

    @Inject lateinit var repo: AuthRepository

    override fun onNewToken(token: String) {
        CoroutineScope(Dispatchers.IO).launch {
            repo.registerFcmToken(token)
        }
    }

    /** Only called with the app in the foreground; in the background the system shows the message itself. */
    @SuppressLint("MissingPermission") // mayNotify() is the check
    override fun onMessageReceived(message: RemoteMessage) {
        val content = message.notification ?: return
        if (!mayNotify(this)) return
        val open = PendingIntent.getActivity(
            this,
            0,
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE,
        )
        val notification = NotificationCompat.Builder(this, REMINDER_CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_hivepulse)
            .setContentTitle(content.title)
            .setContentText(content.body)
            .setContentIntent(open)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .build()
        NotificationManagerCompat.from(this).notify(message.messageId.hashCode(), notification)
    }
}
