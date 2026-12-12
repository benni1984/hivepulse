package com.hivepulse.app.ui.inspections

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.hivepulse.app.R
import com.hivepulse.app.data.api.InspectionOut
import com.hivepulse.app.ui.common.queenColorLabelRes
import com.hivepulse.app.ui.home.formatDay
import kotlinx.coroutines.launch

/**
 * What was recorded on one visit, read-only, as short labelled lines. Only what was actually
 * recorded appears, so a visit with three answers is three lines.
 *
 * Used twice: as the "Last visit" card at the top of the hive page, which is what the scan lands
 * on, and as each entry on the "Earlier visits" page of the inspection form. The twin of the
 * iPhone's `InspectionSummaryView`; change one, change both.
 */
@Composable
fun InspectionSummary(insp: InspectionOut, modifier: Modifier = Modifier) {
    val yes = stringResource(R.string.label_yes)
    val no = stringResource(R.string.label_no)
    fun yn(b: Boolean) = if (b) yes else no

    val lines = buildList {
        insp.queenSeen?.let { seen ->
            val color = insp.queenColor?.takeIf { seen }?.let { stringResource(queenColorLabelRes(it)) }
            add(stringResource(R.string.field_queen_seen) to listOfNotNull(yn(seen), color).joinToString(", "))
        }
        insp.broodFrames?.let { add(stringResource(R.string.field_brood_frames) to "$it") }
        insp.honeyFrames?.let { add(stringResource(R.string.field_honey_frames) to "$it") }
        insp.mood?.let { add(stringResource(R.string.field_mood) to stringResource(moodLabelRes(it))) }
        insp.populationStrength?.let { add(stringResource(R.string.field_population_strength) to stringResource(strengthLabelRes(it))) }
        insp.swarmCellsSeen?.let { add(stringResource(R.string.field_swarm_cells_seen) to yn(it)) }
        insp.varroaLevel?.let { add(stringResource(R.string.field_varroa_level) to stringResource(varroaLabelRes(it))) }
        insp.treatmentApplied?.takeIf { it.isNotBlank() }?.let { add(stringResource(R.string.field_treatment_applied) to it) }
        insp.feedingDone?.let { done ->
            val type = insp.feedingType?.takeIf { done && it.isNotBlank() }
                ?.let { t -> feedingTypeLabelRes(t)?.let { r -> stringResource(r) } ?: t }
            add(stringResource(R.string.field_feeding_done) to listOfNotNull(yn(done), type).joinToString(", "))
        }
        insp.weightKg?.let { add(stringResource(R.string.field_weight_kg) to "%.1f kg".format(it)) }
    }

    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(formatDay(insp.date), style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.SemiBold))
            insp.createdByName?.let {
                Text(stringResource(R.string.label_recorded_by, it),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        lines.forEach { (label, value) ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text(label, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Spacer(Modifier.width(12.dp))
                Text(value, style = MaterialTheme.typography.bodyMedium, textAlign = TextAlign.End)
            }
        }
        insp.notes?.takeIf { it.isNotBlank() }?.let {
            Text(it, Modifier.padding(top = 2.dp).testTag("summaryNotes"), style = MaterialTheme.typography.bodyMedium)
        }
    }
}

/**
 * The two pages of the inspection form: what is being recorded now, and the visits before it.
 *
 * Swiping sideways or tapping a tab moves between them. The form's state is held by the screen
 * that calls this, above the pager, and `beyondViewportPageCount = 1` keeps the form composed
 * while the history is shown, so nothing typed is lost either way. With no earlier visit (a new
 * hive) there is nothing to switch to, so no pager is built.
 *
 * Tabs as well as the swipe: a sideways swipe is hard to hit with gloves, and it competes with
 * the frame grids and the horizontally scrolling chip rows on the form.
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun InspectionHistoryPager(
    history: List<InspectionOut>,
    modifier: Modifier = Modifier,
    form: @Composable () -> Unit,
) {
    if (history.isEmpty()) {
        Box(modifier) { form() }
        return
    }
    val pager = rememberPagerState { 2 }
    val scope = rememberCoroutineScope()
    Column(modifier) {
        TabRow(selectedTabIndex = pager.currentPage, modifier = Modifier.testTag("inspectionPageSwitch")) {
            Tab(
                selected = pager.currentPage == 0,
                onClick = { scope.launch { pager.animateScrollToPage(0) } },
                modifier = Modifier.heightIn(min = 52.dp).testTag("pageNowTab"),
                text = { Text(stringResource(R.string.inspection_form_page_now)) },
            )
            Tab(
                selected = pager.currentPage == 1,
                onClick = { scope.launch { pager.animateScrollToPage(1) } },
                modifier = Modifier.heightIn(min = 52.dp).testTag("pageHistoryTab"),
                text = { Text(stringResource(R.string.inspection_form_page_history)) },
            )
        }
        HorizontalPager(state = pager, modifier = Modifier.fillMaxSize().testTag("inspectionPager"), beyondViewportPageCount = 1) { page ->
            if (page == 0) form()
            else LazyColumn(
                Modifier.fillMaxSize().testTag("inspectionHistoryList"),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                items(history, key = { it.id }) { InspectionSummary(it) }
            }
        }
    }
}
