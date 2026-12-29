'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';
import {
  createInvoicingCustomer, deleteInvoicingCustomer, getInvoicingCustomers, getInvoicingStatus,
  updateInvoicingCustomer, type InvoicingCustomer, type InvoicingCustomerInput,
} from '@/lib/api';

const EMPTY: InvoicingCustomerInput = {
  name: '', address: '', zip: '', city: '', country: 'France', siret: '', tva_number: '', email: '', is_business: false,
};
type TextField = Exclude<keyof InvoicingCustomerInput, 'is_business'>;
const FIELDS: [TextField, string][] = [
  ['name', 'name'], ['address', 'address'], ['zip', 'zip'], ['city', 'city'], ['country', 'country'],
  ['siret', 'siret'], ['tva_number', 'tvaNumber'], ['email', 'email'],
];

export default function CustomersPage() {
  const t = useTranslations('dash.invoicing');
  useDocumentTitle(t('customersTitle'));
  const [rows, setRows] = useState<InvoicingCustomer[] | null>(null);
  const [form, setForm] = useState<{ id: string | null; data: InvoicingCustomerInput } | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    getInvoicingStatus().then(on => {
      if (on) getInvoicingCustomers().then(setRows).catch(() => setRows([]));
    });
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setMessage(null);
    try {
      const saved = form.id ? await updateInvoicingCustomer(form.id, form.data) : await createInvoicingCustomer(form.data);
      setRows(prev => {
        const rest = (prev ?? []).filter(r => r.id !== saved.id);
        return [...rest, saved].sort((a, b) => a.name.localeCompare(b.name));
      });
      setForm(null);
    } catch (err) { setMessage(err instanceof Error ? err.message : t('errorGeneric')); }
  }

  async function remove(id: string) {
    if (!window.confirm(t('confirmDelete'))) return;
    try { await deleteInvoicingCustomer(id); setRows(prev => (prev ?? []).filter(r => r.id !== id)); }
    catch (err) { setMessage(err instanceof Error ? err.message : t('errorGeneric')); }
  }

  return (
    <InvoicingFrame title={t('customersTitle')}>
      {message && <div className="dash-error-banner">{message}</div>}
      {!form && (
        <div className="dash-form-actions" style={{ marginBottom: 12 }}>
          <button className="dash-new-btn" onClick={() => setForm({ id: null, data: EMPTY })}>{t('newCustomer')}</button>
        </div>
      )}
      {form && (
        <form className="dash-inline-form" onSubmit={submit}>
          {FIELDS.map(([key, label]) => (
            <div className="dash-form-group" key={key}>
              <label htmlFor={`cu-${key}`}>{t(label)}</label>
              <input id={`cu-${key}`} required={key === 'name'} value={form.data[key]}
                onChange={e => setForm({ ...form, data: { ...form.data, [key]: e.target.value } })} />
            </div>
          ))}
          <div className="dash-form-group">
            <label className="dash-inline-checkbox"><input type="checkbox" checked={form.data.is_business}
              onChange={e => setForm({ ...form, data: { ...form.data, is_business: e.target.checked } })} /> {t('isBusiness')}</label>
          </div>
          <div className="dash-form-actions">
            <button className="dash-submit-btn" type="submit">{t('save')}</button>
            <button className="dash-cancel-btn" type="button" onClick={() => setForm(null)}>{t('cancel')}</button>
          </div>
        </form>
      )}
      {rows === null && <div className="spinner" />}
      {rows && rows.length === 0 && !form && <p className="dash-empty">{t('customersEmpty')}</p>}
      {rows && rows.length > 0 && (
        <div className="dash-profile-card">
          <table className="dash-table">
            <tbody>
              {rows.map(r => (
                <tr key={r.id}>
                  <td>{r.name}</td><td>{[r.zip, r.city].filter(Boolean).join(' ')}</td>
                  <td>
                    <button className="dash-row-btn" onClick={() => { const { id, ...data } = r; setForm({ id, data }); }}>{t('edit')}</button>
                    <button className="dash-row-btn dash-row-btn-danger" style={{ marginLeft: 8 }} onClick={() => remove(r.id)}>{t('delete')}</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </InvoicingFrame>
  );
}
