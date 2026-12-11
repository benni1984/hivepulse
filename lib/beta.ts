/**
 * Where testers sign up. Both links come from the stores and do not exist until a test
 * track has been created there, so each is empty until then and the page says so instead
 * of offering a dead button.
 *
 * Google requires a new personal developer account to run a **closed** test with at least
 * 12 opted-in testers for 14 consecutive days before the app may be published. That is why
 * this page exists: recruiting those twelve is the gating step, not the store texts.
 *
 * Play Console → Testing → Closed testing → Testers → "Copy link" gives the Android URL.
 * App Store Connect → TestFlight → Public link gives the iPhone one.
 */
export interface BetaLinks {
  /** Play Console opt-in URL for the closed test. */
  android: string;
  /** TestFlight public link. */
  ios: string;
  /**
   * Google Group that is set as the tester list of the closed test. Anybody may join it
   * without approval, so signing up is two clicks and nobody has to add addresses by hand.
   * Empty until the group exists; the page then falls back to the request form.
   */
  group?: string;
  /**
   * False while the closed test has not started: the group can already be joined, but the
   * opt-in link still says "App not available" and the page says so. True since 5 December
   * 2026 -- the test runs, and the tester source is the group rather than a hand-kept list
   * of addresses, so joining the group is the whole of signing up.
   */
  testOpen?: boolean;
  /** Where testers write; no account needed. */
  email: string;
}

export const BETA: BetaLinks = {
  android: 'https://play.google.com/apps/testing/com.hivepulse.app',
  // Empty since the iPhone app is in the App Store (lib/stores.ts): there is no test to join.
  ios: '',
  group: 'https://groups.google.com/g/hivepulse-testeurs',
  testOpen: true,
  email: 'hivepulse@multihead.de',
};

export function hasAnyBetaLink(links: BetaLinks = BETA): boolean {
  return links.android.trim().length > 0 || links.ios.trim().length > 0;
}
