package com.hivepulse.app.ui.settings

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.selection.toggleable
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import com.hivepulse.app.R
import java.time.LocalDate
import java.time.Month
import java.time.ZoneOffset
import java.time.format.TextStyle
import java.util.Locale

// The season is stored as a first and a last month, both included; a first month after the last
// one is a season across the new year, which is how the server reads it.

internal enum class SeasonKind { ALL_YEAR, ONE, RANGE, WRAPS }

internal fun seasonKind(start: Int, end: Int): SeasonKind = when {
    end % 12 + 1 == start -> SeasonKind.ALL_YEAR
    start == end          -> SeasonKind.ONE
    start < end           -> SeasonKind.RANGE
    else                  -> SeasonKind.WRAPS
}

internal fun inSeason(month: Int, start: Int, end: Int): Boolean =
    if (start <= end) month in start..end else month >= start || month <= end

/** The month as a list entry is capitalised; inside a sentence it keeps the language's own case. */
private fun monthInSentence(month: Int, locale: Locale = Locale.getDefault()): String =
    Month.of(month).getDisplayName(TextStyle.FULL_STANDALONE, locale)

private fun monthEntry(month: Int, locale: Locale = Locale.getDefault()): String =
    monthInSentence(month, locale).replaceFirstChar { it.titlecase(locale) }

@Composable
internal fun ReminderSeasonFields(
    allYear: Boolean,
    onAllYearChange: (Boolean) -> Unit,
    start: Int,
    onStartChange: (Int) -> Unit,
    end: Int,
    onEndChange: (Int) -> Unit,
    // The server decides by the UTC month.
    thisMonth: Int = LocalDate.now(ZoneOffset.UTC).monthValue,
) {
    val from = if (allYear) 1 else start
    val to = if (allYear) 12 else end

    Row(
        Modifier
            .fillMaxWidth()
            .testTag("reminderAllYear")
            .toggleable(value = allYear, role = Role.Switch, onValueChange = onAllYearChange),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(
            stringResource(R.string.reminder_all_year),
            style = MaterialTheme.typography.bodyMedium,
            modifier = Modifier.weight(1f)
        )
        Switch(checked = allYear, onCheckedChange = null)
    }
    if (!allYear) {
        MonthRow(stringResource(R.string.reminder_season_start), start, onStartChange)
        MonthRow(stringResource(R.string.reminder_season_end), end, onEndChange)
    }
    Text(
        when (seasonKind(from, to)) {
            SeasonKind.ALL_YEAR -> stringResource(R.string.reminder_season_all_year)
            SeasonKind.ONE      -> stringResource(R.string.reminder_season_one, monthInSentence(from))
            SeasonKind.RANGE    -> stringResource(R.string.reminder_season_range, monthInSentence(from), monthInSentence(to))
            SeasonKind.WRAPS    -> stringResource(R.string.reminder_season_wraps, monthInSentence(from), monthInSentence(to))
        },
        style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant
    )
    if (!inSeason(thisMonth, from, to)) {
        Text(
            stringResource(R.string.reminder_season_none, monthInSentence(thisMonth)),
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.primary
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MonthRow(label: String, month: Int, onChange: (Int) -> Unit) {
    var expanded by remember { mutableStateOf(false) }
    Row(
        Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(label, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
        ExposedDropdownMenuBox(expanded = expanded, onExpandedChange = { expanded = it }) {
            OutlinedTextField(
                value = monthEntry(month),
                onValueChange = {},
                readOnly = true,
                singleLine = true,
                trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = expanded) },
                modifier = Modifier.menuAnchor(MenuAnchorType.PrimaryNotEditable).width(170.dp)
            )
            ExposedDropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                (1..12).forEach { m ->
                    DropdownMenuItem(
                        text = { Text(monthEntry(m)) },
                        onClick = { onChange(m); expanded = false }
                    )
                }
            }
        }
    }
}
