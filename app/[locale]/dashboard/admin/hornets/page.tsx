'use client';

/**
 * The hornet photos somebody reported (#833). Three reports hide a photo until somebody decides
 * here. Saying whether it is an Asian hornet puts it back; "hide" is the answer for a photo that
 * should not be shown at all.
 */

import { useState } from 'react';
import { useLocale, useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import DashboardShell from '@/components/DashboardShell';
import { useDashboardReady } from '@/hooks/useDashboardAuth';
import {
  adminGetReportedSightings, adminSetSightingStatus, adminHideSighting,
  type AdminHornetSighting, type Paginated,
} from '@/lib/api';
import { useLoad } from '@/hooks/useLoad';

type Tab = 'all' | 'hidden';

export default function AdminHornetPhotosPage() {
  const t = useTranslations('dash.admin.hornetPhotos');
  useDocumentTitle(t('title'));
  const locale = useLocale();
  const ready = useDashboardReady();

  const [tab, setTab] = useState<Tab>('all');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Paginated<AdminHornetSighting> | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<'loadFailed' | 'decideFailed' | null>(null);
  // Raised after a decision, to fetch the same list again.
  const [version, setVersion] = useState(0);

  const loading = useLoad(
    ready ? `${tab}:${page}:${version}` : null,
    () => adminGetReportedSightings({ hidden: tab === 'hidden', page }),
    result => { setData(result); setError(null); },
    () => setError('loadFailed'),
  );

  async function decide(id: string, action: () => Promise<void>) {
    setBusy(id);
    setError(null);
    try {
      await action();
      // The last card of a page can leave the list, so start again from the first.
      setPage(1);
      setVersion(v => v + 1);
    } catch {
      setError('decideFailed');
    } finally {
      setBusy(null);
    }
  }

  const rows = data?.items ?? [];

  return (
    <DashboardShell adminOnly>
      <h1 className="dash-page-title">{t('title')}</h1>
      <p>{t('intro')}</p>

      <div className="dash-admin-tabs">
        {(['all', 'hidden'] as const).map(name => (
          <button
            key={name}
            className={`dash-admin-tab${tab === name ? ' active' : ''}`}
            onClick={() => { setTab(name); setPage(1); }}
          >
            {t(name)}
          </button>
        ))}
      </div>

      {error && <p className="dash-empty" role="alert">{t(error)}</p>}
      {loading && <div className="spinner" />}
      {!loading && !error && rows.length === 0 && <p className="dash-empty">{t('empty')}</p>}

      {!loading && rows.length > 0 && (
        <div className="dash-admin-table-wrap">
          <table className="dash-admin-table">
            <thead>
              <tr>
                <th>{t('photo')}</th>
                <th>{t('details')}</th>
                <th>{t('reports')}</th>
                <th>{t('state')}</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map(s => (
                <tr key={s.id}>
                  <td>
                    <a href={s.photo_url} target="_blank" rel="noreferrer">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img src={s.photo_url} alt={t('photo')} width={120} height={90} style={{ objectFit: 'cover', borderRadius: 8 }} />
                    </a>
                  </td>
                  <td>
                    {s.description && <div>{s.description}</div>}
                    <div>
                      {s.reporter_name ? `${s.reporter_name} · ` : ''}
                      {new Date(s.created_at).toLocaleDateString(locale)}
                    </div>
                  </td>
                  <td>{s.report_count}</td>
                  <td>
                    <div>{s.hidden ? t('stateHidden') : t('stateVisible')}</div>
                    <div>{t(`status.${s.status}`)}</div>
                  </td>
                  <td>
                    <div className="dash-admin-actions">
                      <button className="dash-admin-btn" disabled={busy === s.id} onClick={() => decide(s.id, () => adminSetSightingStatus(s.id, 'confirmed'))}>
                        {t('confirm')}
                      </button>
                      <button className="dash-admin-btn" disabled={busy === s.id} onClick={() => decide(s.id, () => adminSetSightingStatus(s.id, 'rejected'))}>
                        {t('reject')}
                      </button>
                      {!s.hidden && (
                        <button className="dash-admin-btn dash-admin-btn-danger" disabled={busy === s.id} onClick={() => decide(s.id, () => adminHideSighting(s.id))}>
                          {t('hide')}
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {!loading && data && data.pages > 1 && (
        <div className="dash-admin-pagination">
          <button className="dash-admin-btn" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>←</button>
          <span>{page} / {data.pages}</span>
          <button className="dash-admin-btn" disabled={page >= data.pages} onClick={() => setPage(p => p + 1)}>→</button>
        </div>
      )}
    </DashboardShell>
  );
}
