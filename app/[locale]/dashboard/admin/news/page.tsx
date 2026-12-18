'use client';

/**
 * The news editor: write an entry in all five languages and publish it, without a deployment.
 *
 * A draft may be half written. Publishing needs a title and a text in every language, because a
 * missing one would not fail anywhere — a reader would just get an empty card. The tabs mark the
 * languages that are still incomplete, and the server refuses to publish as well.
 */

import { useCallback, useEffect, useState } from 'react';
import { useLocale, useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import DashboardShell from '@/components/DashboardShell';
import { useDashboardReady } from '@/hooks/useDashboardAuth';
import { adminDeleteNews, adminGetNews, adminSaveNews, type AdminNewsEntry } from '@/lib/api';
import { todayLocal } from '@/lib/dates';
import { newsText, type NewsLocale, type NewsTag, type NewsText } from '@/lib/news';

const LOCALES: NewsLocale[] = ['en', 'de', 'fr', 'es', 'pl'];
const LANGUAGE_NAMES: Record<NewsLocale, string> = {
  en: 'English', de: 'Deutsch', fr: 'Français', es: 'Español', pl: 'Polski',
};
const TAGS: NewsTag[] = ['feature', 'fix', 'design', 'release', 'privacy'];

interface Draft {
  id?: string;
  date: string;
  tag: NewsTag;
  text: Record<NewsLocale, NewsText>;
  published: boolean;
  important: boolean;
}

function emptyDraft(): Draft {
  const text = Object.fromEntries(LOCALES.map(l => [l, { title: '', body: '' }])) as Record<NewsLocale, NewsText>;
  return { date: todayLocal(), tag: 'feature', text, published: false, important: false };
}

const complete = (text: NewsText) => text.title.trim() !== '' && text.body.trim() !== '';

export default function AdminNewsPage() {
  const t = useTranslations('dash.admin.news');
  const tTags = useTranslations('news.tags');
  useDocumentTitle(t('title'));
  const locale = useLocale();
  const ready = useDashboardReady();

  const [entries, setEntries] = useState<AdminNewsEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [tab, setTab] = useState<NewsLocale>('de');
  const [busy, setBusy] = useState(false);
  // Our own messages are kept as keys: `t` is a new function on every render and must not
  // become a dependency of `load`. A server's message is a sentence already.
  const [message, setMessage] = useState<{ ok: boolean; key?: string; text?: string } | null>(null);

  const load = useCallback(() => {
    adminGetNews()
      .then(setEntries)
      .catch(() => setMessage({ ok: false, key: 'loadFailed' }))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (ready) load();
  }, [ready, load]);

  function setText(field: keyof NewsText, value: string) {
    setDraft(d => ({ ...d, text: { ...d.text, [tab]: { ...d.text[tab], [field]: value } } }));
  }

  function edit(entry: AdminNewsEntry) {
    setDraft({
      id: entry.id, date: entry.date, tag: entry.tag, published: entry.published, important: entry.important ?? false,
      text: { ...emptyDraft().text, ...entry.text },
    });
    setMessage(null);
    window.scrollTo?.({ top: 0, behavior: 'smooth' });
  }

  function startNew() {
    setDraft(emptyDraft());
    setMessage(null);
  }

  async function save(published: boolean) {
    const missing = LOCALES.filter(l => !complete(draft.text[l]));
    if (published && missing.length > 0) {
      setTab(missing[0]);
      setMessage({ ok: false, key: 'incomplete' });
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      const { id, ...input } = draft;
      const saved = await adminSaveNews({ ...input, published }, id);
      setDraft(d => ({ ...d, id: saved.id, published: saved.published }));
      setMessage({ ok: true, key: published ? 'publishedOk' : 'draftOk' });
      load();
    } catch (e) {
      setMessage({ ok: false, text: e instanceof Error ? e.message : undefined, key: 'saveFailed' });
    } finally {
      setBusy(false);
    }
  }

  async function remove(entry: AdminNewsEntry) {
    if (!window.confirm(t('confirmDelete'))) return;
    try {
      await adminDeleteNews(entry.id);
      if (draft.id === entry.id) startNew();
      load();
    } catch {
      setMessage({ ok: false, key: 'deleteFailed' });
    }
  }

  return (
    <DashboardShell adminOnly>
      <h1 className="dash-page-title">{t('title')}</h1>
      <p className="dash-year-prop-lead">{t('lead')}</p>

      <div className="dash-news-editor">
        <div className="dash-news-meta">
          <label>
            {t('date')}
            <input type="date" value={draft.date} onChange={e => setDraft({ ...draft, date: e.target.value })} />
          </label>
          <label>
            {t('tag')}
            <select value={draft.tag} onChange={e => setDraft({ ...draft, tag: e.target.value as NewsTag })}>
              {TAGS.map(tag => <option key={tag} value={tag}>{tTags(tag)}</option>)}
            </select>
          </label>
          <label>
            <input
              type="checkbox"
              checked={draft.important}
              onChange={e => setDraft({ ...draft, important: e.target.checked })}
            />{' '}
            {t('important')}
          </label>
        </div>

        <div className="dash-news-tabs" role="tablist">
          {LOCALES.map(l => (
            <button
              key={l}
              type="button"
              role="tab"
              aria-selected={tab === l}
              className={`dash-admin-preset-btn${tab === l ? ' active' : ''}`}
              onClick={() => setTab(l)}
            >
              {LANGUAGE_NAMES[l]} {complete(draft.text[l]) ? '✓' : '○'}
            </button>
          ))}
        </div>

        <label className="dash-news-field">
          {t('headline')}
          <input
            type="text"
            lang={tab}
            maxLength={200}
            value={draft.text[tab].title}
            onChange={e => setText('title', e.target.value)}
          />
        </label>
        <label className="dash-news-field">
          {t('body')}
          <textarea
            lang={tab}
            rows={12}
            maxLength={20000}
            value={draft.text[tab].body}
            onChange={e => setText('body', e.target.value)}
          />
        </label>

        {message && (
          <div className={message.ok ? 'dash-success-banner' : 'dash-error-banner'} role="status">
            {message.text || t(message.key as string)}
          </div>
        )}

        <div className="dash-news-actions">
          <button type="button" className="dash-admin-btn dash-admin-btn-primary" disabled={busy} onClick={() => save(true)}>
            {draft.published ? t('saveChanges') : t('publish')}
          </button>
          <button type="button" className="dash-admin-btn" disabled={busy} onClick={() => save(false)}>
            {draft.published ? t('unpublish') : t('saveDraft')}
          </button>
          {draft.id && (
            <button type="button" className="dash-admin-btn" disabled={busy} onClick={startNew}>{t('new')}</button>
          )}
        </div>
      </div>

      <h2 className="dash-section-title">{t('entries')}</h2>
      {loading && <div className="spinner" />}
      {!loading && entries.length === 0 && <p className="dash-empty">{t('empty')}</p>}
      <ul className="dash-news-list">
        {entries.map(entry => (
          <li key={entry.id} className="dash-news-row">
            <span className="dash-news-date">{entry.date}</span>
            <span className={`dash-badge ${entry.published ? 'dash-badge-public' : 'dash-badge-private'}`}>
              {entry.published ? t('published') : t('draft')}
            </span>
            <span className="dash-news-title">{newsText(entry, locale).title || entry.text.de?.title || t('untitled')}</span>
            <button type="button" className="dash-admin-btn" onClick={() => edit(entry)}>{t('edit')}</button>
            <button type="button" className="dash-admin-btn dash-admin-btn-danger" onClick={() => remove(entry)}>{t('delete')}</button>
          </li>
        ))}
      </ul>
    </DashboardShell>
  );
}
