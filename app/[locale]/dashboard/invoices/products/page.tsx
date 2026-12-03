'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';
import { VAT_RATES } from '@/lib/invoicing';
import {
  createInvoicingProduct, deleteInvoicingProduct, getInvoicingCompany, getInvoicingProducts,
  getInvoicingStatus, updateInvoicingProduct, type InvoicingProduct, type InvoicingProductInput,
} from '@/lib/api';

const EMPTY: InvoicingProductInput = { name: '', description: '', unit: 'pièce', vat_rate: '5.5', price_basis: 'ht', price_ht: '', price_ttc: '' };

export default function ProductsPage() {
  const t = useTranslations('dash.invoicing');
  useDocumentTitle(t('productsTitle'));
  const [rows, setRows] = useState<InvoicingProduct[] | null>(null);
  const [exempt, setExempt] = useState(false);
  const [form, setForm] = useState<{ id: string | null; data: InvoicingProductInput } | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    getInvoicingStatus().then(on => {
      if (!on) return;
      getInvoicingProducts().then(setRows).catch(() => setRows([]));
      getInvoicingCompany().then(c => setExempt(c.tva_exempt)).catch(() => {});
    });
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setMessage(null);
    try {
      const saved = form.id ? await updateInvoicingProduct(form.id, form.data) : await createInvoicingProduct(form.data);
      setRows(prev => [...(prev ?? []).filter(r => r.id !== saved.id), saved].sort((a, b) => a.name.localeCompare(b.name)));
      setForm(null);
    } catch (err) { setMessage(err instanceof Error ? err.message : t('errorGeneric')); }
  }

  async function remove(id: string) {
    if (!window.confirm(t('confirmDelete'))) return;
    try { await deleteInvoicingProduct(id); setRows(prev => (prev ?? []).filter(r => r.id !== id)); }
    catch (err) { setMessage(err instanceof Error ? err.message : t('errorGeneric')); }
  }

  const set = (patch: Partial<InvoicingProductInput>) => form && setForm({ ...form, data: { ...form.data, ...patch } });

  return (
    <InvoicingFrame title={t('productsTitle')}>
      {message && <div className="dash-error-banner">{message}</div>}
      {!form && (
        <div className="dash-form-actions" style={{ marginBottom: 12 }}>
          <button className="dash-new-btn" onClick={() => setForm({ id: null, data: EMPTY })}>{t('newProduct')}</button>
        </div>
      )}
      {form && (
        <form className="dash-inline-form" onSubmit={submit}>
          <div className="dash-form-group"><label htmlFor="pr-name">{t('name')}</label>
            <input id="pr-name" required value={form.data.name} onChange={e => set({ name: e.target.value })} /></div>
          <div className="dash-form-group"><label htmlFor="pr-desc">{t('description')}</label>
            <input id="pr-desc" value={form.data.description} onChange={e => set({ description: e.target.value })} /></div>
          <div className="dash-form-group"><label htmlFor="pr-unit">{t('unit')}</label>
            <input id="pr-unit" value={form.data.unit} onChange={e => set({ unit: e.target.value })} /></div>
          {!exempt && (
            <div className="dash-form-group"><label htmlFor="pr-vat">{t('vatRate')}</label>
              <select id="pr-vat" value={form.data.vat_rate} onChange={e => set({ vat_rate: e.target.value })}>
                {VAT_RATES.map(r => <option key={r} value={r}>{r}</option>)}
              </select></div>
          )}
          <div className="dash-form-group"><label htmlFor="pr-ht">{t('priceHt')}</label>
            <input id="pr-ht" inputMode="decimal" value={form.data.price_ht ?? ''}
              onChange={e => set({ price_basis: 'ht', price_ht: e.target.value })} /></div>
          {!exempt && (
            <div className="dash-form-group"><label htmlFor="pr-ttc">{t('priceTtc')}</label>
              <input id="pr-ttc" inputMode="decimal" value={form.data.price_ttc ?? ''}
                onChange={e => set({ price_basis: 'ttc', price_ttc: e.target.value })} />
              <small>{t('priceHint')}</small></div>
          )}
          <div className="dash-form-actions">
            <button className="dash-submit-btn" type="submit">{t('save')}</button>
            <button className="dash-cancel-btn" type="button" onClick={() => setForm(null)}>{t('cancel')}</button>
          </div>
        </form>
      )}
      {rows === null && <div className="spinner" />}
      {rows && rows.length === 0 && !form && <p className="dash-empty">{t('productsEmpty')}</p>}
      {rows && rows.length > 0 && (
        <div className="dash-profile-card">
          <table className="dash-table">
            <thead><tr><th>{t('name')}</th><th>{t('priceHt')}</th><th>{t('vatRate')}</th><th>{t('priceTtc')}</th><th></th></tr></thead>
            <tbody>
              {rows.map(r => (
                <tr key={r.id}>
                  <td>{r.name}</td><td>{r.price_ht}</td><td>{r.vat_rate}</td><td>{r.price_ttc}</td>
                  <td>
                    <button className="dash-row-btn" onClick={() => setForm({ id: r.id, data: {
                      name: r.name, description: r.description, unit: r.unit, vat_rate: r.vat_rate,
                      price_basis: 'ht', price_ht: r.price_ht, price_ttc: r.price_ttc } })}>{t('edit')}</button>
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
