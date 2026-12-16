// Takes one picture, but only once the page has finished loading. A panel fetches its data after
// the navigation has already settled, so a fixed pause photographed its spinner (#697).
export const SPINNERS = '.spinner, .dash-panel-spinner';

/**
 * Writes the element behind `selector` (or the viewport) to `file`. A spinner that never goes away
 * means no picture at all: the one already on disk is better than a picture of a spinner.
 */
export async function capture(page, name, file, { selector, timeout = 30_000 } = {}) {
  let target = page;
  let kind = '';
  if (selector) {
    const element = page.locator(selector).first();
    try {
      await element.waitFor({ state: 'visible', timeout: 5_000 });
      target = element;
      kind = ' (element)';
    } catch {
      kind = ' (fallback)';
    }
  }
  try {
    await target.locator(SPINNERS).first().waitFor({ state: 'detached', timeout });
  } catch {
    console.warn('! skipped', name, '- still loading after', timeout, 'ms');
    return false;
  }
  await target.screenshot({ path: file });
  console.log('✓', name + kind);
  return true;
}
