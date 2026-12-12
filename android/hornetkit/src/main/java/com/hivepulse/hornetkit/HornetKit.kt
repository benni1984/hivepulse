package com.hivepulse.hornetkit

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

/**
 * Hooks and shared values of the hornet tracker, which both Android apps are built from.
 *
 * A library cannot see the app, so a few values exist twice (amber, the stone border, the tour
 * anchor names). `backend/tests/test_hornet_kit.py` reads both sides and fails when they drift.
 */

/** HivePulse amber (`#f59e0b`), the app's `Amber500`. */
val HornetAmber = Color(0xFFF59E0B)

/** The app's `Stone200`, the thin border of cards. */
val HornetStone200 = Color(0xFFE7E5E4)

/** The names HivePulse's tours point at; the app's `TourAnchors` carries the same three. */
object HornetAnchors {
    const val TRAP_NEW = "trap-new"
    const val TRAP_NAME = "trap-name"
    const val TRAP_REGISTER = "trap-register"
}

/**
 * How a host that runs guided tours points them at a control. The default does nothing, which is
 * what the standalone app wants.
 */
val LocalHornetAnchor = compositionLocalOf<(Modifier, String) -> Modifier> { { modifier, _ -> modifier } }

/** A control the tours can point at: `Modifier.anchored(HornetAnchors.TRAP_NEW)`. */
@Composable
fun Modifier.anchored(id: String): Modifier = LocalHornetAnchor.current(this, id)

/** Provides the host's anchor hook to everything below. */
@Composable
fun HornetAnchorHost(apply: (Modifier, String) -> Modifier, content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalHornetAnchor provides apply) { content() }
}

@Composable
fun HornetLoading() {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        CircularProgressIndicator(color = HornetAmber)
    }
}

/** Status colours of a nest or sighting; the app's `Color.kt` carried these three before. */
val HornetFound     = Color(0xFFEF4444)
val HornetOrdered   = Color(0xFFF59E0B)
val HornetDestroyed = Color(0xFF22C55E)

/** A small tinted label, the app's `StatusBadge`. */
@Composable
fun HornetStatusBadge(
    text: String,
    modifier: Modifier = Modifier,
    color: Color = MaterialTheme.colorScheme.primary,
) {
    Text(
        text,
        style = MaterialTheme.typography.labelMedium,
        color = color,
        modifier = modifier
            .background(color.copy(alpha = 0.15f), RoundedCornerShape(6.dp))
            .padding(horizontal = 8.dp, vertical = 2.dp),
    )
}
