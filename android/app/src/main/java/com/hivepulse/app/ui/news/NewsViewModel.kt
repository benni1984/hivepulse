package com.hivepulse.app.ui.news

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.hivepulse.app.data.api.NewsEntryOut
import com.hivepulse.app.data.local.OnboardingStore
import com.hivepulse.app.data.repository.NewsLogic
import com.hivepulse.app.data.repository.NewsRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class NewsState(
    val entries: List<NewsEntryOut> = emptyList(),
    val isLoaded: Boolean = false,
    val failed: Boolean = false,
    /** What this device has opened. */
    val seen: Set<String> = emptySet(),
    val dismissed: Set<String> = emptySet(),
    /** What was new when the list was opened, kept so the "new" marks survive marking it read. */
    val freshIds: Set<String> = emptySet(),
) {
    val unseenCount: Int get() = NewsLogic.unseen(entries, seen).size
    val banner: NewsEntryOut? get() = NewsLogic.banner(entries, dismissed)
}

/**
 * The news in the app (#736): the dot on Settings, the list, and the banner on the apiary list.
 * What was read and what was dismissed lives on this device only; the server keeps nothing per user.
 */
@HiltViewModel
class NewsViewModel @Inject constructor(
    private val repo: NewsRepository,
    private val store: OnboardingStore,
) : ViewModel() {

    private val _state = MutableStateFlow(NewsState())
    val state = _state.asStateFlow()

    /** Fetches the news. A failure is silent for the dot and the banner and only shown on the list. */
    fun load(markSeen: Boolean = false) = viewModelScope.launch {
        runCatching { repo.news() }
            .onSuccess { entries ->
                val ids = entries.map { it.id }.toSet()
                // First fetch ever: what exists is history, not news.
                if (store.newsSeenIds == null) {
                    store.newsSeenIds = ids
                    store.newsDismissedIds = store.newsDismissedIds + ids
                }
                val seen = store.newsSeenIds ?: emptySet()
                val fresh = NewsLogic.unseen(entries, seen).map { it.id }.toSet()
                _state.update {
                    it.copy(entries = entries, isLoaded = true, failed = false, seen = seen,
                        dismissed = store.newsDismissedIds, freshIds = fresh)
                }
                if (markSeen) markAllSeen()
            }
            .onFailure { _state.update { it.copy(isLoaded = true, failed = true) } }
    }

    fun markAllSeen() {
        val seen = (store.newsSeenIds ?: emptySet()) + _state.value.entries.map { it.id }
        store.newsSeenIds = seen
        _state.update { it.copy(seen = seen) }
    }

    fun dismissBanner(id: String) {
        val dismissed = store.newsDismissedIds + id
        store.newsDismissedIds = dismissed
        _state.update { it.copy(dismissed = dismissed) }
    }
}
