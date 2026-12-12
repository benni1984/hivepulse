package com.hivepulse.app.ui.inspections

import com.hivepulse.app.R

/**
 * What the form offers for "what was fed", in the order of the buttons. These are the values the API
 * stores (it keeps a free string, and the iPhone sends whatever was typed), so they never change;
 * only what the beekeeper reads does. They used to be shown as they are, in English, on every phone
 * (#649).
 */
internal val FEEDING_TYPES = listOf("sugar syrup", "fondant", "pollen substitute", "other")

/** The translated label for a stored feeding type, or null for text typed on another client. */
internal fun feedingTypeLabelRes(value: String): Int? = when (value.trim().lowercase()) {
    "sugar syrup"       -> R.string.feeding_type_sugar_syrup
    "fondant"           -> R.string.feeding_type_fondant
    "pollen substitute" -> R.string.feeding_type_pollen_substitute
    "other"             -> R.string.feeding_type_other
    else                -> null
}
