package com.hivepulse.app.ui.inspections

import com.hivepulse.app.R
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test

/** #649: the feeding types were shown to every beekeeper as the English words the API stores. */
class FeedingTypesTest {

    @Test
    fun `every type the form offers has a translated label`() {
        for (value in FEEDING_TYPES) assertNotNull("no label for \"$value\"", feedingTypeLabelRes(value))
    }

    @Test
    fun `the stored value is the English one, whatever language the label is in`() {
        assertEquals(listOf("sugar syrup", "fondant", "pollen substitute", "other"), FEEDING_TYPES)
    }

    @Test
    fun `a stored value is recognised however it was capitalised`() {
        assertEquals(R.string.feeding_type_fondant, feedingTypeLabelRes("Fondant"))
        assertEquals(R.string.feeding_type_sugar_syrup, feedingTypeLabelRes(" Sugar syrup "))
    }

    @Test
    fun `text typed on another client is shown as it was written`() {
        assertNull(feedingTypeLabelRes("Apiinvert"))
    }
}
