package com.hivepulse.app.data.local

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class TokenStore @Inject constructor(@ApplicationContext context: Context) {

    private val prefs = EncryptedSharedPreferences.create(
        context,
        "HivePulse_tokens",
        MasterKey.Builder(context).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build(),
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    var accessToken: String?
        get() = prefs.getString("access_token", null)
        set(value) = if (value == null) prefs.edit().remove("access_token").apply()
                     else prefs.edit().putString("access_token", value).apply()

    var refreshToken: String?
        get() = prefs.getString("refresh_token", null)
        set(value) = if (value == null) prefs.edit().remove("refresh_token").apply()
                     else prefs.edit().putString("refresh_token", value).apply()

    /**
     * The server refused the session and nobody has signed in or out since. The app stays open on
     * the local copy until the same or another account signs in (#882).
     */
    val sessionExpired: Boolean get() = prefs.getBoolean("session_expired", false)

    val isLoggedIn get() = accessToken != null || sessionExpired

    /** Drops the tokens the server no longer accepts, and remembers that this account was here. */
    fun expire() {
        prefs.edit().clear().putBoolean("session_expired", true).apply()
    }

    fun clear() {
        prefs.edit().clear().apply()
    }
}
