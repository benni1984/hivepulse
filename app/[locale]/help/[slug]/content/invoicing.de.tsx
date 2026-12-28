import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InvoicingContentDe({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  void Screenshot;
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">Was der Rechnungsbereich ist</h2>
        <p>Unter <strong>Dashboard → Rechnungen</strong> schreiben Sie französische Rechnungen und Gutschriften für den Laden, den Markt, das Restaurant oder die Genossenschaft, an die Sie verkaufen, und laden sie als <strong>Factur-X</strong> herunter: ein lesbares PDF, in dem die elektronische Rechnung (EN-16931-XML) steckt. Das PDF selbst ist immer auf Französisch.</p>
        <p>Es gibt ihn bewusst nur auf der Webseite: Eine Rechnung schreibt man am Schreibtisch, nicht am Bienenstand. Die Apps haben keinen Rechnungsbildschirm. Vorerst gilt er nur für Frankreich, und er ist keine Steuer- oder Rechtsberatung.</p>
        <p><strong>HivePulse erstellt die Datei, versendet sie aber nicht.</strong> Es ist keine zugelassene Plattform für elektronische Rechnungen. Sie laden das PDF auf Ihrer eigenen Plattform hoch oder geben es Ihrer Buchhaltung. Der Eintrag <strong>E-Rechnung</strong> im Dashboard-Menü erklärt, was sich in Frankreich ändert und worauf es bei einer Plattform ankommt.</p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Einmal einrichten</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Den Reiter Firma ausfüllen</strong>
              <p>Name, Adresse und SIRET sind vor der ersten Rechnung Pflicht; USt-Nummer, Bankdaten, Logo und Farben sind optional. Wenn Sie keine Mehrwertsteuer berechnen (franchise en base de TVA), setzen Sie den Haken, dann zählen alle Preise, wie sie sind. Hier wählen Sie auch die Rechnungsnummern: Präfix, jedes Jahr neu oder durchlaufend, die Stellenzahl und, falls Sie schon anderswo Rechnungen ausgestellt haben, die erste Nummer. Sobald es für das Jahr eine Rechnung gibt, bleibt das Format bis zum nächsten Jahr. Spätere Änderungen verändern bereits erstellte Rechnungen nie.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Kunden anlegen</strong>
              <p>Unter <strong>Kunden</strong> halten Sie die Läden und Genossenschaften bereit, die Sie oft beliefern. Sie können einen Kunden auch direkt in die Rechnung tippen und den Haken zum Speichern setzen.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Produkte anlegen</strong>
              <p>Unter <strong>Produkte</strong> speichern Sie, was Sie verkaufen, etwa Honig nach Glasgröße, Wachs, Schwärme oder Bestäubung, mit Einheit, Steuersatz und Preis. Den Preis geben Sie ohne oder mit Steuer ein, der andere wird berechnet.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Eine Rechnung schreiben</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Neue Rechnung wählen</strong>
              <p>Wählen Sie einen gespeicherten Kunden oder drücken Sie <strong>Neuer Kunde</strong> und tragen Sie ihn ein, dann legen Sie die Daten fest. Das Lieferdatum ist standardmäßig das Rechnungsdatum, das Fälligkeitsdatum folgt Ihrem Zahlungsziel.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Die Positionen hinzufügen</strong>
              <p>Ihre gespeicherten Produkte sind aufgelistet: Tragen Sie bei jedem, das Sie verkaufen, eine Menge ein. Für alles andere drücken Sie <strong>Neues Produkt erfassen</strong> und tragen Sie die Position mit Menge, Einheit, MwSt.-Satz und Preis ein. Die Steuer wird je Satz auf die Summe der Positionen gerechnet, damit die Summen nicht um einen Cent abweichen. Den Steuersatz tippen Sie selbst ein; er muss von den französischen E-Rechnungsregeln zugelassen sein. Eine Position mit 0 % braucht den Grund der Befreiung. Die Nummern folgen den Daten: Eine Rechnung kann nicht vor Ihrer letzten oder in der Zukunft datiert werden.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Vorschau prüfen, dann erstellen</strong>
              <p>Die Vorschau zeigt Ihre Angaben und aktualisiert sich beim Tippen. Nach dem Erstellen bekommt die Rechnung die nächste Nummer des Jahres, etwa FA-2026-0001.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Herunterladen</strong>
              <p>Öffnen Sie die Rechnung und laden Sie das PDF (Factur-X) oder das XML allein herunter.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Einen Fehler korrigieren</h2>
        <p>Eine ausgestellte Rechnung wird <strong>nie geändert oder gelöscht</strong>, und es gibt eine gemeinsame Nummernfolge für Rechnungen und Gutschriften. Ein Fehler wird mit einer Gutschrift (avoir) korrigiert, nummeriert AV-… .</p>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Die Rechnung öffnen</strong>
              <p>Nennen Sie auf der Rechnungsseite unter Gutschrift den Grund (motif).</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Auswählen, was zurückgenommen wird</strong>
              <p>Wählen Sie die Positionen und Mengen. Eine Gutschrift nimmt nie mehr zurück, als von der Rechnung übrig ist.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Die Gutschrift erstellen</strong>
              <p>Stellen Sie danach bei Bedarf eine neue, richtige Rechnung aus.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Eine Kopie aufbewahren</h2>
        <p>HivePulse ist kein zertifiziertes Archiv, und die gesetzliche Aufbewahrungsfrist (in Frankreich meist zehn Jahre) liegt bei Ihnen. Unten im Reiter Rechnungen laden Sie <strong>alles als ZIP</strong> herunter: jede Rechnung und Gutschrift als Factur-X-PDF und als XML, dazu eine Datei, mit der sich alles wiederherstellen lässt, auch in einem anderen Konto. Der Import fügt nur hinzu, was fehlt.</p>
        <p>Wenn Sie Ihr Konto löschen, werden die Rechnungen mit gelöscht; die App bittet Sie vorher um eine Sicherung.</p>
      </section>
    </>
  );
}
