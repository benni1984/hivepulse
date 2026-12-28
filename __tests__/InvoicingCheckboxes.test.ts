import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';

// #798: the text-field style of `.dash-form-group input` also hit checkboxes, which stretched
// them over the whole form and pushed their label onto the next line. jsdom does no layout, so
// this holds the two things the layout depends on: the selector and the label class.

const read = (path: string) => readFileSync(resolve(process.cwd(), path), 'utf8');

describe('checkboxes in dashboard forms', () => {
  const css = read('web/style.css');
  const textFieldRule = /^(\.dash-form-group input[^{]*?)\s*\{\s*width: 100%/m.exec(css)?.[1] ?? '';

  const inGroup = (type: string) => {
    document.body.innerHTML = `<div class="dash-form-group"><input type="${type}"></div>`;
    return document.querySelector('input')!;
  };

  it.each(['checkbox', 'radio'])('does not stretch a %s like a text field', type => {
    expect(textFieldRule).not.toBe('');
    expect(inGroup(type).matches(textFieldRule)).toBe(false);
  });

  it.each(['text', 'email', 'number', 'date'])('still styles a %s field', type => {
    expect(inGroup(type).matches(textFieldRule)).toBe(true);
  });

  it('keeps an inline checkbox label on one line inside a form group', () => {
    // `.dash-form-group label` is display: block and outranks a lone `.dash-inline-checkbox`.
    expect(css).toMatch(/\.dash-form-group label\.dash-inline-checkbox \{[^}]*display: flex/);
  });

  it.each(['customers', 'new', 'company'])('uses the inline class on the %s page', page => {
    const source = read(`app/[locale]/dashboard/invoices/${page}/page.tsx`);
    const all = source.match(/<label[^>]*><input type="checkbox"/g) ?? [];
    expect(all.length).toBeGreaterThan(0);
    for (const label of all) expect(label).toContain('className="dash-inline-checkbox"');
  });
});
