import { describe, it, expect } from 'vitest';
import { inSeason, seasonKind } from '@/lib/reminderSeason';

describe('seasonKind', () => {
  it('reads every first month right after the last one as the whole year', () => {
    expect(seasonKind(1, 12)).toBe('allYear');
    expect(seasonKind(4, 3)).toBe('allYear');
  });
  it('tells one month, a range and a season across the new year apart', () => {
    expect(seasonKind(4, 4)).toBe('one');
    expect(seasonKind(4, 8)).toBe('range');
    expect(seasonKind(10, 2)).toBe('wraps');
  });
});

describe('inSeason', () => {
  it('counts both ends, also across the new year', () => {
    expect(inSeason(4, 4, 4)).toBe(true);
    expect(inSeason(12, 4, 4)).toBe(false);
    expect(inSeason(12, 10, 2)).toBe(true);
    expect(inSeason(2, 10, 2)).toBe(true);
    expect(inSeason(5, 10, 2)).toBe(false);
  });
});
