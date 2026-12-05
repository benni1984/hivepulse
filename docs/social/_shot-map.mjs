/** Shoots one of the app's maps for the phone mockup in _flyer.py.
 *
 *   node docs/social/_shot-map.mjs hornets      -> _shot-map-hornets.png      (public page)
 *   node docs/social/_shot-map.mjs community    -> _shot-map-community.png    (public page)
 *   node docs/social/_shot-map.mjs moves        -> _shot-map-moves.png        (needs HP_USER/HP_PASS)
 *
 * Staging, because production has almost no public data yet. Nothing is ever written: the
 * pages are only read, and the moves map only needs a login.
 */
import { chromium } from '../../node_modules/playwright/index.mjs';
const BASE = 'https://apiscan-staging.vercel.app';
const variant = process.argv[2] || 'hornets';
const PATHS = { hornets: '/fr/hornets/map', community: '/fr/map', moves: '/fr/dashboard/moves' };
if (!PATHS[variant]) { console.error('unknown variant', variant); process.exit(1); }

const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 1000 }, deviceScaleFactor: 3, locale: 'fr-FR' });
const p = await ctx.newPage();

if (variant === 'moves') {
  await p.goto(`${BASE}/fr/dashboard/login`); await p.waitForLoadState('networkidle');
  const t = p.getByTestId('email-signin-toggle');
  await t.or(p.locator('input[type=email]')).first().waitFor({ timeout: 20000 });
  if (await t.isVisible()) await t.click();
  await p.fill('input[type=email]', process.env.HP_USER);
  await p.fill('input[type=password]', process.env.HP_PASS);
  await Promise.all([p.waitForURL('**/dashboard', { timeout: 25000 }), p.click('button[type=submit]')]);
}

await p.goto(BASE + PATHS[variant], { waitUntil: 'networkidle' });
await p.waitForTimeout(6000);
// The mockup is a phone: give the map the screen's proportions and let Leaflet refill the tiles.
await p.evaluate(() => {
  const c = document.querySelector('.leaflet-container');
  c.style.height = Math.round(c.getBoundingClientRect().width * 1.70) + 'px';
  c.id = 'shotme';
  window.dispatchEvent(new Event('resize'));
});
await p.waitForTimeout(5000);
await p.locator('#shotme').screenshot({ path: `docs/social/_shot-map-${variant}.png` });
console.log('ok', variant);
await b.close();
