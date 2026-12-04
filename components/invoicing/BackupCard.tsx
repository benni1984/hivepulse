'use client';
import { useRef, useState } from 'react';
import { useTranslations } from 'next-intl';
import { downloadInvoicingBackup, importInvoicingBackup } from '@/lib/api';
import { saveBlob } from '@/lib/invoicing';

/**
 * Everything the module holds as one ZIP, and the way back. The backup is what keeps invoices
 * safe: HivePulse is not a certified archive, and they go with the account.
 */
export default function BackupCard({ years, onRestored }: { years: number[]; onRestored: () => void }) {
  const t = useTranslations('dash.invoicing');
  const [year, setYear] = useState('');
  const [overwrite, setOverwrite] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const file = useRef<HTMLInputElement>(null);

  async function download() {
    setBusy(true); setMessage(null);
    try {
      saveBlob(await downloadInvoicingBackup(year ? Number(year) : undefined), `hivepulse-invoices-${year || 'all'}.zip`);
    } catch (err) {
      setMessage({ type: 'err', text: err instanceof Error ? err.message : t('errorGeneric') });
    } finally { setBusy(false); }
  }

  async function restore(e: React.FormEvent) {
    e.preventDefault();
    const f = file.current?.files?.[0];
    if (!f) return;
    setBusy(true); setMessage(null);
    try {
      const r = await importInvoicingBackup(f, overwrite);
      setMessage({ type: 'ok', text: t('restoreDone', { invoices: r.invoices, skipped: r.skipped, customers: r.customers, products: r.products }) });
      if (file.current) file.current.value = '';
      onRestored();
    } catch (err) {
      setMessage({ type: 'err', text: err instanceof Error ? err.message : t('errorGeneric') });
    } finally { setBusy(false); }
  }

  return (
    <div className="dash-profile-card" style={{ marginTop: 20 }}>
      <h2 className="dash-section-title">{t('backupTitle')}</h2>
      <p>{t('backupHelp')}</p>
      {message && <div className={message.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>{message.text}</div>}
      <div className="inv-actions">
        <select aria-label={t('backupYear')} value={year} onChange={e => setYear(e.target.value)} style={{ width: 'auto' }}>
          <option value="">{t('backupAllYears')}</option>
          {years.map(y => <option key={y} value={y}>{y}</option>)}
        </select>
        <button className="dash-cancel-btn" type="button" onClick={download} disabled={busy}>{t('backupDownload')}</button>
      </div>
      <h3 style={{ marginTop: 20 }}>{t('restoreTitle')}</h3>
      <p><small>{t('restoreHelp')}</small></p>
      <form onSubmit={restore}>
        <input ref={file} type="file" accept=".zip,application/zip" required aria-label={t('restoreTitle')} />
        <label style={{ display: 'block', margin: '10px 0' }}>
          <input type="checkbox" checked={overwrite} onChange={e => setOverwrite(e.target.checked)} /> {t('restoreOverwrite')}
        </label>
        <button className="dash-cancel-btn" type="submit" disabled={busy}>{busy ? '…' : t('restoreButton')}</button>
      </form>
    </div>
  );
}
