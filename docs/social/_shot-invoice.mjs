/** Shoots the French "Nouvelle facture" form on staging for the phone mockup in _flyer.py.
 *  The form is only filled in, never submitted: nothing is written to the account. */
import { chromium } from '../../node_modules/playwright/index.mjs';
const BASE = 'https://apiscan-staging.vercel.app';
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, locale: 'fr-FR' });
const p = await ctx.newPage();
await p.goto(`${BASE}/fr/dashboard/login`); await p.waitForLoadState('networkidle');
const t = p.getByTestId('email-signin-toggle');
await t.or(p.locator('input[type=email]')).first().waitFor({ timeout: 20000 });
if (await t.isVisible()) await t.click();
await p.fill('input[type=email]', process.env.HP_USER);
await p.fill('input[type=password]', process.env.HP_PASS);
await Promise.all([p.waitForURL('**/dashboard', { timeout: 25000 }), p.click('button[type=submit]')]);
await p.goto(`${BASE}/fr/dashboard/invoices/new`); await p.waitForLoadState('networkidle'); await p.waitForTimeout(2500);

await p.fill('#in-name', 'Épicerie du Marché');
await p.fill('#in-address', '12 rue des Tilleuls');
await p.fill('#in-zip', '74000');
await p.fill('#in-city', 'Annecy');
await p.fill('#ln-name-0', 'Miel de printemps');
await p.fill('#ln-desc-0', 'pot de 500 g');
await p.fill('#ln-qty-0', '24');
await p.fill('#ln-unit-0', 'pot');
await p.selectOption('#ln-vat-0', { index: 0 });
await p.fill('#ln-ht-0', '6.50');
await p.locator('#ln-ht-0').blur();
await p.waitForTimeout(900);
if (!(await p.inputValue('#ln-ttc-0'))) { await p.fill('#ln-ttc-0', '6.86'); await p.locator('#ln-ttc-0').blur(); }
await p.waitForTimeout(1200);

await p.evaluate(() => {
  let e = document.querySelector('#ln-name-0');
  while (e && e.offsetHeight < 380) e = e.parentElement;
  e.id = 'shotme';
  // Cut inside the last field, the way a phone screen cuts off: keeps the mockup's proportions.
  e.style.maxHeight = '508px';
  e.style.overflow = 'hidden';
});
await p.locator('#shotme').screenshot({ path: 'docs/social/_shot-invoice.png' });
console.log('ok');
await b.close();
