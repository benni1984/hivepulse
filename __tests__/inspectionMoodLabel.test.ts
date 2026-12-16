import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'fs';
import { join } from 'path';

const read = (p: string) => readFileSync(join(process.cwd(), p), 'utf8');

describe('inspection mood and capture scripts (#728)', () => {
  it('no capture script falls back to the production alias', () => {
    const scripts = readdirSync(join(process.cwd(), 'scripts')).filter(f => f.endsWith('.mjs'));

    expect(scripts.filter(f => read(`scripts/${f}`).includes('apiscan-two'))).toEqual([]);
  });
});
