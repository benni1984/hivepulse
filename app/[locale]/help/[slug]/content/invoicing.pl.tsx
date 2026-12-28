import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InvoicingContentPl({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  void Screenshot;
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">Czym jest obszar faktur</h2>
        <p>W <strong>Panelu → Faktury</strong> wystawiasz francuskie faktury i faktury korygujące dla sklepu, targu, restauracji lub spółdzielni, której sprzedajesz, i pobierasz je jako <strong>Factur-X</strong>: czytelny PDF, w którym jest elektroniczna faktura (XML EN 16931). Sam PDF jest zawsze po francusku.</p>
        <p>Jest tylko w serwisie, celowo: fakturę wystawia się przy biurku, nie przy ulu. Aplikacje nie mają ekranu faktur. Na razie obowiązuje tylko dla Francji i nie jest poradą podatkową ani prawną.</p>
        <p><strong>HivePulse tworzy plik, ale go nie wysyła.</strong> To nie jest zatwierdzona platforma faktur elektronicznych. PDF wgrywasz na własną platformę albo przekazujesz księgowemu. Pozycja <strong>E-faktura</strong> w menu panelu wyjaśnia, co zmienia się we Francji i na co zwrócić uwagę przy platformie.</p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Ustawienia na raz</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Wypełnij kartę Firma</strong>
              <p>Nazwa, adres i SIRET są wymagane przed pierwszą fakturą; numer VAT, dane bankowe, logo i kolory są opcjonalne. Jeśli nie naliczasz VAT (franchise en base de TVA), zaznacz pole, a wszystkie ceny liczą się tak, jak są. Tutaj wybierasz też numerację: prefiks, od nowa co roku albo ciągłą, liczbę cyfr i, jeśli wystawiałeś już faktury gdzie indziej, pierwszy numer. Gdy w danym roku jest już faktura, format zostaje do następnego roku. Późniejsza zmiana tych danych nigdy nie zmienia faktur już wystawionych.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Dodaj klientów</strong>
              <p>W <strong>Klientach</strong> trzymasz sklepy i spółdzielnie, którym często wystawiasz faktury. Klienta możesz też wpisać od razu w fakturze i zaznaczyć pole, by go zapisać.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Dodaj produkty</strong>
              <p>W <strong>Produktach</strong> zapisujesz to, co sprzedajesz, na przykład miód według rozmiaru słoika, wosk, roje czy zapylanie, z jednostką, stawką VAT i ceną. Wpisz cenę netto lub brutto, drugą wylicza program.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Wystaw fakturę</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Wybierz Nowa faktura</strong>
              <p>Wybierz zapisanego klienta albo naciśnij <strong>Nowy klient</strong> i wpisz go, potem ustaw daty. Data dostawy to domyślnie data faktury, a termin płatności wynika z twojego terminu płatności.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Dodaj pozycje</strong>
              <p>Zapisane produkty są wypisane na liście: wpisz ilość przy każdym, który sprzedajesz. Dla pozostałych naciśnij <strong>Dodaj nowy produkt</strong> i wpisz pozycję z ilością, jednostką, stawką VAT i ceną. VAT liczy się osobno dla każdej stawki od sumy pozycji, więc sumy nie rozjeżdżają się o grosz. Stawkę wpisujesz sam; musi być dopuszczona przez francuskie zasady e-faktur. Pozycja 0 % wymaga podania podstawy zwolnienia. Numery idą zgodnie z datami: faktura nie może mieć daty wcześniejszej niż ostatnia ani z przyszłości.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Sprawdź podgląd i utwórz</strong>
              <p>Podgląd pokazuje twoje dane i odświeża się podczas pisania. Po utworzeniu faktura dostaje kolejny numer roku, na przykład FA-2026-0001.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Pobierz</strong>
              <p>Otwórz fakturę i pobierz PDF (Factur-X) albo sam XML.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Popraw błąd</h2>
        <p>Wystawionej faktury <strong>nigdy się nie zmienia ani nie usuwa</strong>, a faktury i faktury korygujące mają wspólną numerację. Błąd poprawia faktura korygująca (avoir), numerowana AV-… .</p>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Otwórz fakturę</strong>
              <p>Na stronie faktury, w sekcji Korekta (avoir), podaj powód (motif).</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Wybierz, co się zwraca</strong>
              <p>Zaznacz pozycje i ilości. Faktura korygująca nigdy nie cofnie więcej, niż zostało z faktury.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Utwórz fakturę korygującą</strong>
              <p>Potem w razie potrzeby wystaw nową, poprawną fakturę.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Zachowaj kopię</h2>
        <p>HivePulse nie jest certyfikowanym archiwum, a ustawowy okres przechowywania (we Francji zwykle dziesięć lat) spoczywa na tobie. Na dole karty Faktury pobierasz <strong>wszystko jako ZIP</strong>: każdą fakturę i fakturę korygującą jako PDF Factur-X i jako XML, plus plik, dzięki któremu wszystko odtworzysz, także na innym koncie. Import dodaje tylko to, czego brakuje.</p>
        <p>Usunięcie konta usuwa też faktury; aplikacja najpierw prosi o kopię zapasową.</p>
      </section>
    </>
  );
}
