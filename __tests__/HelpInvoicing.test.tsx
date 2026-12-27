import { render } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import React from 'react';
import { NextIntlClientProvider } from 'next-intl';

import { HELP_TOPICS } from '@/lib/helpTopics';
import en from '@/messages/en.json';
import de from '@/messages/de.json';
import fr from '@/messages/fr.json';
import es from '@/messages/es.json';
import pl from '@/messages/pl.json';

vi.mock('next-intl/server', () => ({
  getTranslations: async () => (key: string) => key,
}));
import HelpTopicPage from '@/app/[locale]/help/[slug]/page';

vi.mock('@/i18n/navigation', () => ({
  Link: ({ href, children }: { href: string; children: React.ReactNode }) => <a href={href}>{children}</a>,
}));

// The invoicing help page (#567). The area is web-only on purpose, so the topic must say so in the
// help index, and the page must keep the two promises the public announcement made: HivePulse
// makes the file but does not send it, and an issued invoice is corrected by a credit note.
const LOCALES = ['en', 'de', 'fr', 'es', 'pl'] as const;
const MESSAGES = { en, de, fr, es, pl } as const;

async function render_(locale: string) {
  const jsx = await HelpTopicPage({ params: Promise.resolve({ locale, slug: 'invoicing' }) });
  const { container } = render(<NextIntlClientProvider locale={locale}>{jsx}</NextIntlClientProvider>);
  const headings = [...container.querySelectorAll('.help-section-title')].map(h => h.textContent ?? '');
  const text = container.textContent ?? '';
  const steps = container.querySelectorAll('.help-step-num').length;
  container.remove();
  return { headings, text, steps };
}

describe('help page: invoices for French sales', () => {
  it('is a web-only help topic', () => {
    const topic = HELP_TOPICS.find(t => t.slug === 'invoicing');
    expect(topic).toBeTruthy();
    expect(topic?.platforms).toEqual(['web']);
  });

  it('has a title and a description in every language', () => {
    for (const locale of LOCALES) {
      const topics = MESSAGES[locale].helpIndex.topics as Record<string, { title: string; desc: string }>;
      expect(topics.invoicing?.title, `${locale} title`).toBeTruthy();
      expect(topics.invoicing?.desc, `${locale} desc`).toBeTruthy();
    }
  });

  it('has the same sections and steps in every language, translated rather than copied', async () => {
    const pages: Record<string, Awaited<ReturnType<typeof render_>>> = {};
    for (const locale of LOCALES) pages[locale] = await render_(locale);

    expect(pages.en.headings.length).toBeGreaterThan(3);
    for (const locale of LOCALES) {
      expect(pages[locale].headings.length, `${locale} sections`).toBe(pages.en.headings.length);
      expect(pages[locale].steps, `${locale} steps`).toBe(pages.en.steps);
    }
    for (const locale of ['de', 'fr', 'es', 'pl']) {
      expect(pages[locale].headings, `${locale} is a copy of the English page`).not.toEqual(pages.en.headings);
    }
  });

  it('names Factur-X and the credit note numbering in every language', async () => {
    for (const locale of LOCALES) {
      const { text } = await render_(locale);
      expect(text, `${locale} Factur-X`).toContain('Factur-X');
      expect(text, `${locale} credit note number`).toContain('AV-');
      expect(text, `${locale} invoice number`).toContain('FA-2026-0001');
    }
  });

  it('uses the labels the website shows for the menu entry and the guide', async () => {
    const expected: Record<string, [string, string]> = {
      en: ['Invoices', 'E-invoicing'],
      de: ['Rechnungen', 'E-Rechnung'],
      fr: ['Factures', 'Facture électronique'],
      es: ['Facturas', 'Factura electrónica'],
      pl: ['Faktury', 'E-faktura'],
    };
    for (const locale of LOCALES) {
      const { text } = await render_(locale);
      for (const label of expected[locale]) expect(text, `${locale}: ${label}`).toContain(label);
    }
  });
});
