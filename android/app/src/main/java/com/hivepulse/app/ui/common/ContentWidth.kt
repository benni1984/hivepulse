package com.hivepulse.app.ui.common

import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.hivepulse.app.ui.navigation.Routes

/**
 * How wide a screen's content may grow on a tablet or an unfolded foldable.
 *
 * The phone layout is the layout everywhere: same bottom tabs, same order, same screens. A bigger
 * window does not get a different navigation (see CLAUDE.md, "same navigation on Android and iOS"),
 * it only stops forms, lists and cards from stretching over 1200 dp. Below [READABLE_WIDTH] nothing
 * changes, so no phone is affected.
 */
val READABLE_WIDTH: Dp = 640.dp

/** Screens that are a picture of the world and use all the width they are given. */
private val FULL_WIDTH_ROUTES = setOf(
    Routes.QR_SCAN,
    Routes.HORNET_HOME,
    Routes.ADMIN_MAP,
    Routes.MOVES_OVERVIEW,
)

/** The widest the content of [route] may be, or null when it may fill the window. */
fun contentMaxWidth(route: String?, screenWidthDp: Int = 0): Dp? = when {
    route != null && route in FULL_WIDTH_ROUTES -> null
    // The apiary list is the list and the open apiary side by side once the rail is shown.
    route == Routes.APIARY_LIST && usesSideRail(screenWidthDp) -> null
    else -> READABLE_WIDTH
}

/** The window width from which the five places sit in a rail on the left instead of a bar below. */
const val SIDE_RAIL_MIN_WIDTH_DP = 840

fun usesSideRail(screenWidthDp: Int): Boolean = screenWidthDp >= SIDE_RAIL_MIN_WIDTH_DP
