'use client';
import { useEffect, useRef, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';
import { exampleNumber } from '@/lib/invoicing';
import {
  deleteInvoicingLogo, getInvoicingCompany, getInvoicingPreview, getInvoicingStatus,
  saveInvoicingCompany, uploadInvoicingLogo, type InvoicingCompany,
} from '@/lib/api';

type TextField = 'name' | 'legal_form' | 'capital' | 'address' | 'zip' | 'city' | 'country' | 'siret'
  | 'tva_number' | 'rcs' | 'email' | 'phone' | 'iban' | 'bic' | 'late_rate' | 'footer';

const FIELDS: [TextField, string][] = [
  ['name', 'name'], ['legal_form', 'legalForm'], ['capital', 'capital'], ['address', 'address'],
  ['zip', 'zip'], ['city', 'city'], ['country', 'country'], ['siret', 'siret'],
  ['tva_number', 'tvaNumber'], ['rcs', 'rcs'], ['email', 'email'], ['phone', 'phone'],
  ['iban', 'iban'], ['bic', 'bic'], ['late_rate', 'lateRate'], ['footer', 'footer'],
];

export default function CompanyPage() {
  const t = useTranslations('dash.invoicing');
  useDocumentTitle(t('companyTitle'));
  const [company, setCompany] = useState<InvoicingCompany | null>(null);
  const [message, setMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [saving, setSaving] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewError, setPreviewError] = useState(false);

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

  // The live preview: the sample invoice, drawn from the form as it is typed. A short pause after the
  // last keystroke, and only the newest answer is shown.
  useEffect(() => {
    if (!company) return;
    let stale = false;
    const timer = setTimeout(async () => {
      try {
        const blob = await getInvoicingPreview(company);
        if (stale) return;
        setPreviewUrl(old => { if (old) URL.revokeObjectURL(old); return URL.createObjectURL(blob); });
        setPreviewError(false);
      } catch { if (!stale) setPreviewError(true); }
    }, 700);
    return () => { stale = true; clearTimeout(timer); };
  }, [company]);

  const set = <K extends keyof InvoicingCompany>(key: K, value: InvoicingCompany[K]) =>
    setCompany(c => (c ? { ...c, [key]: value } : c));

  return (
    <InvoicingFrame title={t('companyTitle')}>
      <p>{t('companyHelp')}</p>
      {message && <div className={message.type === 'ok' ? 'dash-success-banner' : 'dash-error-banner'}>{message.text}</div>}
      {!company && <div className="spinner" />}
      {company && (
        <div className="inv-split">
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
          <fieldset disabled={company.numbering_locked} style={{ border: 0, padding: 0, margin: 0 }}>
            <legend><strong>{t('numbering')}</strong></legend>
            {company.numbering_locked && <p><small>{t('numberingLocked')}</small></p>}
            <div className="dash-form-group">
              <label htmlFor="co-prefix">{t('prefix')}</label>
              <input id="co-prefix" maxLength={10} value={company.prefix} onChange={e => set('prefix', e.target.value)} />
            </div>
            <div className="dash-form-group">
              <label htmlFor="co-reset">{t('numberReset')}</label>
              <select id="co-reset" value={company.number_reset}
                onChange={e => set('number_reset', e.target.value as InvoicingCompany['number_reset'])}>
                <option value="yearly">{t('numberYearly')}</option>
                <option value="continuous">{t('numberContinuous')}</option>
              </select>
            </div>
            <div className="dash-form-group">
              <label htmlFor="co-digits">{t('numberDigits')}</label>
              <input id="co-digits" type="number" min={3} max={8} value={company.number_digits}
                onChange={e => set('number_digits', Number(e.target.value))} />
            </div>
            <div className="dash-form-group">
              <label htmlFor="co-start">{t('numberStart')}</label>
              <input id="co-start" type="number" min={1} max={900000} value={company.number_start}
                onChange={e => set('number_start', Number(e.target.value))} />
              <small>{t('numberStartHint')}</small>
            </div>
            <p>{t('numberExample', { number: exampleNumber(company.prefix, new Date().getFullYear(),
              company.number_start, company.number_reset, company.number_digits) })}</p>
          </fieldset>
          <div className="dash-form-group">
            <label className="dash-inline-checkbox"><input type="checkbox" checked={company.tva_exempt}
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
          </div>
        </form>
        <aside className="inv-preview" aria-label={t('preview')}>
          <h3>{t('preview')}</h3>
          <p><small>{t('previewHelp')}</small></p>
          {previewError && <div className="dash-error-banner">{t('errorGeneric')}</div>}
          {previewUrl
            ? <iframe src={`${previewUrl}#toolbar=0&navpanes=0`} title={t('preview')} />
            : <div className="spinner" />}
        </aside>
        </div>
      )}
    </InvoicingFrame>
  );
}
