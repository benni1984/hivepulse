package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.ApiService
import com.hivepulse.app.data.api.NewsEntryOut
import com.hivepulse.app.data.api.NewsTextOut
import com.hivepulse.app.data.api.withServerMessage
import javax.inject.Inject
import javax.inject.Singleton

/** The news written in the admin editor, as the website shows them (#736). */
@Singleton
class NewsRepository @Inject constructor(private val api: ApiService) {
    suspend fun news(): List<NewsEntryOut> = withServerMessage { api.news() }
}

/**
 * What the app decides about news, apart from drawing it. Pure, so the rules are tested without
 * a server or a screen. The iPhone's `NewsLogic` is the same three functions.
 */
object NewsLogic {

    /** The text in the app's language; English when that one is empty, which a published entry never is. */
    fun textFor(entry: NewsEntryOut, language: String): NewsTextOut {
        val own = entry.text[language]
        if (own != null && own.title.isNotBlank()) return own
        return entry.text["en"] ?: NewsTextOut()
    }

    /** Entries this device has not opened the news list since. */
    fun unseen(entries: List<NewsEntryOut>, seen: Set<String>): List<NewsEntryOut> =
        entries.filter { it.id !in seen }

    /**
     * The one entry to show as a banner: the newest important one that was not dismissed.
     * [entries] arrive newest first, so the first match is the newest.
     */
    fun banner(entries: List<NewsEntryOut>, dismissed: Set<String>): NewsEntryOut? =
        entries.firstOrNull { it.important && it.id !in dismissed }
}
