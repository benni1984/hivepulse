/**
 * Capture all HivePulse web help-page screenshots against staging.
 *
 * Usage:
 *   node scripts/web-screenshots.mjs
 *
 * Env vars (all optional — defaults to staging demo account):
 *   STAGING_URL    https://apiscan-staging.vercel.app
 *   DEMO_EMAIL     demo@apiscan.app
 *   DEMO_PASSWORD  demo1234
 *
 * Output: public/docs/screenshots/*.png
 */

import { chromium } from '@playwright/test';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';
import { capture } from './web-screenshot-capture.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const BASE  = process.env.STAGING_URL  || 'https://apiscan-staging.vercel.app';
const EMAIL = process.env.DEMO_EMAIL   || 'demo@apiscan.app';
const PASS  = process.env.DEMO_PASSWORD || 'demo1234';
const OUT   = path.join(__dirname, '../public/docs/screenshots');

fs.mkdirSync(OUT, { recursive: true });

// ── Helpers ───────────────────────────────────────────────────────────────────

async function shot(page, name, options) {
  await capture(page, name, path.join(OUT, `${name}.png`), options);
}

async function shotElement(page, name, selector) {
  await capture(page, name, path.join(OUT, `${name}.png`), { selector });
}

// The newer screens are best effort: one that cannot be reached is reported and skipped, so the
// screenshots that do work are still delivered (and the pipeline does not fail for a missing panel).
async function soft(name, action) {
  try {
    await action();
  } catch (error) {
    console.warn('! skipped', name, '-', String(error.message ?? error).split(/\r?\n/)[0]);
  }
}

// Scrolls an element to just below the sticky navigation. The dashboard scrolls inside .dash-main,
// not in the window, so this has to go through the element.
async function frame(page, locator) {
  await locator.first().evaluate(el => {
    el.style.scrollMarginTop = '110px';
    el.scrollIntoView({ block: 'start' });
  });
  await page.waitForTimeout(300);
}

async function goto(page, url) {
  await page.goto(url);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(800);
}

// ── Login ─────────────────────────────────────────────────────────────────────

const browser = await chromium.launch({ headless: true });
const ctx  = await browser.newContext({ viewport: { width: 1280, height: 800 } });
// The pictures are taken on staging, which is violet and wears a STAGING label (web/staging.css).
// The help pages show what a user sees, so take that off again on every page load.
await ctx.addInitScript(() => {
  document.addEventListener('DOMContentLoaded', () => document.documentElement.removeAttribute('data-env'));
});
const page = await ctx.newPage();

// The registration form, before signing in -- a help page has shown it since the beginning and
// no script ever took it, so the picture on disk was captured by hand in June and has been
// frozen through the whole redesign since. Public, so it costs one page load here.
await soft('register-form', async () => {
  await goto(page, `${BASE}/en/dashboard/register`);
  // Same shape as the login page below: with a social provider configured the email form sits
  // behind a toggle, and waiting for the email field alone timed out -- the first run of this
  // capture skipped itself for exactly that. Wait for whichever of the two is there.
  const toggle = page.getByTestId('email-signin-toggle');
  await toggle.or(page.locator('input[type=email]')).first().waitFor({ timeout: 15_000 });
  if (await toggle.isVisible()) await toggle.click();
  await page.locator('input[type=email]').first().waitFor({ timeout: 10_000 });
  await shot(page, 'register-form');
});

await goto(page, `${BASE}/en/dashboard/login`);
// Sign-in with Apple or Google comes first; the email form sits behind a toggle once the
// server reports a provider. With no provider there is no toggle, so only click if present.
const emailToggle = page.getByTestId('email-signin-toggle');
await emailToggle.or(page.locator('input[type=email]')).first().waitFor({ timeout: 15_000 });
if (await emailToggle.isVisible()) await emailToggle.click();
await page.fill('input[type=email]', EMAIL);
await page.fill('input[type=password]', PASS);
await Promise.all([
  page.waitForURL('**/dashboard', { timeout: 20_000 }),
  page.click('button[type=submit]'),
]);
await page.waitForTimeout(1_500);

// ── Dashboard overview ────────────────────────────────────────────────────────

// The summary renders nothing at all until its data is there, so there is no spinner to wait for.
await soft('dashboard-apiary-list', async () => {
  await page.getByTestId('home-summary').waitFor({ timeout: 30_000 });
  await shot(page, 'dashboard-apiary-list');
});

// The home summary at the top of the dashboard
await soft('home-summary', () => shotElement(page, 'home-summary', '[data-testid="home-summary"]'));

// New apiary dialog
const newApiaryBtn = page.locator('button').filter({ hasText: /new apiary/i }).first();
if (await newApiaryBtn.count() > 0) {
  await newApiaryBtn.click();
  await page.waitForTimeout(600);
  // The form opens below the summary and its autofocus scrolls the heading under the navigation:
  // make the window tall enough for all of it and go back to the top.
  await page.setViewportSize({ width: 1280, height: 1220 });
  await page.locator('h1').first().evaluate(el => {
    for (let box = el; box; box = box.parentElement) box.scrollTop = 0;
  });
  await page.waitForTimeout(300);
  await shot(page, 'apiary-create-form');
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.keyboard.press('Escape');
  await page.waitForTimeout(400);
}

// ── Hive detail ───────────────────────────────────────────────────────────────

const apiaryCard = page.locator('a[href*="/apiary/"]').first();
if (await apiaryCard.count() > 0) {
  await apiaryCard.click();
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(800);

  // Working together and planned treatments sit at the bottom of the apiary page
  await soft('sharing-panel', () => shotElement(page, 'sharing-panel', '[data-testid="sharing-panel"]'));
  await soft('treatments-panel', () => shotElement(page, 'treatments-panel', '[data-testid="treatments-panel"]'));

  const newHiveBtn = page.locator('button').filter({ hasText: /new hive/i }).first();
  if (await newHiveBtn.count() > 0) {
    await newHiveBtn.click();
    await page.waitForTimeout(600);
    await shot(page, 'hive-create-form');
    await page.keyboard.press('Escape');
    await page.waitForTimeout(400);
  }

  const hiveLink = page.locator('a[href*="/hive/"]').first();
  if (await hiveLink.count() > 0) {
    await hiveLink.click();
    // A client-side navigation: the network can be idle before the address has changed.
    await page.waitForURL('**/hive/**', { timeout: 20_000 });
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(800);
    await shot(page, 'hive-detail-web', { drawn: '.dash-chart-box canvas' });

    // Inspection form modal
    const inspBtn = page.locator('button').filter({ hasText: /new inspection/i }).first();
    await soft('inspection-form', async () => {
      await inspBtn.waitFor({ timeout: 20_000 });
      await inspBtn.click();
      await page.waitForTimeout(800);
      await frame(page, page.locator('form:has(input[type=date])'));
      await shot(page, 'inspection-form');
    });

    // Export area on hive detail page. Loaded afresh: Escape does not close the inline
    // inspection form, and the buttons only need to be seen, not pressed.
    await goto(page, page.url());
    const exportBtn = page.locator('button').filter({ hasText: /^export/i });
    await soft('hive-detail-export-area', async () => {
      await exportBtn.first().waitFor({ timeout: 20_000 });
      await frame(page, exportBtn);
      await shot(page, 'hive-detail-export-area');
    });
  }
}

// ── Map of moves ──────────────────────────────────────────────────────────────

await soft('moves-overview', async () => {
  await goto(page, `${BASE}/en/dashboard/moves`);
  await page.waitForTimeout(2_500); // the map tiles
  await shot(page, 'moves-overview');
});

// ── The beekeeper's year ──────────────────────────────────────────────────────

await soft('beekeeping-year', async () => {
  await goto(page, `${BASE}/en/dashboard/calendar`);
  await page.getByTestId('calendar-today').waitFor({ timeout: 15_000 });
  await page.waitForTimeout(1_000); // the list scrolls itself to today
  await shot(page, 'beekeeping-year');
});

// ── The questionnaire about the year ─────────────────────────────────────────
//
// Public, no account -- that is the point of it -- so it needs no sign-in here. Two pictures,
// because the page has two states worth showing: where you say where your bees are, and the year
// as it then asks about it. The second needs a postal code to be looked up over the network, so
// it is best effort on its own: a geocoder that is slow today must not cost the first picture.

await soft('year-feedback', async () => {
  await goto(page, `${BASE}/en/year-feedback`);
  await page.getByRole('button', { name: 'Show me my year' }).waitFor({ timeout: 15_000 });
  await shot(page, 'year-feedback');
});

await soft('year-feedback-rating', async () => {
  await goto(page, `${BASE}/en/year-feedback`);
  await page.getByLabel('Postal code').fill('20095');
  await page.getByRole('button', { name: 'Show me my year' }).click();
  // The dates are shifted to that place before they are shown, which means a lookup over the
  // network; the counter at the foot only exists once the entries are there.
  await page.getByText(/of \d+ rated$/).waitFor({ timeout: 30_000 });
  await shot(page, 'year-feedback-rating');
});

// ── Stats ─────────────────────────────────────────────────────────────────────

await goto(page, `${BASE}/en/dashboard/stats`);
await page.waitForTimeout(1_000);
await shot(page, 'hive-stats-overview');

// ── QR Batches ────────────────────────────────────────────────────────────────

await goto(page, `${BASE}/en/dashboard/qr-batches`);
await shot(page, 'qr-batches-list');

const batchLink = page.locator('a[href*="/qr-batches/"]').first();
if (await batchLink.count() > 0) {
  await batchLink.click();
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(800);
  await shot(page, 'qr-batch-detail');
}

// ── Custom field definitions ──────────────────────────────────────────────────

await goto(page, `${BASE}/en/dashboard/field-definitions`);
await shot(page, 'custom-fields-list');

const newFieldBtn = page.locator('button').filter({ hasText: /new field/i }).first();
if (await newFieldBtn.count() > 0) {
  await newFieldBtn.click();
  await page.waitForTimeout(600);
  await shot(page, 'custom-field-create');
  await page.keyboard.press('Escape');
}

// ── Subscription ──────────────────────────────────────────────────────────────

// The demo account is a supporter, so this shows the "you have it" state rather than the
// offer. That is the honest picture for a help page: what somebody sees once it is running.
await goto(page, `${BASE}/en/dashboard/subscription`);
await page.waitForTimeout(1_000);
await shot(page, 'subscription');

// ── Community / members ───────────────────────────────────────────────────────

await goto(page, `${BASE}/en/dashboard/members`);
await page.waitForTimeout(1_000);
await shot(page, 'community-stats');

// ── Hornet tracker ────────────────────────────────────────────────────────────

await goto(page, `${BASE}/en/hornets`);
await shot(page, 'hornet-tracker-landing');

await goto(page, `${BASE}/en/hornets/report`);
await shot(page, 'hornet-report-form');

await goto(page, `${BASE}/en/hornets/community`);
await shot(page, 'hornet-community-sightings');

await goto(page, `${BASE}/en/hornets/traps`);
await shot(page, 'hornet-traps-page');

// ── Help pages (public, no auth needed) ──────────────────────────────────────

const helpPages = [
  ['help-index',         '/en/help'],
  ['help-hive-overview', '/en/help/hive-management'],
  ['help-qr-codes',      '/en/help/qr-codes'],
  ['help-inspections',   '/en/help/inspection-logging'],
  ['help-stats',         '/en/help/stats-export'],
  ['help-hornets',       '/en/help/hornet-tracker'],
  ['help-community',     '/en/help/community'],
];

for (const [name, urlPath] of helpPages) {
  await goto(page, `${BASE}${urlPath}`);
  await shot(page, name);
}

await soft('release-notes', async () => {
  await goto(page, `${BASE}/en/release-notes`);
  await shot(page, 'release-notes');
});

await browser.close();
console.log('\nAll web screenshots saved to', OUT);
