/** The VAT rates French beekeepers meet: honey 5.5 %, wax and candles 20 %, and the rest. */
export const VAT_RATES = ['5.5', '20', '10', '2.1', '0'];

/** Hands a blob to the browser as a download. */
export function saveBlob(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}
