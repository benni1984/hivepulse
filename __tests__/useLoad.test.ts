import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor, act } from '@testing-library/react';
import { useLoad } from '@/hooks/useLoad';

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>(r => { resolve = r; });
  return { promise, resolve };
}

describe('useLoad', () => {
  it('counts as loading and asks nothing while there is no key', () => {
    const load = vi.fn();
    const { result } = renderHook(() => useLoad(null, load, () => {}));
    expect(result.current).toBe(true);
    expect(load).not.toHaveBeenCalled();
  });

  it('drops the answer to an earlier key that arrives late', async () => {
    const first = deferred<string>();
    const second = deferred<string>();
    const onData = vi.fn();
    const { result, rerender } = renderHook(
      ({ key }) => useLoad(key, () => (key === 'a' ? first.promise : second.promise), onData),
      { initialProps: { key: 'a' } },
    );
    rerender({ key: 'b' });
    await act(async () => { second.resolve('new'); });
    await act(async () => { first.resolve('old'); });

    expect(onData.mock.calls).toEqual([['new']]);
    expect(result.current).toBe(false);
  });

  it('reports a failure and stops loading', async () => {
    const onError = vi.fn();
    const { result } = renderHook(() => useLoad('a', () => Promise.reject(new Error('x')), () => {}, onError));
    await waitFor(() => expect(result.current).toBe(false));
    expect(onError).toHaveBeenCalledTimes(1);
  });

  it('is loading again as soon as the key changes', async () => {
    const { result, rerender } = renderHook(
      ({ key }) => useLoad(key, () => (key === 'a' ? Promise.resolve(1) : new Promise<number>(() => {})), () => {}),
      { initialProps: { key: 'a' } },
    );
    await waitFor(() => expect(result.current).toBe(false));
    rerender({ key: 'b' });
    expect(result.current).toBe(true);
  });
});
