package com.hivepulse.app.ui.news

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.hivepulse.app.R
import com.hivepulse.app.data.api.NewsEntryOut
import com.hivepulse.app.data.repository.NewsLogic
import com.hivepulse.app.ui.calendar.appLanguage
import com.hivepulse.app.ui.common.LoadingScreen
import com.hivepulse.app.ui.theme.Stone200

/** Settings → News: what the website's news page shows, in the app's language (#736). */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NewsScreen(onBack: () -> Unit, vm: NewsViewModel = hiltViewModel()) {
    val state by vm.state.collectAsState()
    LaunchedEffect(Unit) { vm.load(markSeen = true) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(stringResource(R.string.news_title)) },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, null) } },
            )
        }
    ) { padding ->
        when {
            !state.isLoaded -> LoadingScreen()
            state.failed -> Text(
                stringResource(R.string.news_load_failed),
                modifier = Modifier.padding(padding).padding(16.dp).testTag("newsFailed"),
            )
            state.entries.isEmpty() -> Text(
                stringResource(R.string.news_empty),
                modifier = Modifier.padding(padding).padding(16.dp).testTag("newsEmpty"),
            )
            else -> LazyColumn(
                modifier = Modifier.padding(padding).testTag("newsList"),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                items(state.entries, key = { it.id }) { entry ->
                    NewsCard(entry, isNew = entry.id in state.freshIds)
                }
            }
        }
    }
}

@Composable
private fun NewsCard(entry: NewsEntryOut, isNew: Boolean) {
    val text = NewsLogic.textFor(entry, appLanguage())
    Card(
        modifier = Modifier.fillMaxWidth().testTag("newsCard"),
        shape = MaterialTheme.shapes.large,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, Stone200),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {
        Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(tagLabel(entry.tag), style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary)
                Text(entry.date, style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                if (isNew) Text(stringResource(R.string.news_new), style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary)
            }
            Text(text.title, style = MaterialTheme.typography.titleMedium)
            // Blank lines separate paragraphs; plain text, as the contract says.
            Text(text.body, style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
internal fun tagLabel(tag: String): String = stringResource(
    when (tag) {
        "feature" -> R.string.news_tag_feature
        "fix" -> R.string.news_tag_fix
        "design" -> R.string.news_tag_design
        "release" -> R.string.news_tag_release
        "privacy" -> R.string.news_tag_privacy
        else -> R.string.news_title
    }
)

/**
 * An important entry, above the apiary list, until it is dismissed (#736). A tap on the card opens
 * the whole list; the cross only hides this one.
 */
@Composable
fun NewsBannerCard(entry: NewsEntryOut, onOpen: () -> Unit, onDismiss: () -> Unit) {
    val text = NewsLogic.textFor(entry, appLanguage())
    Card(
        modifier = Modifier.fillMaxWidth().testTag("newsBanner"),
        onClick = onOpen,
        shape = MaterialTheme.shapes.large,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {
        Row(
            Modifier.fillMaxWidth().padding(start = 16.dp, top = 8.dp, bottom = 8.dp, end = 4.dp),
            verticalAlignment = androidx.compose.ui.Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(text.title, style = MaterialTheme.typography.titleSmall)
                Text(text.body, style = MaterialTheme.typography.bodySmall, maxLines = 2,
                    overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis)
            }
            TextButton(onClick = onDismiss, modifier = Modifier.testTag("newsBannerDismiss")) {
                Text(stringResource(R.string.news_dismiss))
            }
        }
    }
}
