'use client';

import { useEffect, useRef, useState } from 'react';

/**
 * Fetches again whenever `key` changes and answers whether that is still going on.
 *
 * "Loading" is derived rather than set: it is true while the key that last finished is not the
 * key being asked for. Setting it at the top of an effect costs a second render, which is what
 * `react-hooks/set-state-in-effect` reports (#474).
 *
 * A `null` key means "not yet" (the session is still being checked) and counts as loading. An
 * answer to an earlier key is dropped, so a slow request cannot overwrite a newer one. To fetch
 * the same thing again, put a counter into the key.
 */
export function useLoad<T>(
  key: string | null,
  load: () => Promise<T>,
  onData: (data: T) => void,
  onError?: () => void,
): boolean {
  const [settled, setSettled] = useState<string | null>(null);
  // Held in a ref: these are new functions on every render and must not restart the request.
  const latest = useRef({ load, onData, onError });
  useEffect(() => {
    latest.current = { load, onData, onError };
  });

  useEffect(() => {
    if (key === null) return;
    let cancelled = false;
    latest.current
      .load()
      .then(data => { if (!cancelled) latest.current.onData(data); })
      .catch(() => { if (!cancelled) latest.current.onError?.(); })
      .finally(() => { if (!cancelled) setSettled(key); });
    return () => { cancelled = true; };
  }, [key]);

  return key === null || settled !== key;
}
