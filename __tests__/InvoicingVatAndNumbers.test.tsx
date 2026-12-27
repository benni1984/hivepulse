import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { earliestIssueDate, exampleNumber, VAT_RATES } from '@/lib/invoicing';
import VatRateField from '@/components/invoicing/VatRateField';

vi.mock('next-intl', () => ({ useTranslations: () => (key: string) => key }));

const pattern = () => new RegExp(`^(?:${screen.getByRole('textbox').getAttribute('pattern')})$`);

describe('the typed VAT rate', () => {
  it('lets the seller type, and offers the common rates as a tap', () => {
    const onChange = vi.fn();
    render(<VatRateField id="v" value="5.5" onChange={onChange} />);
    fireEvent.change(screen.getByRole('textbox'), { target: { value: '13' } });
    fireEvent.click(screen.getByRole('button', { name: '20 %' }));
    expect(onChange.mock.calls).toEqual([['13'], ['20']]);
  });

  it('accepts every listed rate in both spellings, and nothing else', () => {
    render(<VatRateField id="v" value="19" onChange={() => {}} />);
    for (const rate of VAT_RATES) {
      expect(pattern().test(rate), rate).toBe(true);
      expect(pattern().test(rate.replace('.', ',')), rate).toBe(true);
    }
    for (const rate of ['19', '100', '5.55', 'abc']) expect(pattern().test(rate), rate).toBe(false);
    expect(screen.getByRole('textbox').getAttribute('aria-invalid')).toBe('true');
  });
});

describe('the example number', () => {
  it('has the year only when the count starts again each year', () => {
    expect(exampleNumber('FA', 2026, 1, 'yearly', 4)).toBe('FA-2026-0001');
    expect(exampleNumber('RE', 2026, 57, 'continuous', 6)).toBe('RE-000057');
  });
});

describe('the earliest date of the next invoice', () => {
  it('is the last one in the same count', () => {
    expect(earliestIssueDate(null, 'yearly', '2026-05-01')).toBeUndefined();
    expect(earliestIssueDate('2026-04-02', 'yearly', '2026-05-01')).toBe('2026-04-02');
    expect(earliestIssueDate('2026-04-02', 'yearly', '2025-12-30')).toBeUndefined();
    expect(earliestIssueDate('2026-04-02', 'continuous', '2025-12-30')).toBe('2026-04-02');
  });
});
