'use client';
import { useTranslations } from 'next-intl';
import { COMMON_VAT_RATES, VAT_RATES } from '@/lib/invoicing';

/** The seller types the rate; the common ones are one tap away. */
export default function VatRateField({ id, value, onChange }: { id: string; value: string; onChange: (rate: string) => void }) {
  const t = useTranslations('dash.invoicing');
  const typed = Number(value.replace(',', '.'));
  const known = value.trim() !== '' && VAT_RATES.some(r => Number(r) === typed);
  return (
    <div className="dash-form-group">
      <label htmlFor={id}>{t('vatRate')}</label>
      <input id={id} inputMode="decimal" required value={value} aria-invalid={!known}
        pattern={`\\s*(${VAT_RATES.map(r => r.replace('.', '[.,]') + (r.includes('.') ? '0?' : '([.,]0{1,2})?')).join('|')})\\s*`}
        title={t('vatRateHint', { rates: VAT_RATES.join(' · ') })}
        onChange={e => onChange(e.target.value)} />
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 6 }}>
        {COMMON_VAT_RATES.map(r => (
          <button type="button" className="dash-row-btn" key={r} onClick={() => onChange(r)}>{r} %</button>
        ))}
      </div>
      <small>{t('vatRateHint', { rates: VAT_RATES.join(' · ') })}</small>
    </div>
  );
}
