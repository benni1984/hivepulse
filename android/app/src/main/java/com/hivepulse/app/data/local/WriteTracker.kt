package com.hivepulse.app.data.local

import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Says whether anything was changed on the server while a sync was reading it. Such a reading may
 * lack the new object, and replacing the local copy with it would take that object for deleted.
 */
@Singleton
class WriteTracker @Inject constructor() {
    private val changes = AtomicLong()
    private val running = AtomicInteger()
    private val synced = AtomicLong()

    fun begin() {
        changes.incrementAndGet()
        running.incrementAndGet()
    }

    fun end() {
        changes.incrementAndGet()
        running.decrementAndGet()
    }

    /** A mark to hand to [quietSince] later. */
    fun mark(): Long = changes.get()

    fun quietSince(mark: Long): Boolean = running.get() == 0 && changes.get() == mark

    /** The local copy now holds everything up to [mark]. */
    fun synced(mark: Long) = synced.set(mark)

    /** False once something was changed on the server that no sync has brought back yet. */
    fun reflected(): Boolean = quietSince(synced.get())
}
