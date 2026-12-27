package com.hivepulse.app.ui.hornet

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.hilt.navigation.compose.hiltViewModel
import com.hivepulse.hornetkit.R

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HornetHomeScreen(vm: HornetViewModel = hiltViewModel()) {
    val tabs = listOf(
        stringResource(R.string.hornet_tab_info),
        stringResource(R.string.hornet_tab_map),
        stringResource(R.string.hornet_tab_report),
        stringResource(R.string.hornet_tab_community),
        stringResource(R.string.hornet_tab_traps)
    )
    var selectedTab by remember { mutableIntStateOf(0) }

    Scaffold(
        topBar = {
            Column {
                TopAppBar(title = { Text(stringResource(R.string.hornet_title)) })
                ScrollableTabRow(selectedTabIndex = selectedTab) {
                    tabs.forEachIndexed { index, label ->
                        Tab(
                            selected = selectedTab == index,
                            onClick = { selectedTab = index },
                            text = { Text(label) }
                        )
                    }
                }
            }
        }
    ) { padding ->
        Box(Modifier.padding(padding).fillMaxSize()) {
            when (selectedTab) {
                0 -> HornetInfoContent(vm = vm)
                1 -> HornetMapContent(vm = vm)
                2 -> HornetReportContent(vm = vm)
                3 -> HornetCommunityContent(vm = vm)
                4 -> HornetTrapsContent(vm = vm)
            }
        }
    }
}
