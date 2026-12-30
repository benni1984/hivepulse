// Takes one picture, but only once the page has finished loading. A panel fetches its data after
// the navigation has already settled, so a fixed pause photographed its spinner (#697).
export const SPINNERS = '.spinner, .dash-panel-spinner';

/**
 * Writes the element behind `selector` (or the viewport) to `file`. An element that does not show up
 * or a spinner that never goes away means no picture at all: the one already on disk is better than
 * a picture of a spinner, or of the whole page under the name of one panel (#839).
 */
export async function capture(page, name, file, { selector, drawn, timeout = 30_000 } = {}) {
  let target = page;
  let kind = '';
  if (selector) {
    const element = page.locator(selector).first();
    try {
      await element.waitFor({ state: 'visible', timeout });
      target = element;
      kind = ' (element)';
    } catch {
      console.warn('! skipped', name, '-', selector, 'did not show up after', timeout, 'ms');
      return false;
    }
  }
  try {
    await target.locator(SPINNERS).first().waitFor({ state: 'detached', timeout });
  } catch {
    console.warn('! skipped', name, '- still loading after', timeout, 'ms');
    return false;
  }
  // A chart is drawn after the data and its library have arrived, with no spinner to wait for, and
  // then grows into place. Before that its box is an empty strip (#857).
  if (drawn) {
    try {
      await page.locator(drawn).first().waitFor({ state: 'visible', timeout });
    } catch {
      console.warn('! skipped', name, '-', drawn, 'was not drawn after', timeout, 'ms');
      return false;
    }
    await page.waitForTimeout(1_500);
  }
  await target.screenshot({ path: file });
  console.log('✓', name + kind);
  return true;
}
