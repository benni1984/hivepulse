'use client';
import { useTranslations } from 'next-intl';
import type { ReactNode } from 'react';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';

/**
 * How e-invoicing works for a French seller, what the free platforms are, and how long invoices
 * have to be kept. The same guide the stand-alone invoice tool had. HivePulse only *creates* the
 * Factur-X file; sending it is the seller's own approved platform, so this page says so first.
 */
const PLATFORMS: [key: string, name: string, url?: string][] = [
  ['pennylane', 'Pennylane', 'https://www.pennylane.com/fr/facture-electronique-gratuite'],
  ['tiime', 'Tiime', 'https://www.tiime.fr/facturation-electronique'],
  ['indy', 'Indy', 'https://www.indy.fr'],
  ['abby', 'Abby', 'https://abby.fr/guide/facturation-electronique/pdp-facturation-electronique'],
  ['sage', 'Sage (Accès PA)'],
  ['superpdp', 'Super PDP', 'https://www.francenum.gouv.fr/activateurs/super-pdp'],
];

export default function InvoicingGuidePage() {
  const t = useTranslations('dash.invoicing.guide');
  useDocumentTitle(t('title'));

  const rich = (key: string, href?: string) =>
    t.rich(key, {
      b: (chunks: ReactNode) => <strong>{chunks}</strong>,
      a: (chunks: ReactNode) => href
        ? <a href={href} target="_blank" rel="noopener noreferrer">{chunks}</a>
        : <>{chunks}</>,
    });
  const SERVICE_PUBLIC = 'https://entreprendre.service-public.gouv.fr/actualites/A15683';
  const IMPOTS = 'https://www.impots.gouv.fr';

  return (
    <InvoicingFrame title={t('title')} tabs={false} notice>
      <section className="inv-guide">
        <h2>{t('s1Title')}</h2>
        <p>{rich('s1Intro')}</p>
        <ul>{['s1b1', 's1b2', 's1b3'].map(k => <li key={k}>{rich(k)}</li>)}</ul>
        <p><small>{rich('s1Note', SERVICE_PUBLIC)}</small></p>

        <h2>{t('s2Title')}</h2>
        <p>{rich('s2p1')}</p>
        <p>{rich('s2p2', IMPOTS)}</p>

        <h2>{t('s3Title')}</h2>
        <div style={{ overflowX: 'auto' }}>
          <table className="dash-table">
            <thead><tr><th>{t('colPlatform')}</th><th>{t('colOffer')}</th><th>{t('colGood')}</th></tr></thead>
            <tbody>
              {PLATFORMS.map(([key, name, url]) => (
                <tr key={key}>
                  <td>{url ? <a href={url} target="_blank" rel="noopener noreferrer">{name}</a> : name}</td>
                  <td>{t(`${key}Offer`)}</td>
                  <td>{t(`${key}Note`)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p><small>{t('s3Sources')}</small></p>
        <p>{rich('s3Important')}</p>

        <h2>{t('s4Title')}</h2>
        <ol>{[1, 2, 3, 4, 5, 6, 7].map(i => <li key={i}>{rich(`s4i${i}`)}</li>)}</ol>

        <h2 id="retention">{t('s5Title')}</h2>
        <ul>{[1, 2, 3, 4, 5].map(i => <li key={i}>{rich(`s5i${i}`)}</li>)}</ul>
        <p>{rich('s5Warn')}</p>
        <ul>{['s5b1', 's5b2', 's5b3'].map(k => <li key={k}>{rich(k)}</li>)}</ul>
        <p><small>{t('s5General')}</small></p>

        <h2>{t('s6Title')}</h2>
        <ul>{['s6i1', 's6i2', 's6i3'].map(k => <li key={k}>{rich(k)}</li>)}</ul>
      </section>
    </InvoicingFrame>
  );
}
