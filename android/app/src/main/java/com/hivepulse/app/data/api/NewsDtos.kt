package com.hivepulse.app.data.api

/** One text of a news entry in one language. */
data class NewsTextOut(val title: String = "", val body: String = "")

/**
 * An entry of `GET /public/news` (#736). All five languages arrive together; the app picks one
 * with [com.hivepulse.app.data.repository.NewsLogic.textFor].
 */
data class NewsEntryOut(
    val id: String,
    val date: String,
    val tag: String,
    val important: Boolean = false,
    val text: Map<String, NewsTextOut> = emptyMap(),
)
