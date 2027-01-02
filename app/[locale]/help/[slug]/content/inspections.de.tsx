import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InspectionsContent({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">Was ist eine Kontrolle?</h2>
        <p>
          Eine Kontrolle ist ein einzelner Besuch an einem Volk. Jedes Mal, wenn Sie einen Bienenstock öffnen, erfassen Sie
          Ihre Beobachtungen als Kontrolleintrag: Gesundheitsindikatoren, Populationsdaten, Königinnenstatus
          sowie durchgeführte Behandlungen oder Fütterungen. Im Laufe der Zeit zeichnen diese Einträge ein Bild der
          Völkergesundheit, das Diagramme und Trendanalysen sichtbar machen können.
        </p>
        <Screenshot src="/docs/screenshots/android-inspection-form.png" caption="Geöffnetes Kontrollformular für ein Volk mit allen Abschnitten" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Kontrolle protokollieren</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Volk öffnen</strong>
              <p>Navigieren Sie zur Volk-Detailansicht — über die Bienenstandliste oder durch Scannen des QR-Codes auf dem Stock.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Auf Neue Kontrolle tippen</strong>
              <p>Das Kontrollformular öffnet sich. Das Datum ist standardmäßig heute, kann aber geändert werden (für nachträgliche Einträge).</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Beobachtungen eintragen</strong>
              <p>Nur das Datum ist erforderlich. Alle anderen Felder sind optional — notieren Sie, was Sie geprüft haben, und lassen Sie den Rest weg.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Speichern</strong>
              <p>Die Kontrolle wird sofort zur Volkhistorie hinzugefügt und fließt in die Trenddiagramme ein.</p>
            </div>
          </li>
        </ol>
        <Screenshot src="/docs/screenshots/android-inspection-form-bottom.png" caption="Das Ende der Kontrolle — Gewicht, Notizen und die Schaltfläche Speichern" />
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Zurückblicken, während du erfasst</h2>
        <p>
          Beide Apps (iPhone und Android) zeigen dir das Volk, bevor du anfängst. Unter den Angaben zum Volk steht die Karte <strong>Letzte Kontrolle</strong>: das Datum, ob du die Königin gesehen hast, und deine Notizen. Tippe darauf, um die ganze Kontrolle zu lesen.
        </p>
        <p>
          Beginnst du eine neue Kontrolle, hat das Formular zwei Seiten: <strong>Diese Kontrolle</strong> und <strong>Frühere Kontrollen</strong>. Wische zur Seite oder tippe oben auf den Namen, um zu wechseln. Die früheren Kontrollen zeigen die Notizen und das, was du erfasst hast, sodass du vergleichen kannst, während der Kasten offen ist. Wische zurück, um dort weiterzumachen, wo du warst.
        </p>
        <p>
          Die Webseite zeigt denselben Verlauf in der Kontrollliste des Volks.
        </p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Ohne Verbindung</h2>
        <p>
          Beide Apps (iPhone und Android) erfassen Kontrollen auch ohne Netz. Die Kontrolle wird zuerst auf dem Telefon gespeichert und in der Liste mit <strong>Wartet auf Upload</strong> gekennzeichnet; sie wird gesendet, sobald wieder eine Verbindung besteht. Nichts geht verloren, wenn das Netz mitten in der Kontrolle abreißt. Nimmt der Server eine solche Kontrolle nicht an, etwa weil der Bienenstand nicht mehr mit dir geteilt ist, steht das über der Liste der Bienenstände: Du kannst sie ansehen, erneut senden oder verwerfen. Auch vorhandene Kontrollen kannst du ohne Netz ändern und löschen. Hat inzwischen jemand anderes denselben Eintrag geändert, werden verschiedene Felder zusammengeführt und bei den Notizen beide Texte behalten; habt ihr dasselbe Feld geändert, steht das über der Liste der Bienenstände und du entscheidest, welcher Wert gilt. Auch eine Kontrolle, die noch auf den Upload wartet, kannst du öffnen, ändern und löschen.
        </p>
        <p>
          Beide Apps zeigen auch ohne Netz, was sie schon haben: Bienenstände, Völker, Kontrollen, geplante Behandlungen, den Umzugsverlauf, eigene Felder, die Startseite und gescannte Völker. Die Kopie auf dem Telefon wird bei jeder Verbindung aktualisiert; die Zeile über der Liste der Bienenstände sagt, von wann sie ist. Behandlungen planen oder abhaken, Völker umziehen und das Bearbeiten von Bienenständen und Völkern brauchen weiterhin eine Verbindung, ebenso Statistik und Imkerjahr. Läuft deine Anmeldung ab, bleiben die Apps offen: Du liest und erfasst weiter, und über der Liste der Bienenstände kannst du dich neu anmelden. Dann wird das Erfasste hochgeladen.
        </p>
        <p>
          Die Website braucht eine Verbindung.
        </p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Alle Kontrollfelder erklärt</h2>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, marginBottom: 12, color: 'var(--text-primary)' }}>Völkergesundheit</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Varroa-Befall</div>
            <div className="help-stat-card-desc">
              Wie stark das Volk mit Varroa-destructor-Milben befallen ist, als Stufe Keine, Schwach, Mittel oder Stark. Beurteilen Sie ihn anhand einer Probenwaschung (Puderzucker- oder Alkoholwaschung von ~100 Bienen) oder einer Windel. Dies ist der wichtigste Gesundheitsindikator — hohe Milbenlasten verkürzen die Lebenserwartung der Arbeitsbienen, schwächen das Volk und übertragen Viren.
            </div>
            <span className="help-stat-card-good">Gut: Keine oder Schwach (0–2 Milben pro 100)</span>{' '}
            <span className="help-stat-card-warn">Handeln: Mittel oder Stark (3+ Milben pro 100)</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Volksstimmung</div>
            <div className="help-stat-card-desc">
              Wie sich die Bienen während der Kontrolle verhielten.
              <br /><strong>Ruhig</strong> — Bienen waren sanft, bewegten sich langsam, wenige Stiche.<br />
              <strong>Nervös</strong> — Bienen waren aufgeregt, schwer zu handhaben.<br />
              <strong>Aggressiv</strong> — Bienen griffen aktiv an, mehrere Stiche.
            </div>
            <span className="help-stat-card-good">Ziel: überwiegend Ruhig</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Königin gesehen</div>
            <div className="help-stat-card-desc">
              Aktivieren Sie dies, wenn Sie die Königin während der Kontrolle visuell bestätigt haben.
              Wenn Sie frische Eier, aber nicht die Königin selbst sehen, lassen Sie es deaktiviert — Eier sind nur indirekter Hinweis.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Königinnenfarbe</div>
            <div className="help-stat-card-desc">
              Internationale SICAMM-Farbkodierung nach Jahr. Weiß (Jahre die auf 1/6 enden), Gelb (2/7),
              Rot (3/8), Grün (4/9), Blau (5/0). Hilft Ihnen, das Alter der Königin zu verfolgen.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Schwarmzellen gesehen</div>
            <div className="help-stat-card-desc">
              Aktivieren Sie dies, wenn Sie Königinnenzellen für den Schwarm entdeckt haben. Dies ist eine Frühwarnung,
              dass das Volk innerhalb von Tagen schwärmen könnte.
            </div>
            <span className="help-stat-card-warn">Aktion erforderlich, wenn aktiviert</span>
          </div>
        </div>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, margin: '24px 0 12px', color: 'var(--text-primary)' }}>Population</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Brutrahmen</div>
            <div className="help-stat-card-desc">
              Anzahl der Waben mit Brut (Eier, Larven oder verdeckelte Zellen). Dies misst das Wachstumspotenzial des Volkes.
              Ein starkes, gesundes Volk in der Hauptsaison füllt typischerweise 7–9 Rahmen in einem Standard-Langstroth.
            </div>
            <div className="help-stat-card-desc">In den Apps tippst du die Zahl direkt an — 0 bis 10 als große Knöpfe, passend für Handschuhe. Ein zweiter Tipp auf die gewählte Zahl löscht sie wieder.</div>
            <span className="help-stat-card-good">Gut (Frühling/Sommer): 6–9 Rahmen</span>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Honigrahmen</div>
            <div className="help-stat-card-desc">
              Anzahl der Waben mit eingelagertem Honig. Wichtig für die Überwachung der Wintervorräte.
              Ein Volk benötigt etwa 15–20 kg Honig, um einen kalten Winter zu überleben.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Volksstärke</div>
            <div className="help-stat-card-desc">
              Ihr Gesamteindruck, wie stark das Volk ist: Schwach, Mittel oder Stark. Nützlich, wenn Sie die relative Population verfolgen möchten, ohne einzelne Rahmen zu zählen.
            </div>
          </div>
        </div>

        <h3 style={{ fontSize: '.95rem', fontWeight: 700, margin: '24px 0 12px', color: 'var(--text-primary)' }}>Gewicht &amp; Behandlung</h3>
        <div className="help-stat-grid">
          <div className="help-stat-card">
            <div className="help-stat-card-name">Gewicht (kg)</div>
            <div className="help-stat-card-desc">
              Gesamtgewicht des Bienenstocks von einer Bienenwaage. Das Gewicht über Zeit zu verfolgen zeigt
              Trachtflüsse und Verbrauch der Wintervorräte, ohne den Stock zu öffnen.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Durchgeführte Behandlung</div>
            <div className="help-stat-card-desc">
              Freitextfeld zur Notiz einer Varroa-Behandlung, eines Antibiotikums oder anderer verwendeter Medikamente.
              Das Führen von Behandlungsaufzeichnungen ist in vielen Ländern gesetzlich vorgeschrieben.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Fütterung erfolgt</div>
            <div className="help-stat-card-desc">
              Kontrollkästchen zur Aufzeichnung, dass Sie das Volk gefüttert haben. Verwenden Sie das Notizfeld, um Art und Menge anzugeben.
            </div>
          </div>
          <div className="help-stat-card">
            <div className="help-stat-card-name">Fütterungsart</div>
            <div className="help-stat-card-desc">
              Was Sie gefüttert haben: Zuckersirup, Fondant, Pollenersatz usw.
            </div>
          </div>
        </div>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Tipps</h2>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Beurteilen Sie den Varroa-Befall immer auf dieselbe Weise (gleiche Probenmethode, gleiche Grenzen), damit das Trenddiagramm über alle Kontrollen hinweg vergleichbar ist.</p>
        </div>
        <div className="help-callout tip">
          <i className="fas fa-lightbulb" />
          <p>Auch eine Teilinspektion (nur Stimmung und Brutrahmen) ist wertvoll. Konsistente Teileinträge sind besser als perfekte Einträge, die nur einmal im Jahr erfolgen.</p>
        </div>
      </section>
    </>
  );
}
