import { describe, it, expect } from 'vitest';
import en from '../messages/en.json';
import de from '../messages/de.json';
import fr from '../messages/fr.json';
import es from '../messages/es.json';
import pl from '../messages/pl.json';

/**
 * The invoicing module stores a seller's company data and their customers' data, and it goes with
 * the account. Three public texts have to say so, in every language: the privacy policy (what is
 * collected, and who is responsible for the customers' data), the terms (France only, no
 * warranty, not tax advice) and the deletion page (invoices are deleted with the account, so
 * download them first). The words are checked per language, because a missing sentence never
 * fails anywhere else.
 */
const locales = { en, de, fr, es, pl } as Record<string, {
  privacy: Record<string, string>; terms: Record<string, string>; deleteAccount: Record<string, string>;
}>;

const WORDS: Record<string, { invoice: RegExp; france: RegExp }> = {
  en: { invoice: /invoic/i, france: /France/ },
  de: { invoice: /Rechnung/, france: /Frankreich/ },
  fr: { invoice: /factur/i, france: /France/ },
  es: { invoice: /factur/i, france: /Francia/ },
  pl: { invoice: /faktur/i, france: /Francj/ },
};

describe('the invoicing module is in the legal texts', () => {
  for (const [name, m] of Object.entries(locales)) {
    it(`${name}: privacy policy names the data and the customers' data`, () => {
      expect(m.privacy.s1body).toMatch(WORDS[name].invoice);
      expect(m.privacy.s7body).toMatch(WORDS[name].invoice);
    });
    it(`${name}: terms say France only`, () => {
      expect(m.terms.s8body).toMatch(WORDS[name].invoice);
      expect(m.terms.s8body).toMatch(WORDS[name].france);
    });
    it(`${name}: deletion page says invoices go with the account`, () => {
      expect(m.deleteAccount.removed3).toMatch(WORDS[name].invoice);
    });
  }
});
