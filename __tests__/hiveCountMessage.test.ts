import { describe, it, expect } from 'vitest';
import { createTranslator } from 'next-intl';
import { readFileSync } from 'node:fs';
import en from '@/messages/en.json';
import de from '@/messages/de.json';
import fr from '@/messages/fr.json';
import es from '@/messages/es.json';
import pl from '@/messages/pl.json';

const say = (locale: string, messages: typeof en, count: number) =>
  createTranslator({ locale, messages, namespace: 'dash' })('apiaries.hiveCount', { count });

describe('the hive count of an apiary (#710)', () => {
  it('has a singular for one hive', () => {
    expect(say('en', en, 1)).toBe('1 hive');
    expect(say('en', en, 2)).toBe('2 hives');
    expect(say('de', de as typeof en, 1)).toBe('1 Volk');
    expect(say('de', de as typeof en, 0)).toBe('0 Völker');
    expect(say('fr', fr as typeof en, 1)).toBe('1 ruche');
    expect(say('es', es as typeof en, 1)).toBe('1 colmena');
    expect(say('pl', pl as typeof en, 1)).toBe('1 rodz.');
  });

  it('is what the dashboard list shows', () => {
    const page = readFileSync('app/[locale]/dashboard/page.tsx', 'utf8');
    expect(page).toContain("t('apiaries.hiveCount', { count: a.hive_count })");
  });
});
