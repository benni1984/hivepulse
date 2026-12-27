/** Offered as one tap: honey 5.5 %, wax and candles 20 %, and the rest a beekeeper meets. */
export const COMMON_VAT_RATES = ['5.5', '20', '10', '2.1', '0'];

/** Everything that may be typed: the rates the French e-invoicing rules accept (BR-FR-16). The
 * server holds the same list (`backend/app/invoicing/calc.py`); a platform rejects any other. */
export const VAT_RATES = [...COMMON_VAT_RATES, '8.5', '13', '19.6', '7', '20.6', '1.05', '0.9', '1.75', '9.2', '9.6'];

/** The earliest date the next invoice may carry: that of the last document in the same count. A
 * count per year only compares within that year; the server holds the rule. */
export function earliestIssueDate(last: string | null, reset: 'yearly' | 'continuous', issue: string) {
  if (!last) return undefined;
  return reset === 'continuous' || issue.slice(0, 4) === last.slice(0, 4) ? last : undefined;
}

/** The number as it will look, the same way the server writes it. */
export function exampleNumber(prefix: string, year: number, seq: number, reset: 'yearly' | 'continuous', digits: number) {
  const middle = reset === 'continuous' ? '' : `${year}-`;
  return `${prefix || 'FA'}-${middle}${String(seq).padStart(digits, '0')}`;
}

/** Hands a blob to the browser as a download. */
export function saveBlob(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}
