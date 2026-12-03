'use client';
import { use, useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { Link, useRouter } from '@/i18n/navigation';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';
import {
  createInvoicingCredit, downloadInvoicingFile, getInvoicingInvoice, getInvoicingStatus, type InvoicingInvoice,
} from '@/lib/api';

function save(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = name; a.click();
  URL.revokeObjectURL(url);
}

export default function InvoicePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useTranslations('dash.invoicing');
  const router = useRouter();
  const [inv, setInv] = useState<InvoicingInvoice | null>(null);
  const pageTitle = inv ? `${inv.kind === 'credit' ? t('kindCredit') : t('kindInvoice')} ${inv.number}` : t('title');
  useDocumentTitle(pageTitle);
  const [error, setError] = useState<string | null>(null);
  const [picks, setPicks] = useState<Record<string, string>>({});
  const [reason, setReason] = useState('');
  const [showCredit, setShowCredit] = useState(false);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);

  useEffect(() => {
    getInvoicingStatus().then(on => {
      if (!on) return;
      getInvoicingInvoice(id).then(setInv).catch(err => setError(err instanceof Error ? err.message : t('errorGeneric')));
    });
  }, [id, t]);

  const fail = (err: unknown) => setError(err instanceof Error ? err.message : t('errorGeneric'));

  async function download(kind: 'pdf' | 'xml') {
    if (!inv) return;
    try { save(await downloadInvoicingFile(inv.id, kind), `${inv.number}.${kind}`); } catch (err) { fail(err); }
  }

  // The PDF is shown right on the page, in the browser's own viewer.
  async function view() {
    if (!inv) return;
    if (pdfUrl) { URL.revokeObjectURL(pdfUrl); setPdfUrl(null); return; }
    try { setPdfUrl(URL.createObjectURL(await downloadInvoicingFile(inv.id, 'pdf'))); } catch (err) { fail(err); }
  }

  async function makeCredit(e: React.FormEvent) {
    e.preventDefault();
    if (!inv) return;
    setError(null);
    try {
      const lines = Object.entries(picks).filter(([, q]) => Number(q) > 0).map(([index, qty]) => ({ index: Number(index), qty }));
      const credit = await createInvoicingCredit(inv.id, { reason, lines });
      router.push(`/dashboard/invoices/${credit.id}`);
    } catch (err) { fail(err); }
  }

  const customer = (inv?.customer ?? {}) as Record<string, string>;
  const canCredit = inv?.kind === 'invoice' && Object.values(inv.creditable).some(q => Number(q) > 0);

  return (
    <InvoicingFrame title={pageTitle}>
      <Link href="/dashboard/invoices" className="dash-row-btn">{t('back')}</Link>
      {error && <div className="dash-error-banner" style={{ marginTop: 12 }}>{error}</div>}
      {!inv && !error && <div className="spinner" />}
      {inv && (
        <>
          <div className="dash-profile-card" style={{ marginTop: 12 }}>
            <p><strong>{customer.name}</strong><br />
              {[customer.address, [customer.zip, customer.city].filter(Boolean).join(' ')].filter(Boolean).join(', ')}</p>
            <p>{t('issueDate')}: {inv.issue_date}{inv.due_date ? ` · ${t('dueDate')}: ${inv.due_date}` : ''}</p>
            {inv.ref_number && <p>{t('refersTo')} {inv.ref_number}{inv.reason ? ` — ${t('reason')}: ${inv.reason}` : ''}</p>}
            <table className="dash-table">
              <thead><tr><th>{t('name')}</th><th>{t('qty')}</th><th>{t('priceHt')}</th><th>{t('vatRate')}</th><th style={{ textAlign: 'right' }}>{t('totalHt')}</th></tr></thead>
              <tbody>
                {inv.lines.map((l, i) => (
                  <tr key={i}><td>{l.name}</td><td>{l.qty} {l.unit}</td><td>{l.price}</td><td>{l.vat}</td><td style={{ textAlign: 'right' }}>{l.total}</td></tr>
                ))}
              </tbody>
            </table>
            <p style={{ textAlign: 'right' }}>
              {t('totalHt')}: {inv.total_ht} € · {t('totalVat')}: {inv.total_tva} € · <strong>{t('totalTtc')}: {inv.total_ttc} €</strong>
            </p>
          </div>
          <div className="inv-actions">
            <button className="dash-submit-btn" onClick={view}>{pdfUrl ? t('hidePdf') : t('viewPdf')}</button>
            <button className="dash-cancel-btn" onClick={() => download('pdf')}>{t('downloadPdf')}</button>
            <button className="dash-cancel-btn" onClick={() => download('xml')}>{t('downloadXml')}</button>
            {canCredit && !showCredit && (
              <button className="dash-cancel-btn" onClick={() => setShowCredit(true)}>{t('correctionTitle')}</button>
            )}
          </div>
          {pdfUrl && <iframe className="inv-pdf" src={pdfUrl} title={inv.number} />}
          <p><small>{t('einvoiceHint')}</small></p>

          {showCredit && canCredit && (
            <form className="dash-inline-form" onSubmit={makeCredit}>
              <h2>{t('correctionTitle')}</h2>
              {inv.lines.map((l, i) => Number(inv.creditable[String(i)]) > 0 && (
                <div className="dash-form-group" key={i}>
                  <label htmlFor={`cr-${i}`}>{l.name} ({inv.creditable[String(i)]} {t('creditLeft')})</label>
                  <input id={`cr-${i}`} inputMode="decimal" value={picks[i] ?? ''} onChange={e => setPicks({ ...picks, [i]: e.target.value })} />
                </div>
              ))}
              <div className="dash-form-group">
                <label htmlFor="cr-reason">{t('creditReason')}</label>
                <input id="cr-reason" required value={reason} onChange={e => setReason(e.target.value)} />
              </div>
              <div className="dash-form-actions">
                <button className="dash-submit-btn" type="submit">{t('creditCreate')}</button>
                <button className="dash-cancel-btn" type="button" onClick={() => setShowCredit(false)}>{t('cancel')}</button>
              </div>
            </form>
          )}

          {inv.credits.length > 0 && (
            <div className="dash-profile-card" style={{ marginTop: 12 }}>
              <h2>{t('creditsOf')}</h2>
              <ul>{inv.credits.map(c => (
                <li key={c.id}><Link href={`/dashboard/invoices/${c.id}`}>{c.number}</Link> — {c.total_ttc} €</li>
              ))}</ul>
            </div>
          )}
        </>
      )}
    </InvoicingFrame>
  );
}
