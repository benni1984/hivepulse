package com.hivepulse.app.ui.hornet

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Photo
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import coil.compose.SubcomposeAsyncImage
import coil.compose.SubcomposeAsyncImageContent
import coil.request.ImageRequest
import android.content.Context
import androidx.compose.ui.platform.LocalContext
import com.hivepulse.hornetkit.R
import com.hivepulse.app.data.api.HornetSightingOut
import com.hivepulse.app.data.repository.ReportResult
import com.hivepulse.hornetkit.HornetLoading
import com.hivepulse.hornetkit.HornetStatusBadge

@Composable
fun HornetCommunityContent(vm: HornetViewModel) {
    val state by vm.state.collectAsState()

    LaunchedEffect(Unit) { vm.loadSightings() }

    when {
        state.isLoading && state.sightings.isEmpty() -> HornetLoading()
        state.sightings.isEmpty() -> {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text(stringResource(R.string.hornet_community_empty),
                    style = MaterialTheme.typography.titleMedium)
            }
        }
        else -> {
            LazyColumn(
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                items(state.sightings) { sighting ->
                    SightingCard(sighting = sighting, vm = vm)
                }

                if (state.sightingsPage < state.sightingsPages) {
                    item {
                        OutlinedButton(
                            onClick = { vm.loadSightings(state.sightingsPage + 1) },
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(stringResource(R.string.action_load_more))
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SightingCard(sighting: HornetSightingOut, vm: HornetViewModel) {
    val statusColor = when (sighting.status) {
        "confirmed" -> MaterialTheme.colorScheme.tertiary
        "rejected"  -> MaterialTheme.colorScheme.error
        else        -> MaterialTheme.colorScheme.secondary
    }
    val statusLabel = when (sighting.status) {
        "confirmed" -> stringResource(R.string.hornet_community_confirmed)
        "rejected"  -> stringResource(R.string.hornet_community_rejected)
        else        -> stringResource(R.string.hornet_community_pending)
    }

    Card(modifier = Modifier.fillMaxWidth()) {
        Column {
            // Photo
            SubcomposeAsyncImage(
                model = sightingPhotoRequest(LocalContext.current, sighting.photoUrl),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxWidth().height(200.dp)
            ) {
                when (painter.state) {
                    is coil.compose.AsyncImagePainter.State.Error -> {
                        Box(Modifier.fillMaxSize().height(200.dp), contentAlignment = Alignment.Center) {
                            Icon(Icons.Default.Photo, null)
                        }
                    }
                    else -> SubcomposeAsyncImageContent()
                }
            }

            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    sighting.description?.let {
                        Text(it, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
                    } ?: Spacer(Modifier.weight(1f))

                    HornetStatusBadge(statusLabel, color = statusColor)
                }

                sighting.reporterName?.let {
                    Text(it, style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                }

                // Report as objectionable (#661): both stores want this on public user photos
                val reportNote = vm.state.collectAsState().value.reportNotes[sighting.id]
                if (reportNote != null) {
                    Text(
                        stringResource(
                            if (reportNote == ReportResult.Reported) R.string.hornet_community_report_thanks
                            else R.string.hornet_community_report_again
                        ),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                } else {
                    TextButton(onClick = { vm.report(sighting.id) }) {
                        Text(stringResource(R.string.hornet_community_report_photo))
                    }
                }

                // Voting buttons (pending only)
                if (sighting.status == "pending") {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = { vm.vote(sighting.id, "yes") }) {
                            Text("${stringResource(R.string.hornet_community_vote_yes)} (${sighting.yesVotes})")
                        }
                        OutlinedButton(onClick = { vm.vote(sighting.id, "no") }) {
                            Text("${stringResource(R.string.hornet_community_vote_no)} (${sighting.noVotes})")
                        }
                    }
                }
            }
        }
    }
}

// Wikimedia and others answer 403 to a bare "okhttp/x" agent (#880): say who is asking.
internal fun sightingPhotoRequest(context: Context, url: String?): ImageRequest =
    ImageRequest.Builder(context)
        .data(url)
        .addHeader("User-Agent", "HivePulse-Android (https://hivepulse.multihead.de)")
        .build()
