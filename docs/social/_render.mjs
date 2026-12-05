import { chromium } from '../../node_modules/playwright/index.mjs';
import { fileURLToPath, pathToFileURL } from 'url';
import path from 'path';
const dir = path.dirname(fileURLToPath(import.meta.url));
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 2 });
for (const n of ['offline', 'registre']) {
  await p.goto(pathToFileURL(path.join(dir, `${n}.html`)).href);
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(800);
  await p.screenshot({ path: path.join(dir, `fb-${n}.png`) });
}
await b.close();
