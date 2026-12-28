'use client';

import { useSyncExternalStore } from 'react';

function subscribe(onChange: () => void) {
  window.addEventListener('storage', onChange);
  return () => window.removeEventListener('storage', onChange);
}

/**
 * A value read from `localStorage`. The server has no idea what this browser holds, so it and
 * the hydrating render get `onServer`, and the real value follows right after. `read` is asked
 * again on every render, so it has to return a primitive.
 */
export function useStored<T extends string | boolean>(read: () => T, onServer: T): T {
  return useSyncExternalStore(subscribe, read, () => onServer);
}
