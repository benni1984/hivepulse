'use client';
import { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useRouter } from '@/i18n/navigation';
import { useDocumentTitle } from '@/lib/useDocumentTitle';
import InvoicingFrame from '@/components/invoicing/InvoicingFrame';
import { todayLocal } from '@/lib/dates';
import { earliestIssueDate } from '@/lib/invoicing';
import VatRateField from '@/components/invoicing/VatRateField';
import {
  createInvoicingInvoice, getInvoicingCompany, getInvoicingCustomers, getInvoicingProducts, getInvoicingStatus,
  type InvoicingCustomer, type InvoicingCustomerInput, type InvoicingLineInput, type InvoicingProduct,
} from '@/lib/api';

const NO_CUSTOMER: InvoicingCustomerInput = {
  name: '', address: '', zip: '', city: '', country: 'France', siret: '', tva_number: '', email: '', is_business: false,
};
const NEW_LINE: InvoicingLineInput = { name: '', desc: '', qty: '1', unit: '', vat: '5.5', price_basis: 'ht', price_ht: '', price_ttc: '' };
type CustomerText = Exclude<keyof InvoicingCustomerInput, 'is_business'>;
const CUSTOMER_FIELDS: [CustomerText, string][] = [
  ['name', 'name'], ['address', 'address'], ['zip', 'zip'], ['city', 'city'], ['country', 'country'],
  ['siret', 'siret'], ['tva_number', 'tvaNumber'],
];

export default function NewInvoicePage() {
  const t = useTranslations('dash.invoicing');
  useDocumentTitle(t('formTitle'));
  const router = useRouter();
  const [customers, setCustomers] = useState<InvoicingCustomer[]>([]);
  const [products, setProducts] = useState<InvoicingProduct[]>([]);
  const [exempt, setExempt] = useState(false);
  const [customer, setCustomer] = useState<InvoicingCustomerInput>(NO_CUSTOMER);
  const [saveCustomer, setSaveCustomer] = useState(false);
  const [customerId, setCustomerId] = useState('');
  const [newCustomer, setNewCustomer] = useState(false);
  const [quantities, setQuantities] = useState<Record<string, string>>({});
  const [issue, setIssue] = useState(todayLocal());
  const [delivery, setDelivery] = useState('');
  const [due, setDue] = useState('');
  const [operation, setOperation] = useState('Livraison de biens');
  const [payment, setPayment] = useState('virement bancaire');
  const [notes, setNotes] = useState('');
  const [lines, setLines] = useState<InvoicingLineInput[]>([]);
  const [exemption, setExemption] = useState('');
  const [count, setCount] = useState<{ last: string | null; reset: 'yearly' | 'continuous' }>({ last: null, reset: 'yearly' });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getInvoicingStatus().then(on => {
      if (!on) return;
      getInvoicingCustomers().then(setCustomers).catch(() => {});
      getInvoicingProducts().then(setProducts).catch(() => {});
      getInvoicingCompany().then(c => {
        setExempt(c.tva_exempt);
        setCount({ last: c.last_issue_date, reset: c.number_reset });
      }).catch(() => {});
    });
  }, []);

  // Saved products with a quantity, in the order they are listed, then the lines typed here.
  const picked: InvoicingLineInput[] = products
    .filter(p => {
      const qty = (quantities[p.id] ?? '').trim();
      return qty !== '' && Number(qty.replace(',', '.')) !== 0;
    })
    .map(p => ({
      name: p.name, desc: p.description, qty: quantities[p.id].trim(), unit: p.unit, vat: p.vat_rate,
      price_basis: 'ht', price_ht: p.price_ht, price_ttc: p.price_ttc,
    }));
  const invoiceLines = [...picked, ...lines.filter(l => l.name.trim())];

  const needsReason = !exempt && invoiceLines.some(l => l.name.trim() && l.vat.trim() !== '' && Number(l.vat.replace(',', '.')) === 0);

  const earliest = earliestIssueDate(count.last, count.reset, issue);

  const setLine = (i: number, patch: Partial<InvoicingLineInput>) =>
    setLines(ls => ls.map((l, k) => (k === i ? { ...l, ...patch } : l)));

  function pickCustomer(id: string) {
    const c = customers.find(x => x.id === id);
    setCustomerId(c ? id : '');
    setNewCustomer(false);
    setSaveCustomer(false);
    if (c) { const { id: _id, ...data } = c; setCustomer(data); } else setCustomer(NO_CUSTOMER);
  }

  function toggleNewCustomer() {
    setNewCustomer(open => !open);
    setCustomerId('');
    setCustomer(NO_CUSTOMER);
    setSaveCustomer(false);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!customer.name.trim()) { setError(t('customerMissing')); return; }
    if (invoiceLines.length === 0) { setError(t('linesMissing')); return; }
    setBusy(true); setError(null);
    try {
      const invoice = await createInvoicingInvoice({
        customer, save_customer: saveCustomer, issue_date: issue,
        delivery_date: delivery || undefined, due_date: due || undefined,
        operation, payment_method: payment, notes,
        lines: invoiceLines,
        vat_exemption: needsReason ? exemption : '',
      });
      router.push(`/dashboard/invoices/${invoice.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('errorGeneric'));
      setBusy(false);
    }
  }

  return (
    <InvoicingFrame title={t('formTitle')} notice>
      {error && <div className="dash-error-banner">{error}</div>}
      <p>{t('immutable')}</p>
      <form className="dash-inline-form" onSubmit={submit}>
        <h2>{t('customer')}</h2>
        {customers.length > 0 && (
          <div className="dash-form-group">
            <select className="inv-select" aria-label={t('pickCustomer')} value={customerId} onChange={e => pickCustomer(e.target.value)}>
              <option value="">{t('pickCustomer')}</option>
              {customers.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
        )}
        <button type="button" className="dash-cancel-btn" aria-expanded={newCustomer}
          onClick={toggleNewCustomer}>{t('newCustomer')}</button>
        {newCustomer && (
          <div style={{ marginTop: 12 }}>
          {CUSTOMER_FIELDS.map(([key, label]) => (
            <div className="dash-form-group" key={key}>
              <label htmlFor={`in-${key}`}>{t(label)}</label>
              <input id={`in-${key}`} required={key === 'name'} value={customer[key]}
                onChange={e => setCustomer({ ...customer, [key]: e.target.value })} />
            </div>
          ))}
          <div className="dash-form-group">
            <label className="dash-inline-checkbox"><input type="checkbox" checked={customer.is_business}
              onChange={e => setCustomer({ ...customer, is_business: e.target.checked })} /> {t('isBusiness')}</label>
          </div>
          <div className="dash-form-group">
            <label className="dash-inline-checkbox"><input type="checkbox" checked={saveCustomer} onChange={e => setSaveCustomer(e.target.checked)} /> {t('saveCustomer')}</label>
          </div>
          </div>
        )}

        <h2 style={{ marginTop: 16 }}>{t('lines')}</h2>
        {products.map(p => (
          <div className="inv-product-row" key={p.id}>
            <label htmlFor={`qty-${p.id}`}>
              <strong>{p.name}</strong>
              <small>{[p.description, p.unit, `${exempt ? p.price_ht : p.price_ttc} €`].filter(Boolean).join(' · ')}</small>
            </label>
            <input id={`qty-${p.id}`} inputMode="decimal" placeholder={t('qty')} value={quantities[p.id] ?? ''}
              onChange={e => setQuantities(q => ({ ...q, [p.id]: e.target.value }))} />
          </div>
        ))}
        {lines.map((l, i) => (
          <div className="dash-profile-card" key={i} style={{ marginBottom: 12 }}>
            <div className="dash-form-group"><label htmlFor={`ln-name-${i}`}>{t('name')}</label>
              <input id={`ln-name-${i}`} value={l.name} onChange={e => setLine(i, { name: e.target.value })} /></div>
            <div className="dash-form-group"><label htmlFor={`ln-desc-${i}`}>{t('description')}</label>
              <input id={`ln-desc-${i}`} value={l.desc} onChange={e => setLine(i, { desc: e.target.value })} /></div>
            <div className="dash-form-group"><label htmlFor={`ln-qty-${i}`}>{t('qty')}</label>
              <input id={`ln-qty-${i}`} inputMode="decimal" value={l.qty} onChange={e => setLine(i, { qty: e.target.value })} /></div>
            <div className="dash-form-group"><label htmlFor={`ln-unit-${i}`}>{t('unit')}</label>
              <input id={`ln-unit-${i}`} value={l.unit} onChange={e => setLine(i, { unit: e.target.value })} /></div>
            {!exempt && (
              <VatRateField id={`ln-vat-${i}`} value={l.vat} onChange={vat => setLine(i, { vat })} />
            )}
            <div className="dash-form-group"><label htmlFor={`ln-ht-${i}`}>{t('priceHt')}</label>
              <input id={`ln-ht-${i}`} inputMode="decimal" value={l.price_ht ?? ''}
                onChange={e => setLine(i, { price_basis: 'ht', price_ht: e.target.value })} /></div>
            {!exempt && (
              <div className="dash-form-group"><label htmlFor={`ln-ttc-${i}`}>{t('priceTtc')}</label>
                <input id={`ln-ttc-${i}`} inputMode="decimal" value={l.price_ttc ?? ''}
                  onChange={e => setLine(i, { price_basis: 'ttc', price_ttc: e.target.value })} />
                <small>{t('priceHint')}</small></div>
            )}
            <button type="button" className="dash-row-btn dash-row-btn-danger"
              onClick={() => setLines(ls => ls.filter((_, k) => k !== i))}>{t('removeLine')}</button>
          </div>
        ))}
        <button type="button" className="dash-cancel-btn" onClick={() => setLines(ls => [...ls, { ...NEW_LINE }])}>{t('addNewProduct')}</button>

        {needsReason && (
          <div className="dash-form-group" style={{ marginTop: 16 }}><label htmlFor="in-exemption">{t('vatExemption')}</label>
            <input id="in-exemption" required maxLength={200} value={exemption} onChange={e => setExemption(e.target.value)} />
            <small>{t('vatExemptionHint')}</small></div>
        )}

        <h2 style={{ marginTop: 16 }}>{t('kindInvoice')}</h2>
        <div className="dash-form-group"><label htmlFor="in-issue">{t('issueDate')}</label>
          <input id="in-issue" type="date" required min={earliest} max={todayLocal()} value={issue}
            onChange={e => setIssue(e.target.value)} />
          <small>{earliest ? t('issueDateAfter', { date: earliest }) : t('issueDateHint')}</small></div>
        <div className="dash-form-group"><label htmlFor="in-delivery">{t('deliveryDate')}</label>
          <input id="in-delivery" type="date" value={delivery} onChange={e => setDelivery(e.target.value)} /></div>
        <div className="dash-form-group"><label htmlFor="in-due">{t('dueDate')}</label>
          <input id="in-due" type="date" value={due} onChange={e => setDue(e.target.value)} /></div>
        <div className="dash-form-group"><label htmlFor="in-op">{t('operation')}</label>
          <input id="in-op" value={operation} onChange={e => setOperation(e.target.value)} /></div>
        <div className="dash-form-group"><label htmlFor="in-pay">{t('paymentMethod')}</label>
          <input id="in-pay" value={payment} onChange={e => setPayment(e.target.value)} /></div>
        <div className="dash-form-group"><label htmlFor="in-notes">{t('notes')}</label>
          <textarea id="in-notes" value={notes} onChange={e => setNotes(e.target.value)} /></div>
        <div className="dash-form-actions">
          <button className="dash-submit-btn" type="submit" disabled={busy}>{busy ? '…' : t('create')}</button>
        </div>
      </form>
    </InvoicingFrame>
  );
}
