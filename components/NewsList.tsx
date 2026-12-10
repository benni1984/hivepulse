'use client';

/**
 * The cards of the news page.
 *
 * Two sources: what an admin wrote in the editor (the API, no deployment needed) and the older
 * entries in `lib/news.ts`. The second are there at once; the first join them when the API has
 * answered. An API that cannot be reached costs the new entries, not the page.
 */

import { useEffect, useState } from 'react';
import { useLocale, useTranslations } from 'next-intl';
import { NEWS, newsText, type NewsEntry } from '@/lib/news';
import { getPublicNews, type RemoteNewsEntry } from '@/lib/api';

export default function NewsList() {
  const t = useTranslations('news');
  const locale = useLocale();
  const [remote, setRemote] = useState<RemoteNewsEntry[]>([]);

  useEffect(() => {
    let alive = true;
    getPublicNews()
      .then(entries => { if (alive && Array.isArray(entries)) setRemote(entries); })
      .catch(() => {});
    return () => { alive = false; };
  }, []);

  const monthYear = new Intl.DateTimeFormat(locale, { month: 'short', year: 'numeric', timeZone: 'UTC' });
  // A stable sort: on the same day, an entry from the editor comes before a built-in one.
  const entries: (NewsEntry & { id?: string })[] = [...remote, ...NEWS].sort((a, b) => b.date.localeCompare(a.date));

  return (
    <div className="news-list">
      {entries.map(entry => {
        const { title, body } = newsText(entry, locale);
        const date = new Date(`${entry.date}T00:00:00Z`);
        return (
          // No scroll animation on a card that arrives later: the animation library has already
          // looked at the page by then and would leave it invisible.
          <article key={entry.id ?? `${entry.date}-${entry.text.en.title}`} className="news-card" data-aos={entry.id ? undefined : 'fade-up'}>
            <div className="news-date">
              <div className="day">{String(date.getUTCDate()).padStart(2, '0')}</div>
              <div className="month">{monthYear.format(date)}</div>
            </div>
            <div className="news-body">
              <span className="news-tag">{t(`tags.${entry.tag}`)}</span>
              <h3>{title}</h3>
              <p>{body}</p>
            </div>
          </article>
        );
      })}
    </div>
  );
}
