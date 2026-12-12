package com.hivepulse.hornets

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.lightColorScheme
import androidx.compose.ui.graphics.Color
import com.hivepulse.app.ui.hornet.HornetHomeScreen
import com.hivepulse.hornetkit.HornetAmber
import dagger.hilt.android.AndroidEntryPoint

/** Opens the hornet tracker, with no sign-in in between. */
@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(
                colorScheme = lightColorScheme(
                    primary = HornetAmber,
                    background = Color(0xFFFAFAF9), // stone-50, as in HivePulse
                    surface = Color.White,
                )
            ) {
                Surface { HornetsRoot() }
            }
        }
    }
}

@androidx.compose.runtime.Composable
private fun HornetsRoot() = HornetHomeScreen()
