import type { ConfigurationHealth } from '@/lib/api';

/**
 * What the admin health page says about the Paddle API key (#528).
 *
 * A function rather than three branches inside the component, because the one thing worth
 * testing here is arithmetic the renderer cannot show: `days_left` is **negative** once the key
 * has expired, and a sentence reading "expired -28 day(s) ago" is the kind of detail that makes
 * somebody doubt the whole warning.
 */
export interface Notice {
  key: string;
  values?: Record<string, number>;
}

export function paddleKeyNotice(config: ConfigurationHealth): Notice | null {
  // Not an absence: the live Paddle account does not allow a key without an expiry date, so
  // there is one, and it is only missing from here.
  if (!config.paddle_key_expiry_known) return { key: 'admin.health.paddleKeyUnknown' };

  const left = config.paddle_key_days_left ?? 0;

  // Expired first, and it keeps `expiring_soon` set as well — a page that only said "expiring
  // soon" would fall silent the moment the thing it warned about happened.
  if (config.paddle_key_expired) {
    return { key: 'admin.health.paddleKeyExpired', values: { days: Math.abs(left) } };
  }
  if (config.paddle_key_expiring_soon) {
    return { key: 'admin.health.paddleKeyExpiring', values: { days: left } };
  }
  return null;
}

/**
 * The one checkout combination nobody intends: selling is on and nothing can be sold.
 *
 * Selling on the website needs two things that live in two places. `WEB_CHECKOUT_ENABLED` is a
 * **server** value, so it arrives on this page with the rest of the configuration health. The
 * public SDK key is a **build** value the server never sees, read in the browser out of
 * `NEXT_PUBLIC_REVENUECAT_WEB_KEY` — which is why it is an argument here rather than a field.
 *
 * To a visitor the two are the same fact: either one missing shows "cannot be bought here yet".
 * That is correct for them and useless for us, because it does not say which half is missing.
 * It is how production came to have an approved Paddle domain, a product with a price, and a
 * site that could not take a franc, with nothing anywhere pointing at the gap.
 *
 * **The reverse is deliberately silent.** A key in the build while the flag is off is the
 * normal state before launch: the key is meant to change nothing on its own, so that the
 * morning Paddle approves a domain is a flag to flip rather than a release to ship (#530).
 */
export function webCheckoutNotice(
  config: ConfigurationHealth,
  hasPublicKey: boolean,
): Notice | null {
  if (config.web_checkout_enabled && !hasPublicKey) {
    return { key: 'admin.health.webCheckoutKeyMissing' };
  }
  return null;
}
