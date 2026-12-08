import { describe, it, expect } from 'vitest';
import { paddleKeyNotice, webCheckoutNotice } from '@/lib/adminHealthNotices';
import type { ConfigurationHealth } from '@/lib/api';

/**
 * What the admin health page says about the Paddle API key (#528).
 *
 * Separate from `AdminHealthPage.test.tsx` because that file's translation mock returns the key
 * and drops the values, so the one thing worth checking here — that a key which expired 28 days
 * ago is reported as 28 and not as −28 — cannot be seen through the renderer.
 */
const healthy: ConfigurationHealth = {
  environment: 'production',
  signing_key_is_the_public_default: false,
  crash_reporting_configured: true,
  push_android_configured: true,
  push_ios_configured: true,
  paddle_key_expiry_known: true,
  paddle_key_expires_at: '2099-01-01',
  paddle_key_days_left: 999,
  paddle_key_expiring_soon: false,
  paddle_key_expired: false,
  web_checkout_enabled: false,
  store_checkout_enabled: false,
};

describe('paddleKeyNotice', () => {
  it('says nothing while the date is far away', () => {
    expect(paddleKeyNotice(healthy)).toBeNull();
  });

  it('reports a missing date as a finding of its own', () => {
    // The live Paddle account does not allow a key without an expiry date, so there is one and
    // it is only missing from here.
    const notice = paddleKeyNotice({
      ...healthy, paddle_key_expiry_known: false, paddle_key_expires_at: null,
      paddle_key_days_left: null,
    });

    expect(notice).toEqual({ key: 'admin.health.paddleKeyUnknown' });
  });

  it('counts down inside the last month', () => {
    const notice = paddleKeyNotice({
      ...healthy, paddle_key_expires_at: '2027-03-15', paddle_key_days_left: 14,
      paddle_key_expiring_soon: true,
    });

    expect(notice).toEqual({ key: 'admin.health.paddleKeyExpiring', values: { days: 14 } });
  });

  it('reports a key that has already expired in positive days', () => {
    // `days_left` is negative by then. "Expired -28 day(s) ago" is the kind of detail that
    // makes somebody doubt the whole warning.
    const notice = paddleKeyNotice({
      ...healthy, paddle_key_expires_at: '2027-02-01', paddle_key_days_left: -28,
      paddle_key_expiring_soon: true, paddle_key_expired: true,
    });

    expect(notice).toEqual({ key: 'admin.health.paddleKeyExpired', values: { days: 28 } });
  });

  it('prefers "expired" over "expiring soon" when both are set', () => {
    // The server sets both on purpose, so that a page which only knew "soon" would not fall
    // silent at the moment the thing it warned about actually happened.
    const notice = paddleKeyNotice({
      ...healthy, paddle_key_days_left: -1, paddle_key_expiring_soon: true,
      paddle_key_expired: true,
    });

    expect(notice?.key).toBe('admin.health.paddleKeyExpired');
  });

  it('survives a server that sends no number with its flag', () => {
    // An older server, or one that answered oddly. Zero days is wrong but harmless; a crash on
    // the health page is not.
    const notice = paddleKeyNotice({
      ...healthy, paddle_key_days_left: null, paddle_key_expiring_soon: true,
    });

    expect(notice).toEqual({ key: 'admin.health.paddleKeyExpiring', values: { days: 0 } });
  });
});

describe('webCheckoutNotice', () => {
  /**
   * The gap this exists for, from the day it was found: production had an approved Paddle
   * domain, a product with a price, and a site that could not take a franc — because
   * `WEB_CHECKOUT_ENABLED` and `NEXT_PUBLIC_REVENUECAT_WEB_KEY` live in different places and
   * nothing compared them. A visitor is shown the same sentence whichever half is missing, so
   * the symptom could not tell them apart.
   */
  it('warns when selling is on and the build carries no key', () => {
    const notice = webCheckoutNotice({ ...healthy, web_checkout_enabled: true }, false);

    expect(notice).toEqual({ key: 'admin.health.webCheckoutKeyMissing' });
  });

  it('stays silent when a key is shipped while selling is off', () => {
    // The normal state before launch, and the reason the key is a build value and the switch a
    // server value: deploying the key is meant to change nothing on its own, so the morning
    // Paddle approves a domain is a flag to flip and not a release to ship (#530).
    expect(webCheckoutNotice({ ...healthy, web_checkout_enabled: false }, true)).toBeNull();
  });

  it('stays silent when both are in place', () => {
    expect(webCheckoutNotice({ ...healthy, web_checkout_enabled: true }, true)).toBeNull();
  });

  it('stays silent on a deployment that was never told to sell', () => {
    // Neither flag nor key: not a misconfiguration, just a deployment that does not sell.
    // Warning here would put a red line on every staging page and teach people to ignore it.
    expect(webCheckoutNotice(healthy, false)).toBeNull();
  });

  it('does not look at the apps’ switch', () => {
    // `STORE_CHECKOUT_ENABLED` is the apps' side and goes live on Apple's and Google's
    // schedule, not Paddle's. A store selling says nothing about the website's build.
    expect(webCheckoutNotice({ ...healthy, store_checkout_enabled: true }, false)).toBeNull();
  });
});
