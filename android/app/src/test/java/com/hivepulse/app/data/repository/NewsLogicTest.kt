package com.hivepulse.app.data.repository

import com.hivepulse.app.data.api.NewsEntryOut
import com.hivepulse.app.data.api.NewsTextOut
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/**
 * What the apps do with the news (#736). The iPhone's `NewsLogicTests` holds the same cases.
 */
class NewsLogicTest {

    private fun entry(id: String, important: Boolean = false, de: String = "Titel $id") = NewsEntryOut(
        id = id, date = "2026-12-10", tag = "fix", important = important,
        text = mapOf("en" to NewsTextOut("Title $id", "Body"), "de" to NewsTextOut(de, "Text")),
    )

    @Test
    fun `the text comes in the app's language`() {
        assertEquals("Titel a", NewsLogic.textFor(entry("a"), "de").title)
    }

    @Test
    fun `a language without text falls back to English`() {
        assertEquals("Title a", NewsLogic.textFor(entry("a"), "pl").title)
        assertEquals("Title a", NewsLogic.textFor(entry("a", de = ""), "de").title)
    }

    @Test
    fun `only entries not seen are unseen`() {
        val entries = listOf(entry("a"), entry("b"), entry("c"))
        assertEquals(listOf("a", "c"), NewsLogic.unseen(entries, setOf("b")).map { it.id })
    }

    @Test
    fun `the banner is the newest important entry that was not dismissed`() {
        val entries = listOf(entry("new", important = true), entry("mid"), entry("old", important = true))
        assertEquals("new", NewsLogic.banner(entries, emptySet())?.id)
        assertEquals("old", NewsLogic.banner(entries, setOf("new"))?.id)
    }

    @Test
    fun `an ordinary entry never becomes a banner`() {
        assertNull(NewsLogic.banner(listOf(entry("a"), entry("b")), emptySet()))
        assertNull(NewsLogic.banner(listOf(entry("a", important = true)), setOf("a")))
    }
}
