package com.hivepulse.app.ui.common

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.CornerSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.isSpecified
import androidx.compose.ui.unit.sp
import com.hivepulse.app.R
import com.hivepulse.app.ui.theme.Amber500
import com.hivepulse.app.ui.theme.Stone200
import com.hivepulse.app.ui.theme.Stone900

@Composable
fun ErrorBanner(message: String, onDismiss: (() -> Unit)? = null) {
    // No connection is not an error: a calm card, not the red one (#704).
    val offline = message.isOfflineError || message == SESSION_EXPIRED_ERROR
    val container = if (offline) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.errorContainer
    val content = if (offline) MaterialTheme.colorScheme.onSecondaryContainer else MaterialTheme.colorScheme.onErrorContainer
    Card(
        colors = CardDefaults.cardColors(containerColor = container),
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp).testTag(if (offline) "offlineNotice" else "errorBanner")
    ) {
        Row(modifier = Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(if (offline) Icons.Default.Info else Icons.Default.Warning, contentDescription = null, tint = content)
            Spacer(Modifier.width(8.dp))
            Text(message.asErrorText(), modifier = Modifier.weight(1f),
                color = content,
                style = MaterialTheme.typography.bodyMedium)
            if (onDismiss != null) TextButton(onClick = onDismiss) { Text("✕") }
        }
    }
}

@Composable
fun LoadingScreen() {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        CircularProgressIndicator(color = Amber500)
    }
}

@Composable
fun InfoRow(label: String, value: String) {
    Row(modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp),
        horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f))
        Text(value, style = MaterialTheme.typography.bodyMedium,
            modifier = Modifier.weight(1f).wrapContentWidth(Alignment.End))
    }
}

@Composable
fun SectionHeader(title: String) {
    Text(
        text = title,
        style = MaterialTheme.typography.titleSmall,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.padding(start = 16.dp, end = 16.dp, top = 20.dp, bottom = 6.dp)
    )
}

/** White card wrapper for form sections. */
@Composable
fun SectionCard(modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    Card(
        modifier  = modifier.fillMaxWidth(),
        shape     = MaterialTheme.shapes.large,
        colors    = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border    = BorderStroke(1.dp, Stone200),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp), content = content)
    }
}

/**
 * Glove-friendly number stepper — large − and + buttons with centred value display.
 * Replaces OutlinedTextField+NumberKeyboard for integer fields.
 */
@Composable
fun NumberStepper(
    label: String,
    value: Int,
    onValueChange: (Int) -> Unit,
    min: Int = 0,
    max: Int = Int.MAX_VALUE,
    step: Int = 1,
) {
    Column {
        Text(label, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(6.dp))
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(64.dp)
                .clip(MaterialTheme.shapes.medium)
                .border(1.dp, Stone200, MaterialTheme.shapes.medium),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            FilledTonalIconButton(
                onClick  = { if (value - step >= min) onValueChange(value - step) },
                enabled  = value > min,
                modifier = Modifier.size(64.dp),
                shape    = MaterialTheme.shapes.medium.copy(
                    topEnd    = CornerSize(0.dp),
                    bottomEnd = CornerSize(0.dp),
                ),
            ) { Icon(Icons.Default.Remove, contentDescription = stringResource(R.string.action_decrease), Modifier.size(28.dp)) }

            Text(
                text     = value.toString(),
                style    = MaterialTheme.typography.headlineSmall.copy(fontWeight = FontWeight.Bold),
                modifier = Modifier.weight(1f).wrapContentWidth(Alignment.CenterHorizontally),
            )

            FilledTonalIconButton(
                onClick  = { if (value + step <= max) onValueChange(value + step) },
                enabled  = value < max,
                modifier = Modifier.size(64.dp),
                shape    = MaterialTheme.shapes.medium.copy(
                    topStart    = CornerSize(0.dp),
                    bottomStart = CornerSize(0.dp),
                ),
            ) { Icon(Icons.Default.Add, contentDescription = stringResource(R.string.action_increase), Modifier.size(28.dp)) }
        }
    }
}

/**
 * Glove-friendly number picker — every value of a small range is its own large button,
 * so a value is one tap away instead of up to ten taps on a small +/- control.
 * Buttons fill the width of the form; tapping the selected value clears it.
 */
@Composable
fun NumberChoiceGrid(
    label: String,
    value: Int?,
    onSelect: (Int?) -> Unit,
    range: IntRange = 0..10,
    perRow: Int = 4,
    testTagPrefix: String? = null,
) {
    Column {
        Text(label, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(8.dp))
        range.toList().chunked(perRow).forEach { row ->
            Row(
                Modifier.fillMaxWidth().padding(bottom = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                row.forEach { number ->
                    val isSelected = value == number
                    val tag = testTagPrefix?.let { "$it$number" }
                    val cell = Modifier
                        .weight(1f)
                        .heightIn(min = 68.dp)
                        .semantics { this.selected = isSelected }
                        .let { if (tag != null) it.testTag(tag) else it }
                    if (isSelected) {
                        Button(
                            onClick = { onSelect(null) },
                            modifier = cell,
                            colors = ButtonDefaults.buttonColors(containerColor = Amber500, contentColor = Stone900),
                            shape = MaterialTheme.shapes.medium,
                        ) { Text("$number", style = MaterialTheme.typography.headlineSmall, maxLines = 1) }
                    } else {
                        OutlinedButton(
                            onClick = { onSelect(number) },
                            modifier = cell,
                            shape = MaterialTheme.shapes.medium,
                            border = BorderStroke(1.5.dp, Stone200),
                        ) { Text("$number", style = MaterialTheme.typography.headlineSmall, maxLines = 1) }
                    }
                }
                // Keep the last row aligned with the ones above it
                repeat(perRow - row.size) { Spacer(Modifier.weight(1f)) }
            }
        }
    }
}

/** Room a choice button leaves around its label. Material's default is 24 dp a side, which in a row of four
 *  on a phone left room for two letters ("Aucune" read "Au", #649). */
private val ChoiceButtonPadding = PaddingValues(horizontal = 4.dp, vertical = 8.dp)

/** The smallest a label is shrunk to before it is allowed to be cut. */
private const val MIN_CHOICE_LABEL_SP = 9f

/**
 * A label that is made smaller until it fits its button instead of being clipped. Wrapping would split
 * a word in the middle, and cutting it leaves "Au / Fai / Mo / Éle" (#649); a slightly smaller word is
 * the one version of this that can still be read with a glove on.
 */
@Composable
private fun ChoiceLabel(text: String) {
    val style = MaterialTheme.typography.labelLarge
    val start = if (style.fontSize.isSpecified) style.fontSize.value else 14f
    var size by remember(text, start) { mutableStateOf(start) }
    Text(
        text,
        style = style,
        fontSize = size.sp,
        maxLines = 1,
        softWrap = false,
        textAlign = TextAlign.Center,
        onTextLayout = { if (it.didOverflowWidth && size > MIN_CHOICE_LABEL_SP) size = (size - 1f).coerceAtLeast(MIN_CHOICE_LABEL_SP) },
    )
}

/**
 * Glove-friendly horizontal toggle button group.
 * Replaces ExposedDropdownMenu and FilterChip rows.
 */
@Composable
fun ToggleButtonGroup(
    label: String,
    options: List<String>,
    selected: Int?,
    onSelect: (Int?) -> Unit,
    allowNone: Boolean = false,
) {
    Column {
        Text(label, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(6.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            options.forEachIndexed { index, option ->
                val isSelected = selected == index
                if (isSelected) {
                    Button(
                        onClick  = { if (allowNone) onSelect(null) else onSelect(index) },
                        modifier = Modifier.weight(1f).heightIn(min = 52.dp),
                        colors   = ButtonDefaults.buttonColors(containerColor = Amber500, contentColor = Color(0xFF1C1917)),
                        shape    = MaterialTheme.shapes.medium,
                        contentPadding = ChoiceButtonPadding,
                    ) { ChoiceLabel(option) }
                } else {
                    OutlinedButton(
                        onClick  = { onSelect(index) },
                        modifier = Modifier.weight(1f).heightIn(min = 52.dp),
                        shape    = MaterialTheme.shapes.medium,
                        border   = BorderStroke(1.5.dp, Stone200),
                        contentPadding = ChoiceButtonPadding,
                    ) { ChoiceLabel(option) }
                }
            }
        }
    }
}

/**
 * The five queen colours of the SICAMM cycle: the value the API stores, the colour it is, and
 * what the beekeeper reads.
 *
 * It is a list and not five literals at the one call site because it was five literals at the
 * one call site, and the inspection detail screen -- which shows the same colour back -- went on
 * upper-casing the raw value for months after the form was fixed (#428).
 */
internal val QUEEN_COLORS = listOf(
    Triple("white",  Color.White,       R.string.queen_color_white),
    Triple("yellow", Color(0xFFFFD700), R.string.queen_color_yellow),
    Triple("red",    Color(0xFFDC2626), R.string.queen_color_red),
    Triple("green",  Color(0xFF16A34A), R.string.queen_color_green),
    Triple("blue",   Color(0xFF2563EB), R.string.queen_color_blue),
)

/** The translated name of a queen colour, for anywhere the API value has to be shown. */
internal fun queenColorLabelRes(value: String): Int =
    QUEEN_COLORS.firstOrNull { it.first == value }?.third ?: R.string.queen_color_white

/**
 * A label that looks like a chip and is not one.
 *
 * `AssistChip` and `SuggestionChip` are buttons. Used with an empty `onClick` -- which is how a
 * hive type, a forage, a sighting status and an advice label were all drawn -- they still ripple
 * under a finger, still take a stop in the focus order, and TalkBack still offers them as
 * something to double-tap to activate. Six promises of an action that was never there (#429).
 *
 * The shape is the iPhone's: a tint of the colour at 15 %, 6dp corners, the text in the colour
 * itself (`HornetCommunityView.swift`, `ApiaryDetailView.swift`).
 */
@Composable
fun StatusBadge(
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

/** SICAMM queen color picker — colored circles. */
@Composable
fun ColorChipRow(
    label: String,
    selected: String?,
    onSelect: (String) -> Unit,
) {
    val options = QUEEN_COLORS
    Column {
        Text(label, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(8.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
            options.forEach { (name, color, labelRes) ->
                val isSelected = selected == name
                val interactionSource = remember { MutableInteractionSource() }
                val colorName = stringResource(labelRes)
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(
                        modifier = Modifier
                            .size(52.dp)
                            .clip(CircleShape)
                            .background(color)
                            .border(
                                width = if (isSelected) 3.dp else 1.5.dp,
                                color = if (isSelected) Amber500 else Stone200,
                                shape = CircleShape,
                            )
                            .clickable(interactionSource = interactionSource, indication = null) { onSelect(name) }
                            // The dot is the whole control: the colour name is only announced, not printed.
                            .semantics {
                                contentDescription = colorName
                                this.selected = isSelected
                            },
                        contentAlignment = Alignment.Center,
                    ) {
                        if (isSelected) Icon(Icons.Default.Check, contentDescription = null,
                            tint     = if (name == "white" || name == "yellow") Color(0xFF1C1917) else Color.White,
                            modifier = Modifier.size(24.dp))
                    }
                }
            }
        }
    }
}

// Simple line chart drawn with Canvas
@Composable
fun SimpleLineChart(
    points: List<Pair<String, Float>>,
    lineColor: Color,
    modifier: Modifier = Modifier
        .fillMaxWidth()
        .height(140.dp)
) {
    if (points.size < 2) {
        Box(modifier, contentAlignment = Alignment.Center) {
            Text("—", color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        return
    }
    val maxVal = points.maxOf { it.second }
    val minVal = points.minOf { it.second }
    val range  = (maxVal - minVal).coerceAtLeast(1f)

    androidx.compose.foundation.Canvas(modifier) {
        val path = androidx.compose.ui.graphics.Path()
        points.forEachIndexed { i, (_, v) ->
            val x = size.width * i / (points.size - 1)
            val y = size.height * (1f - (v - minVal) / range)
            if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
        }
        drawPath(path, lineColor, style = androidx.compose.ui.graphics.drawscope.Stroke(
            width = 3.dp.toPx(),
            cap   = androidx.compose.ui.graphics.StrokeCap.Round,
            join  = androidx.compose.ui.graphics.StrokeJoin.Round,
        ))
        points.forEachIndexed { i, (_, v) ->
            val x = size.width * i / (points.size - 1)
            val y = size.height * (1f - (v - minVal) / range)
            drawCircle(lineColor, radius = 4.dp.toPx(), center = androidx.compose.ui.geometry.Offset(x, y))
        }
    }
}
