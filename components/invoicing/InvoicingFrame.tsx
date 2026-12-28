'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { Link } from '@/i18n/navigation';
import { usePathname } from 'next/navigation';
import DashboardShell from '@/components/DashboardShell';
import { useDashboardReady } from '@/hooks/useDashboardAuth';
import { getInvoicingStatus } from '@/lib/api';

/**
 * The frame every invoicing page sits in: the dashboard shell, a title, the four tabs, and the
 * answer to "may this account use it at all". While invoicing is switched off on the server the
 * pages show a short notice instead of failing on every request.
 */
export default function InvoicingFrame({ children, title, tabs: showTabs = true, notice = false }: {
  children: React.ReactNode; title?: string;
  /** The four tabs; the guide has its own entry in the menu and leaves them out. */
  tabs?: boolean;
  /** The "check it yourself, no tax advice, made for France" note, on the pages that write and explain invoices. */
  notice?: boolean;
}) {
  const t = useTranslations('dash.invoicing');
  const ready = useDashboardReady();
  const pathname = usePathname() ?? '';
  const [enabled, setEnabled] = useState<boolean | null>(null);

  useEffect(() => {
    if (!ready) return;
    getInvoicingStatus().then(setEnabled);
  }, [ready]);

  const tabs: [string, string][] = [
    ['/dashboard/invoices', t('tabInvoices')],
    ['/dashboard/invoices/customers', t('tabCustomers')],
    ['/dashboard/invoices/products', t('tabProducts')],
    ['/dashboard/invoices/company', t('tabCompany')],
  ];
  // The invoice list is also the parent of "new" and of one invoice, so it is not matched by prefix.
  const active = (href: string) =>
    href === '/dashboard/invoices'
      ? /\/dashboard\/invoices(\/new|\/[^/]+)?$/.test(pathname) && !/\/(customers|products|company)$/.test(pathname)
      : pathname.endsWith(href);

  return (
    <DashboardShell>
      <div className="dash-page-header">
        <h1 className="dash-page-title">{title ?? t('title')}</h1>
      </div>
      {enabled === false && <p className="dash-empty">{t('notAvailable')}</p>}
      {enabled === null && <div className="spinner" />}
      {enabled && (
        <>
          {notice && <p className="dash-info-banner">{t('franceOnly')}</p>}
          {showTabs && (
            <>
              <p style={{ marginBottom: 12 }}>{t('intro')}</p>
              <div className="inv-tabs" role="tablist">
                {tabs.map(([href, label]) => (
                  <Link key={href} href={href} role="tab" aria-selected={active(href)}
                    className="inv-tab">
                    {label}
                  </Link>
                ))}
              </div>
            </>
          )}
          {children}
        </>
      )}
    </DashboardShell>
  );
}
