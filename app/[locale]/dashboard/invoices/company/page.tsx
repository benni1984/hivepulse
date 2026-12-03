'use client';
import { useEffect, useRef, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';
import {
  deleteInvoicingLogo, getInvoicingCompany, getInvoicingPreview, getInvoicingStatus,
  saveInvoicingCompany, uploadInvoicingLogo, type InvoicingCompany,
} from '@/lib/api';

type TextField = 'name' | 'legal_form' | 'capital' | 'address' | 'zip' | 'city' | 'country' | 'siret'
  | 'tva_number' | 'rcs' | 'email' | 'phone' | 'iban' | 'bic' | 'late_rate' | 'prefix' | 'footer';

const FIELDS: [TextField, string][] = [
  ['name', 'name'], ['legal_form', 'legalForm'], ['capital', 'capital'], ['address', 'address'],
  ['zip', 'zip'], ['city', 'city'], ['country', 'country'], ['siret', 'siret'],
  ['tva_number', 'tvaNumber'], ['rcs', 'rcs'], ['email', 'email'], ['phone', 'phone'],
  ['iban', 'iban'], ['bic', 'bic'], ['late_rate', 'lateRate'], ['prefix', 'prefix'], ['footer', 'footer'],
];

export default function CompanyPage() {
  const t = useTranslations('dash.invoicing');
  useDocumentTitle(t('companyTitle'));
  const [company, setCompany] = useState<InvoicingCompany | null>(null);
  const [message, setMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [saving, setSaving] = useState(false);
  const file = useRef<HTMLInputElement>(null);

  useEffect(() => {
    getInvoicingStatus().then(on => {
      if (on) getInvoicingCompany().then(setCompany).catch(() => {});
    });
  }, []);

  const fail = (err: unknown) =>
    setMessage({ type: 'err', text: err instanceof Error ? err.message : t('errorGeneric') });

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!company) return;
    setSaving(true); setMessage(null);
    try {
      setCompany(await saveInvoicingCompany(company));
      setMessage({ type: 'ok', text: t('saved') });
    } catch (err) { fail(err); } finally { setSaving(false); }
  }

  async function upload(f: File | undefined) {
    if (!f) return;
    setMessage(null);
    try { setCompany(await uploadInvoicingLogo(f)); } catch (err) { fail(err); }
    if (file.current) file.current.value = '';
  }

  async function preview() {
    try {
      const blob = await getInvoicingPreview(company?.color, company?.accent);
      window.open(URL.createObjectURL(blob), '_blank');
    } catch (err) { fail(err); }
  }

  const set = <K extends keyof InvoicingCompany>(key: K, value: InvoicingCompany[K]) =>
    setCompany(c => (c ? { ...c, [key]: value } : c));

  return (
    <InvoicingFrame title={t('companyTitle')}>
      <p>{t('companyHelp')}</p>
      {message && <div className={message.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>{message.text}</div>}
      {!company && <div className="spinner" />}
      {company && (
        <form className="dash-inline-form" onSubmit={save}>
          {FIELDS.map(([key, label]) => (
            <div className="dash-form-group" key={key}>
              <label htmlFor={`co-${key}`}>{t(label)}</label>
              <input id={`co-${key}`} value={company[key] ?? ''} onChange={e => set(key, e.target.value)} />
            </div>
          ))}
          <div className="dash-form-group">
            <label htmlFor="co-days">{t('paymentDays')}</label>
            <input id="co-days" type="number" min={0} max={365} value={company.payment_days}
              onChange={e => set('payment_days', Number(e.target.value))} />
          </div>
          <div className="dash-form-group">
            <label><input type="checkbox" checked={company.tva_exempt}
              onChange={e => set('tva_exempt', e.target.checked)} /> {t('tvaExempt')}</label>
          </div>
          <div className="dash-form-group">
            <label htmlFor="co-color">{t('color')}</label>
            <input id="co-color" type="color" value={company.color ?? '#14532d'} onChange={e => set('color', e.target.value)} />
          </div>
          <div className="dash-form-group">
            <label htmlFor="co-accent">{t('accent')}</label>
            <input id="co-accent" type="color" value={company.accent ?? '#f59e0b'} onChange={e => set('accent', e.target.value)} />
          </div>
          <div className="dash-form-group">
            <label htmlFor="co-logo">{t('logo')}</label>
            {company.logo_data_url && (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={company.logo_data_url} alt="" style={{ maxWidth: 240, maxHeight: 120, display: 'block', marginBottom: 8 }} />
            )}
            <input id="co-logo" ref={file} type="file" accept="image/png,image/jpeg" onChange={e => upload(e.target.files?.[0])} />
            <small>{t('logoHelp')}</small>
            {company.has_logo && (
              <button type="button" className="dash-row-btn dash-row-btn-danger" style={{ marginTop: 8 }}
                onClick={async () => { try { setCompany(await deleteInvoicingLogo()); } catch (err) { fail(err); } }}>
                {t('logoRemove')}
              </button>
            )}
          </div>
          <div className="dash-form-actions">
            <button className="dash-submit-btn" type="submit" disabled={saving}>{saving ? '…' : t('save')}</button>
            <button className="dash-cancel-btn" type="button" onClick={preview}>{t('preview')}</button>
          </div>
        </form>
      )}
    </InvoicingFrame>
  );
}
