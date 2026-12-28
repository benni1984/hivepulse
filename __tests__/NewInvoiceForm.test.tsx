import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import NewInvoicePage from '@/app/[locale]/dashboard/invoices/new/page';
import { createInvoicingInvoice } from '@/lib/api';

vi.mock('next-intl', () => {
  const t = (key: string) => key;
  return { useTranslations: () => t };
});
vi.mock('@/i18n/navigation', () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock('@/components/invoicing/InvoicingFrame', () => ({
  default: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));
vi.mock('@/lib/api', () => ({
  getInvoicingStatus: vi.fn(async () => true),
  getInvoicingCustomers: vi.fn(async () => [{ id: 'c1', name: 'Épicerie', address: '', zip: '', city: '',
    country: 'France', siret: '', tva_number: '', email: '', is_business: true }]),
  getInvoicingProducts: vi.fn(async () => [
    { id: 'p1', name: 'Miel Cremeux', description: '500gr', unit: 'pot', vat_rate: '5.5', price_ht: '6.6351', price_ttc: '7.00' },
    { id: 'p2', name: 'Cire', description: '', unit: 'kg', vat_rate: '20', price_ht: '10', price_ttc: '12.00' },
  ]),
  getInvoicingCompany: vi.fn(async () => ({ tva_exempt: false, last_issue_date: null, number_reset: 'yearly' })),
  createInvoicingInvoice: vi.fn(async () => ({ id: 'i1' })),
}));

const submit = () => fireEvent.click(screen.getByRole('button', { name: 'create' }));
const chooseCustomer = () => fireEvent.change(screen.getByRole('combobox', { name: 'pickCustomer' }), { target: { value: 'c1' } });
const quantity = (name: RegExp, value: string) => fireEvent.change(screen.getByRole('textbox', { name }), { target: { value } });

async function open() {
  render(<NewInvoicePage />);
  await screen.findByRole('textbox', { name: /Miel Cremeux/ });
  await screen.findByRole('combobox', { name: 'pickCustomer' });
}

describe('the new invoice form (#799)', () => {
  beforeEach(() => vi.mocked(createInvoicingInvoice).mockClear());

  it('starts with a quantity per saved product and neither form open', async () => {
    await open();
    expect(screen.getByRole('textbox', { name: /Cire/ })).toBeTruthy();
    expect(document.querySelector('#in-name')).toBeNull();
    expect(document.querySelector('#ln-name-0')).toBeNull();
  });

  it('sends only the products that have a quantity, for the chosen customer', async () => {
    await open();
    chooseCustomer();
    quantity(/Miel Cremeux/, '3');
    quantity(/Cire/, '0');
    submit();
    await waitFor(() => expect(createInvoicingInvoice).toHaveBeenCalled());
    const sent = vi.mocked(createInvoicingInvoice).mock.calls[0][0];
    expect(sent.customer.name).toBe('Épicerie');
    expect(sent.save_customer).toBe(false);
    expect(sent.lines).toEqual([expect.objectContaining({ name: 'Miel Cremeux', qty: '3', unit: 'pot', price_ht: '6.6351' })]);
  });

  it('opens both forms on demand and sends what was typed', async () => {
    await open();
    fireEvent.click(screen.getByRole('button', { name: 'newCustomer' }));
    fireEvent.change(document.querySelector('#in-name')!, { target: { value: 'Marché' } });
    fireEvent.click(screen.getByRole('button', { name: 'addNewProduct' }));
    fireEvent.change(document.querySelector('#ln-name-0')!, { target: { value: 'Essaim' } });
    fireEvent.change(document.querySelector('#ln-ht-0')!, { target: { value: '120' } });
    submit();
    await waitFor(() => expect(createInvoicingInvoice).toHaveBeenCalled());
    const sent = vi.mocked(createInvoicingInvoice).mock.calls[0][0];
    expect(sent.customer.name).toBe('Marché');
    expect(sent.lines.map(l => l.name)).toEqual(['Essaim']);
  });

  it('says what is missing instead of sending an empty invoice', async () => {
    await open();
    submit();
    expect(screen.getByText('customerMissing')).toBeTruthy();
    chooseCustomer();
    submit();
    expect(screen.getByText('linesMissing')).toBeTruthy();
    expect(createInvoicingInvoice).not.toHaveBeenCalled();
  });
});
