'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { Link } from '@/i18n/navigation';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';
import BackupCard from '@/components/invoicing/BackupCard';
import { getInvoicingCompany, getInvoicingInvoices, getInvoicingStatus, type InvoicingSummary } from '@/lib/api';

export default function InvoicesPage() {
  const t = useTranslations('dash.invoicing');
  useDocumentTitle(t('title'));
  const [rows, setRows] = useState<InvoicingSummary[] | null>(null);
  const [complete, setComplete] = useState(true);

  const load = () => {
    getInvoicingStatus().then(on => {
      if (!on) return;
      getInvoicingInvoices().then(setRows).catch(() => setRows([]));
      getInvoicingCompany().then(c => setComplete(c.complete)).catch(() => {});
    });
  };
  useEffect(load, []);
  const years = Array.from(new Set((rows ?? []).map(r => r.year))).sort((a, b) => b - a);

  return (
    <InvoicingFrame notice>
      {!complete && (
        <div className="dash-error-banner">
          {t('companyIncomplete')} <Link href="/dashboard/invoices/company">{t('tabCompany')}</Link>
        </div>
      )}
      <div className="inv-actions">
        <Link href="/dashboard/invoices/new" className="dash-new-btn">{t('newInvoice')}</Link>
      </div>
      {rows === null && <div className="spinner" />}
      {rows && rows.length === 0 && <p className="dash-empty">{t('empty')}</p>}
      {rows && rows.length > 0 && (
        <div className="dash-profile-card">
          <table className="dash-table">
            <thead>
              <tr>
                <th>{t('number')}</th><th>{t('date')}</th><th>{t('customer')}</th>
                <th style={{ textAlign: 'right' }}>{t('totalTtc')}</th><th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map(r => (
                <tr key={r.id}>
                  <td>{r.number}{r.kind === 'credit' && <> · {t('kindCredit')}</>}</td>
                  <td>{r.issue_date}</td>
                  <td>{r.customer_name}</td>
                  <td style={{ textAlign: 'right' }}>{r.total_ttc} €</td>
                  <td><Link className="dash-row-btn" href={`/dashboard/invoices/${r.id}`}>{t('open')}</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {rows && <BackupCard years={years} onRestored={load} />}
    </InvoicingFrame>
  );
}
