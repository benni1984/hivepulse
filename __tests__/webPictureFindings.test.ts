import { readFileSync } from 'node:fs';
import { describe, it, expect } from 'vitest';
import { moodPct } from '@/lib/mood';

const css = readFileSync('web/style.css', 'utf8');
const script = readFileSync('scripts/web-screenshots.mjs', 'utf8');

describe('what the help pictures showed', () => {
  it('mood shares add up to 100 (#725)', () => {
    for (const [calm, nervous, aggressive] of [[2, 3, 3], [8, 16, 7], [1, 1, 1], [0, 1, 7]]) {
      const m = moodPct({ calm, nervous, aggressive })!;
      expect(m.calmPct + m.nervousPct + m.aggressivePct).toBe(100);
    }
    expect(moodPct({ calm: 8, nervous: 16, aggressive: 7 })).toMatchObject({
      calmPct: 26, nervousPct: 52, aggressivePct: 22,
    });
  });

  it('keeps a summary row on one line and in the app colours (#723)', () => {
    expect(css).toMatch(/\.dash-home-list \.dash-card-meta \{[^}]*display: inline/);
    expect(css).toMatch(/\.dash-home-list a \{[^}]*color: var\(--green\)/);
    expect(css).toMatch(/\.dash-home > \.dash-card-meta \{[^}]*margin/);
  });

  it('frames the apiary form and closes the inspection form before the export picture (#722)', () => {
    const create = script.slice(script.indexOf('// New apiary dialog'), script.indexOf("shot(page, 'apiary-create-form')"));
    expect(create).toContain('box.scrollTop = 0');
    expect(script).toContain("waitForURL('**/hive/**'");
    const exportArea = script.slice(
      script.indexOf('// Export area'), script.indexOf("shot(page, 'hive-detail-export-area')"));
    expect(exportArea).toContain('goto(page, page.url())');
    expect(exportArea).not.toContain('.click()');
  });
});
