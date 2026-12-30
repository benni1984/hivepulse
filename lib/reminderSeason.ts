// The reminder season is stored as a first and a last month, both included. The server reads a
// first month after the last one as a season across the new year.

export type SeasonKind = 'allYear' | 'one' | 'range' | 'wraps';

export function seasonKind(start: number, end: number): SeasonKind {
  if ((end % 12) + 1 === start) return 'allYear';
  if (start === end) return 'one';
  return start < end ? 'range' : 'wraps';
}

export function inSeason(month: number, start: number, end: number): boolean {
  return start <= end ? month >= start && month <= end : month >= start || month <= end;
}
