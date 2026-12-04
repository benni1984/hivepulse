'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { downloadInvoicingBackup, getInvoicingInvoices, getInvoicingStatus } from '@/lib/api';
import { saveBlob } from '@/lib/invoicing';

/**
 * In the danger zone of the profile: invoices go with the account, and the law makes the seller
 * keep them. So somebody who has any is told, and offered the backup, before the button that
 * deletes them. Nothing is shown to an account without invoices or where the module is off.
 */
export default function InvoiceDeleteWarning() {
  const t = useTranslations('dash.profile');
  const [count, setCount] = useState(0);
  const [error, setError] = useState(false);

  useEffect(() => {
    // A failure stays silent: the public delete page says the same in general terms.
    getInvoicingStatus()
      .then(on => (on ? getInvoicingInvoices() : []))
      .then(rows => setCount(rows.length))
      .catch(() => {});
  }, []);

  if (count === 0) return null;
  return (
    <div data-testid="delete-invoices-warning">
      <p className="dash-profile-danger-warning">{t('deleteInvoices', { count })}</p>
      {error && <p className="dash-profile-danger-warning">{t('errorGeneric')}</p>}
      <p>
        <button className="dash-admin-btn" type="button" onClick={async () => {
          setError(false);
          try { saveBlob(await downloadInvoicingBackup(), 'hivepulse-invoices-all.zip'); } catch { setError(true); }
        }}>
          {t('deleteInvoicesBtn')}
        </button>
      </p>
    </div>
  );
}
