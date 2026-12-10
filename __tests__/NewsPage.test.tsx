import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';

let mockLocale = 'en';
vi.mock('next-intl', () => ({
  useTranslations: () => (key: string) => key,
  useLocale: () => mockLocale,
}));

const getPublicNews = vi.fn();
vi.mock('@/lib/api', () => ({ getPublicNews: () => getPublicNews() }));

import NewsPage from '@/app/[locale]/news/page';
import { NEWS, newsText } from '@/lib/news';

describe('NewsPage', () => {
  beforeEach(() => {
    mockLocale = 'en';
    getPublicNews.mockReset().mockResolvedValue([]);
  });

  it('shows an entry from the editor above the built-in ones', async () => {
    const text = Object.fromEntries(['en', 'de', 'fr', 'es', 'pl'].map(l => [l, { title: `Fresh ${l}`, body: 'B' }]));
    getPublicNews.mockResolvedValue([{ id: 'n1', date: '2099-01-01', tag: 'fix', text }]);
    const { container } = render(<NewsPage />);
    expect(await screen.findByText('Fresh en')).toBeTruthy();
    expect(container.querySelector('.news-card h3')?.textContent).toBe('Fresh en');
    expect(container.querySelectorAll('.news-card').length).toBe(NEWS.length + 1);
  });

  it('keeps the built-in entries when the API cannot be reached', () => {
    getPublicNews.mockRejectedValue(new Error('offline'));
    const { container } = render(<NewsPage />);
    expect(container.querySelectorAll('.news-card').length).toBe(NEWS.length);
  });

  it('renders the hero tag and title', () => {
    render(<NewsPage />);
    expect(screen.getByText('tag')).toBeTruthy();
    expect(screen.getByText('title')).toBeTruthy();
  });

  it('renders one card per news entry', () => {
    const { container } = render(<NewsPage />);
    expect(container.querySelectorAll('.news-card').length).toBe(NEWS.length);
  });

  it('renders English headlines on the English site', () => {
    render(<NewsPage />);
    expect(screen.getByText('Words Instead of Numbers When You Inspect')).toBeTruthy();
    expect(screen.getByText('Members Page Loads Instantly Again')).toBeTruthy();
    expect(screen.getByText('Apiary Locations Now Shown at City Level, Not Exact GPS')).toBeTruthy();
  });

  it('renders German headlines and dates on the German site', () => {
    mockLocale = 'de';
    const { container } = render(<NewsPage />);
    expect(screen.getByText('Worte statt Zahlen bei der Durchsicht')).toBeTruthy();
    expect(screen.queryByText('Words Instead of Numbers When You Inspect')).toBeNull();
    // Derived from the newest entry, so adding news does not break this test. It still
    // proves the German spelling is used: English would render "Oct 2026", not "Okt. 2026".
    const germanMonth = new Intl.DateTimeFormat('de', {
      month: 'short',
      year: 'numeric',
      timeZone: 'UTC',
    }).format(new Date(NEWS[0].date));
    expect(container.querySelector('.news-date .month')?.textContent).toBe(germanMonth);
  });

  it('labels tags through translations', () => {
    render(<NewsPage />);
    expect(screen.getAllByText('tags.feature').length).toBeGreaterThan(0);
  });
});

describe('news entries', () => {
  it('have a non-empty title and body in every locale', () => {
    for (const entry of NEWS) {
      for (const locale of ['en', 'de', 'fr', 'es', 'pl'] as const) {
        expect(entry.text[locale].title.trim(), `${entry.date} ${locale}`).not.toBe('');
        expect(entry.text[locale].body.trim(), `${entry.date} ${locale}`).not.toBe('');
      }
    }
  });

  it('are sorted newest first with ISO dates', () => {
    const dates = NEWS.map(e => e.date);
    dates.forEach(d => expect(d).toMatch(/^\d{4}-\d{2}-\d{2}$/));
    expect([...dates].sort().reverse()).toEqual(dates);
  });

  it('fall back to English for an unknown locale', () => {
    expect(newsText(NEWS[0], 'it')).toBe(NEWS[0].text.en);
  });
});
