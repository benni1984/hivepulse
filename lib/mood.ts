/**
 * Mood counts, and the share of each mood, for the apiary and hive pages.
 *
 * The shape matters here. The server builds `mood_distribution` from a
 * `defaultdict(int)` over the inspections that recorded a mood and returns
 * `dict(...)` of it, so a mood nobody has recorded is *missing* from the
 * object, and an apiary or hive without any inspections gets `{}` — not three
 * zeroes. The web used to type the field as three required numbers, which let
 * `dist.calm + dist.nervous + dist.aggressive` be `NaN`; `NaN === 0` is false,
 * so the zero-check never fired and the page rendered "NaN% ()" on the first
 * screen a new beekeeper sees (#483).
 */

/** Counts per mood, as the server sends them: absent means nobody recorded it. */
export type MoodDistribution = Partial<Record<'calm' | 'nervous' | 'aggressive', number>>;

export interface MoodShare {
  calm: number;
  nervous: number;
  aggressive: number;
  calmPct: number;
  nervousPct: number;
  aggressivePct: number;
}

/**
 * Counts and rounded percentages, or `null` when there is nothing to show —
 * no inspections, or none that recorded a mood. The caller renders its
 * `noMoodData` sentence for `null`.
 *
 * Only the three moods the bar and the legend actually draw count towards the
 * total, so the three percentages always describe the same whole.
 */
export function moodPct(dist: MoodDistribution | null | undefined): MoodShare | null {
  const calm = dist?.calm ?? 0;
  const nervous = dist?.nervous ?? 0;
  const aggressive = dist?.aggressive ?? 0;
  const total = calm + nervous + aggressive;
  if (total <= 0) return null;
  const [calmPct, nervousPct, aggressivePct] = shares([calm, nervous, aggressive], total);
  return { calm, nervous, aggressive, calmPct, nervousPct, aggressivePct };
}

/** Whole percentages that add up to 100: what rounding down leaves over goes to the largest remainders. */
function shares(counts: number[], total: number): number[] {
  const exact = counts.map(n => (n * 100) / total);
  const result = exact.map(Math.floor);
  const left = 100 - result.reduce((sum, n) => sum + n, 0);
  exact
    .map((value, i) => ({ i, rest: value - result[i] }))
    .sort((a, b) => b.rest - a.rest)
    .slice(0, left)
    .forEach(({ i }) => { result[i] += 1; });
  return result;
}
