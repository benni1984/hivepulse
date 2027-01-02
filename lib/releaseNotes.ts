// Release notes and the full list of features. Every text carries all five site locales; the page
// (app/[locale]/release-notes/page.tsx) picks the one matching the current locale. The apps open this
// page from Settings, so what is written here is what beekeepers read on every platform.

export type ReleaseLocale = 'en' | 'de' | 'fr' | 'es' | 'pl';
export type Localized = Record<ReleaseLocale, string>;
export type ReleaseKind = 'added' | 'changed' | 'fixed';

export interface ReleaseItem {
  kind: ReleaseKind;
  text: Localized;
}

export interface Release {
  /** ISO date, YYYY-MM-DD */
  date: string;
  title: Localized;
  items: ReleaseItem[];
}

export interface FeatureGroup {
  id: string;
  title: Localized;
  items: Localized[];
}

function t(en: string, de: string, fr: string, es: string, pl: string): Localized {
  return { en, de, fr, es, pl };
}

export function pick(text: Localized, locale: string): string {
  return text[locale as ReleaseLocale] ?? text.en;
}

/** Newest first. */
export const RELEASES: Release[] = [
  {
    date: '2027-01-03',
    title: t(
      'Change inspections without a signal',
      'Kontrollen ohne Netz ändern',
      'Modifier les visites sans réseau',
      'Cambiar revisiones sin cobertura',
      'Zmieniaj przeglądy bez zasięgu',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Both apps now let you change and delete inspections without a signal; it is uploaded later. This includes inspections still waiting to be uploaded. If two people changed the same field, you decide which value counts.',
          'In beiden Apps kannst du Kontrollen jetzt auch ohne Netz ändern und löschen; übertragen wird später. Das gilt auch für Kontrollen, die noch auf den Upload warten. Haben zwei dasselbe Feld geändert, entscheidest du, welcher Wert gilt.',
          'Les deux applications permettent désormais de modifier et supprimer des visites sans réseau ; l’envoi se fait plus tard. Cela vaut aussi pour les visites encore en attente d’envoi. Si deux personnes ont changé le même champ, vous décidez quelle valeur compte.',
          'Las dos apps permiten ahora cambiar y borrar revisiones sin cobertura; se suben más tarde. Esto incluye las revisiones que aún están pendientes de subir. Si dos personas cambiaron el mismo campo, tú decides qué valor vale.',
          'W obu aplikacjach można teraz zmieniać i usuwać przeglądy bez zasięgu; zostaną wysłane później. Dotyczy to też przeglądów, które jeszcze czekają na przesłanie. Jeśli dwie osoby zmieniły to samo pole, Ty decydujesz, która wartość obowiązuje.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Android: editing an inspection now shows what is stored instead of an empty form.',
          'Android: Beim Bearbeiten einer Kontrolle steht jetzt das Gespeicherte im Formular statt eines leeren Formulars.',
          'Android : la modification d’une visite affiche maintenant les données enregistrées au lieu d’un formulaire vide.',
          'Android: al editar una revisión ahora se ve lo guardado en lugar de un formulario vacío.',
          'Android: przy edycji przeglądu formularz pokazuje teraz zapisane dane zamiast być pusty.',
        ),
      },
    ],
  },
  {
    date: '2027-01-02',
    title: t(
      'Not uploaded, not lost',
      'Nicht übertragen, nicht verloren',
      'Non envoyé, non perdu',
      'Sin subir, pero no perdido',
      'Niewysłane, ale nie stracone',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'If the server does not accept an inspection recorded without a signal, both apps now say so above the apiary list: look at it, send it again or discard it.',
          'Nimmt der Server eine ohne Netz erfasste Kontrolle nicht an, sagen beide Apps das jetzt über der Liste der Bienenstände: ansehen, erneut senden oder verwerfen.',
          'Si le serveur n’accepte pas une visite saisie sans réseau, les deux applications l’indiquent désormais au-dessus de la liste des ruchers : consultez-la, renvoyez-la ou supprimez-la.',
          'Si el servidor no acepta una revisión anotada sin cobertura, las dos apps lo dicen ahora encima de la lista de colmenares: mírala, envíala de nuevo o descártala.',
          'Jeśli serwer nie przyjmie przeglądu zapisanego bez zasięgu, obie aplikacje informują o tym nad listą pasiek: można go obejrzeć, wysłać ponownie lub odrzucić.',
        ),
      },
    ],
  },
  {
    date: '2027-01-01',
    title: t(
      'Your records without a signal',
      'Deine Daten auch ohne Netz',
      'Vos données même sans réseau',
      'Tus datos también sin cobertura',
      'Twoje dane także bez zasięgu',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'At the apiary, both apps now show your apiaries, hives, inspections, treatments, move history and home screen without a signal, as of the last sync.',
          'Am Bienenstand zeigen beide Apps jetzt auch ohne Netz deine Bienenstände, Völker, Kontrollen, Behandlungen, den Umzugsverlauf und die Startseite, mit dem Stand des letzten Abgleichs.',
          'Au rucher, les deux applications affichent désormais sans réseau vos ruchers, ruches, visites, traitements, l’historique des déplacements et l’accueil, à jour de la dernière synchronisation.',
          'En el colmenar, las dos apps muestran ahora sin cobertura tus colmenares, colmenas, revisiones, tratamientos, el historial de traslados y la pantalla de inicio, según la última sincronización.',
          'Na pasiece obie aplikacje pokazują teraz bez zasięgu pasieki, rodziny, przeglądy, zabiegi, historię przewozów i ekran główny, według stanu z ostatniej synchronizacji.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'When your session expires, the apps no longer send you back to the sign-in screen: you keep reading and recording, and sign in again when it suits you.',
          'Läuft deine Anmeldung ab, werfen dich die Apps nicht mehr auf die Anmeldeseite: Du liest und erfasst weiter und meldest dich an, wenn es passt.',
          'Quand votre session expire, les applications ne vous renvoient plus à la connexion : vous continuez à consulter et à saisir, et vous reconnectez quand cela vous convient.',
          'Cuando caduca tu sesión, las apps ya no te devuelven a la pantalla de acceso: sigues consultando y anotando, e inicias sesión cuando te venga bien.',
          'Gdy sesja wygaśnie, aplikacje nie odsyłają już do ekranu logowania: nadal przeglądasz i zapisujesz, a zalogujesz się, kiedy ci wygodnie.',
        ),
      },
    ],
  },
  {
    date: '2026-12-31',
    title: t(
      'A truer Varroa chart',
      'Genaueres Varroa-Diagramm',
      'Un graphique Varroa plus fidèle',
      'Un gráfico de varroa más fiel',
      'Dokładniejszy wykres warrozy',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'On the website, the line in the Varroa chart no longer dips below the values you recorded.',
          'Auf der Website läuft die Linie im Varroa-Diagramm nicht mehr unter die erfassten Werte.',
          'Sur le site web, la courbe Varroa ne descend plus sous les valeurs que vous avez saisies.',
          'En la web, la línea del gráfico de varroa ya no baja por debajo de los valores registrados.',
          'Na stronie linia na wykresie warrozy nie schodzi już poniżej zapisanych wartości.',
        ),
      },
    ],
  },
  {
    date: '2026-12-30',
    title: t(
      'Faster start, nothing lost offline',
      'Schnellerer Start, offline geht nichts verloren',
      'Démarrage plus rapide, rien de perdu hors ligne',
      'Inicio más rápido y nada se pierde sin conexión',
      'Szybszy start, nic nie ginie offline',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'Reminders now pop up on the phone, also while the app is open, and the Android app asks for the permission to notify you.',
          'Erinnerungen erscheinen jetzt als Einblendung, auch bei geöffneter App, und die Android-App fragt nach der Erlaubnis für Benachrichtigungen.',
          'Les rappels s’affichent désormais à l’écran, même quand l’application est ouverte, et l’application Android demande l’autorisation de vous notifier.',
          'Los recordatorios ahora aparecen en pantalla, también con la app abierta, y la app de Android pide permiso para notificarte.',
          'Przypomnienia wyświetlają się teraz na ekranie, także przy otwartej aplikacji, a aplikacja na Androida prosi o zgodę na powiadomienia.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The apps now show the apiary list stored on your phone right away and update it in the background. You no longer wait behind a spinner each time you open the app.',
          'Die Apps zeigen jetzt sofort die auf deinem Handy gespeicherte Standliste und aktualisieren sie im Hintergrund. Du wartest nicht mehr bei jedem Öffnen auf den Spinner.',
          'Les applications affichent immédiatement la liste des ruchers enregistrée sur votre téléphone et la mettent à jour en arrière-plan. Vous n’attendez plus à chaque ouverture.',
          'Las apps muestran enseguida la lista de colmenares guardada en tu teléfono y la actualizan en segundo plano. Ya no tienes que esperar cada vez que abres la app.',
          'Aplikacje od razu pokazują listę pasiek zapisaną w telefonie i aktualizują ją w tle. Nie czekasz już przy każdym otwarciu.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'An inspection waiting to upload is no longer dropped when the server has a fault or your session has expired. It is removed only once the server has it.',
          'Eine Kontrolle, die auf das Hochladen wartet, geht bei einem Serverfehler oder abgelaufener Anmeldung nicht mehr verloren. Sie wird erst entfernt, wenn der Server sie hat.',
          'Une visite en attente d’envoi n’est plus perdue en cas de panne du serveur ou de session expirée. Elle n’est retirée qu’une fois reçue par le serveur.',
          'Una revisión pendiente de envío ya no se pierde si el servidor falla o tu sesión ha caducado. Solo se quita cuando el servidor la tiene.',
          'Przegląd czekający na wysłanie nie przepada już przy błędzie serwera ani po wygaśnięciu sesji. Znika dopiero, gdy serwer go otrzyma.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Deleting your account in the app now also removes the data stored on the phone for offline use.',
          'Wer das Konto in der App löscht, entfernt damit auch die für unterwegs gespeicherten Daten auf dem Handy.',
          'Supprimer votre compte dans l’application efface désormais aussi les données gardées sur le téléphone pour le hors-ligne.',
          'Al eliminar la cuenta en la app ahora se borran también los datos guardados en el teléfono para usarla sin conexión.',
          'Usunięcie konta w aplikacji usuwa teraz także dane zapisane w telefonie do pracy bez zasięgu.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'An inspection reminder that could not be delivered no longer counts as sent; the next run tries again.',
          'Eine Kontrollerinnerung, die nicht zugestellt werden konnte, zählt nicht mehr als verschickt; der nächste Lauf versucht es erneut.',
          'Un rappel de visite qui n’a pas pu être distribué ne compte plus comme envoyé ; il est renvoyé au passage suivant.',
          'Un recordatorio de revisión que no se pudo entregar ya no cuenta como enviado; se vuelve a intentar en la siguiente ronda.',
          'Przypomnienie o przeglądzie, którego nie udało się dostarczyć, nie liczy się już jako wysłane; kolejne uruchomienie spróbuje ponownie.',
        ),
      },
    ],
  },
  {
    date: '2026-12-29',
    title: t(
      'Reminder season made clear',
      'Erinnerungs-Saison verständlicher',
      'Saison des rappels plus claire',
      'Temporada de recordatorios más clara',
      'Czytelniejszy sezon przypomnień',
    ),
    items: [
      {
        kind: 'changed',
        text: t(
          'Inspection reminders have an “all year” switch, and a line spells out in which months you will be reminded.',
          'Die Kontrollerinnerungen haben einen Schalter „Ganzjährig“, und eine Zeile nennt, in welchen Monaten erinnert wird.',
          'Les rappels de visite ont un interrupteur « toute l’année », et une ligne indique les mois concernés.',
          'Los recordatorios de revisión tienen un interruptor «todo el año», y una línea indica en qué meses llegan.',
          'Przypomnienia o przeglądzie mają przełącznik „cały rok”, a jeden wiersz mówi, w których miesiącach przychodzą.',
        ),
      },
    ],
  },
  {
    date: '2026-12-28',
    title: t(
      'Sharing: a clearer message',
      'Teilen: verständlichere Meldung',
      'Partage : un message plus clair',
      'Compartir: un mensaje más claro',
      'Udostępnianie: jaśniejszy komunikat',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'Inviting somebody without the supporter subscription now says what is missing and where to find it.',
          'Wer ohne Supporter-Abo jemanden einlädt, erfährt jetzt, was fehlt und wo man es findet.',
          'Inviter sans l’abonnement Supporter indique désormais ce qui manque et où le trouver.',
          'Al invitar sin la suscripción Supporter, ahora se indica qué falta y dónde encontrarlo.',
          'Zaproszenie bez abonamentu Supporter mówi teraz, czego brakuje i gdzie to znaleźć.',
        ),
      },
    ],
  },
  {
    date: '2026-12-27',
    title: t(
      'Invoices: your own numbering and VAT rate',
      'Rechnungen: eigene Nummerierung und eigener MwSt.-Satz',
      'Factures : votre numérotation et votre taux de TVA',
      'Facturas: tu numeración y tu tipo de IVA',
      'Faktury: własna numeracja i stawka VAT',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Choose how your invoice numbers look: prefix, starting again each year or running on, the number of digits and the first number. And type the VAT rate yourself; any rate the French e-invoicing rules accept is possible, and a 0 % line asks for the reason. Numbers follow the dates: an invoice cannot be dated before your last one.',
          'Lege fest, wie deine Rechnungsnummern aussehen: Präfix, jedes Jahr neu oder durchlaufend, Stellenzahl und erste Nummer. Und tippe den MwSt.-Satz selbst ein; jeder von den französischen E-Rechnungsregeln zugelassene Satz geht, eine Position mit 0 % fragt nach dem Grund. Die Nummern folgen den Daten: Vor deine letzte Rechnung lässt sich nicht datieren.',
          'Choisissez la forme de vos numéros de facture : préfixe, reprise chaque année ou suite continue, nombre de chiffres et premier numéro. Et saisissez vous-même le taux de TVA : tout taux accepté par les règles françaises de facturation électronique est possible, et une ligne à 0 % demande le motif. Les numéros suivent les dates : une facture ne peut pas être datée avant la dernière.',
          'Elige cómo son tus números de factura: prefijo, empezar cada año o correlativa, número de cifras y primer número. Y escribe tú el tipo de IVA: vale cualquier tipo admitido por las reglas francesas de factura electrónica, y una línea al 0 % pide el motivo. Los números siguen las fechas: una factura no puede fecharse antes de la última.',
          'Wybierz wygląd numerów faktur: prefiks, od nowa co roku albo ciągle, liczbę cyfr i pierwszy numer. Stawkę VAT wpisujesz sam: możliwa jest każda stawka dopuszczona przez francuskie zasady e-faktur, a pozycja 0 % pyta o podstawę zwolnienia. Numery idą zgodnie z datami: faktury nie można datować przed ostatnią.',
        ),
      },
    ],
  },
  {
    date: '2026-12-17',
    title: t(
      'News in the apps',
      'Neuigkeiten in den Apps',
      'Les actualités dans les apps',
      'Novedades en las apps',
      'Aktualności w aplikacjach',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'The news from the website now appear in the Android and iPhone apps too: Settings → News, in your language, with a mark for what you have not read yet. Important announcements also show once above the list of apiaries.',
          'Die News von der Webseite gibt es jetzt auch in der Android- und iPhone-App: Einstellungen → Neuigkeiten, in deiner Sprache, mit einer Markierung für Ungelesenes. Wichtige Mitteilungen erscheinen außerdem einmal über der Liste der Bienenstände.',
          'Les actualités du site sont maintenant aussi dans les apps Android et iPhone : Réglages → Actualités, dans votre langue, avec une marque pour ce que vous n’avez pas encore lu. Les annonces importantes s’affichent aussi une fois au-dessus de la liste des ruchers.',
          'Las novedades de la web ya están también en las apps de Android e iPhone: Ajustes → Novedades, en tu idioma, con una marca para lo que aún no has leído. Los avisos importantes aparecen además una vez sobre la lista de colmenares.',
          'Aktualności ze strony są teraz także w aplikacjach na Androida i iPhone’a: Ustawienia → Aktualności, w Twoim języku, ze znacznikiem nieprzeczytanych. Ważne komunikaty pojawiają się też raz nad listą pasiek.',
        ),
      },
    ],
  },
  {
    date: '2026-12-17',
    title: t(
      'The menu stays with you',
      'Das Menü bleibt bei dir',
      'Le menu reste avec vous',
      'El menú te acompaña',
      'Menu zawsze pod ręką',
    ),
    items: [
      {
        kind: 'changed',
        text: t(
          'When you are signed in, the left-hand menu is now on every page of the website – live map, hornet tracker, news, help – not only inside the dashboard. Its sections are easier to tell apart.',
          'Wenn du angemeldet bist, steht das linke Menü jetzt auf jeder Seite der Website – Live-Karte, Hornissen-Tracker, Neuigkeiten, Hilfe – und nicht nur im Dashboard. Die Bereiche sind besser zu unterscheiden.',
          'Une fois connecté, le menu de gauche apparaît sur chaque page du site – carte en direct, suivi du frelon asiatique, actualités, aide – et plus seulement dans le tableau de bord. Ses sections se distinguent mieux.',
          'Con la sesión iniciada, el menú de la izquierda aparece en todas las páginas del sitio – mapa en vivo, rastreador de avispa asiática, noticias, ayuda – y no solo en el panel. Sus secciones se distinguen mejor.',
          'Po zalogowaniu menu po lewej jest na każdej stronie serwisu – mapa na żywo, tropiciel szerszenia azjatyckiego, aktualności, pomoc – a nie tylko w panelu. Sekcje są lepiej widoczne.',
        ),
      },
    ],
  },
  {
    date: '2026-12-16',
    title: t(
      'Small fixes',
      'Kleine Korrekturen',
      'Petites corrections',
      'Pequeñas correcciones',
      'Drobne poprawki',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'The list of apiaries says “1 hive” for a single hive.',
          'Die Liste der Bienenstände schreibt bei einem Volk „1 Volk“.',
          'La liste des ruchers indique « 1 ruche » pour une seule ruche.',
          'La lista de colmenares dice «1 colmena» cuando hay una sola.',
          'Lista pasiek poprawnie pokazuje liczbę przy jednej rodzinie.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Android: the health map opens on the region that has data, the move history shows dates in your format, and long tab names are no longer cut off.',
          'Android: Die Gesundheitskarte öffnet bei der Region mit Daten, die Wanderhistorie zeigt das Datum im gewohnten Format, und lange Tab-Namen werden nicht mehr abgeschnitten.',
          'Android : la carte de santé s’ouvre sur la région qui a des données, l’historique des déplacements affiche les dates dans votre format et les longs noms d’onglets ne sont plus coupés.',
          'Android: el mapa de salud se abre en la región con datos, el historial de traslados muestra las fechas en tu formato y los nombres largos de las pestañas ya no se cortan.',
          'Android: mapa zdrowia otwiera się na regionie z danymi, historia przeniesień pokazuje daty w Twoim formacie, a długie nazwy kart nie są już obcinane.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'iPad: the title above the list of apiaries is shown in full.',
          'iPad: Die Überschrift über der Liste der Bienenstände ist vollständig zu lesen.',
          'iPad : le titre au-dessus de la liste des ruchers s’affiche en entier.',
          'iPad: el título sobre la lista de colmenares se ve completo.',
          'iPad: tytuł nad listą pasiek jest widoczny w całości.',
        ),
      },
    ],
  },
  {
    date: '2026-12-13',
    title: t(
      'HivePulse on tablets',
      'HivePulse auf dem Tablet',
      'HivePulse sur tablette',
      'HivePulse en la tableta',
      'HivePulse na tablecie',
    ),
    items: [
      {
        kind: 'changed',
        text: t(
          'On tablets and in wide windows the content of every screen now stays in a readable, centred column instead of stretching to the edges. The camera and the maps still use the whole screen. On a phone nothing changes.',
          'Auf Tablets und in breiten Fenstern bleibt der Inhalt jedes Bildschirms jetzt in einer gut lesbaren, zentrierten Spalte, statt bis an die Ränder zu laufen. Kamera und Karten nutzen weiter den ganzen Bildschirm. Auf dem Handy ändert sich nichts.',
          'Sur tablette et dans les fenêtres larges, le contenu de chaque écran reste désormais dans une colonne lisible et centrée au lieu de s’étirer jusqu’aux bords. L’appareil photo et les cartes occupent toujours tout l’écran. Sur un téléphone, rien ne change.',
          'En tabletas y en ventanas anchas, el contenido de cada pantalla se queda ahora en una columna legible y centrada en lugar de estirarse hasta los bordes. La cámara y los mapas siguen usando toda la pantalla. En el móvil no cambia nada.',
          'Na tabletach i w szerokich oknach treść każdego ekranu zostaje teraz w czytelnej, wyśrodkowanej kolumnie, zamiast rozciągać się do krawędzi. Aparat i mapy nadal zajmują cały ekran. Na telefonie nic się nie zmienia.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Android tablets: from 840 dp wide the five places sit in a rail on the left instead of the bottom bar. On the iPad the tab row stays along the top, where iPadOS puts it.',
          'Android-Tablets: ab 840 dp Breite stehen die fünf Orte in einer Leiste links statt in der unteren Leiste. Auf dem iPad bleibt die Tab-Leiste oben, dort setzt sie iPadOS hin.',
          'Tablettes Android : à partir de 840 dp de large, les cinq endroits se trouvent dans une barre à gauche au lieu de la barre du bas. Sur l’iPad, la rangée d’onglets reste en haut, là où iPadOS la place.',
          'Tabletas Android: desde 840 dp de ancho los cinco lugares están en una barra a la izquierda en lugar de la barra inferior. En el iPad la fila de pestañas se queda arriba, donde la coloca iPadOS.',
          'Tablety z Androidem: od 840 dp szerokości pięć miejsc znajduje się na pasku po lewej zamiast na dolnym pasku. Na iPadzie rząd kart zostaje u góry, tam umieszcza go iPadOS.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'On a wide tablet (Android and iPad) the apiary you tap opens beside the list instead of replacing it. Delete the open apiary and the right side goes back to “Choose an apiary”.',
          'Auf einem breiten Tablet (Android und iPad) öffnet sich der angetippte Bienenstand neben der Liste, statt sie zu ersetzen. Löschst du den geöffneten Bienenstand, springt die rechte Seite zurück auf „Wähle einen Bienenstand“.',
          'Sur une grande tablette (Android et iPad), le rucher touché s’ouvre à côté de la liste au lieu de la remplacer. Si vous supprimez le rucher ouvert, la partie droite revient à « Choisissez un rucher ».',
          'En una tableta ancha (Android e iPad), el colmenar que tocas se abre junto a la lista en lugar de sustituirla. Si eliminas el colmenar abierto, la parte derecha vuelve a «Elige un colmenar».',
          'Na szerokim tablecie (Android i iPad) dotknięta pasieka otwiera się obok listy, zamiast ją zastępować. Jeśli usuniesz otwartą pasiekę, prawa strona wraca do „Wybierz pasiekę”.',
        ),
      },
    ],
  },
  {
    date: '2026-12-12',
    title: t(
      'Hornet photos can be reported',
      'Hornissenfotos lassen sich beanstanden',
      'Les photos de frelons peuvent être signalées',
      'Las fotos de avispones se pueden denunciar',
      'Zdjęcia szerszeni można zgłaszać',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Every photo in the hornet community now has a “Report photo” link, on the website, iPhone and Android. A photo that three different people report disappears from the list until an admin has looked at it.',
          'Unter jedem Foto der Hornissen-Community gibt es jetzt „Foto beanstanden“, auf der Webseite, dem iPhone und Android. Ein Foto, das drei verschiedene Personen beanstanden, verschwindet aus der Liste, bis ein Admin es geprüft hat.',
          'Chaque photo de la communauté des frelons a désormais un lien « Signaler la photo », sur le site, l’iPhone et Android. Une photo signalée par trois personnes différentes disparaît de la liste jusqu’à ce qu’un administrateur l’ait examinée.',
          'Cada foto de la comunidad de avispones tiene ahora un enlace «Denunciar la foto», en la web, el iPhone y Android. Una foto denunciada por tres personas distintas desaparece de la lista hasta que un administrador la revise.',
          'Każde zdjęcie we wspólnocie szerszeni ma teraz link „Zgłoś zdjęcie”, na stronie, iPhonie i Androidzie. Zdjęcie zgłoszone przez trzy różne osoby znika z listy, dopóki nie sprawdzi go administrator.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'iPhone: the “use my location” button on the hornet report form now waits for the position instead of doing nothing.',
          'iPhone: der Knopf „Meinen Standort verwenden“ im Hornissen-Meldeformular wartet jetzt auf die Position, statt nichts zu tun.',
          'iPhone : le bouton « Utiliser ma position » du formulaire de signalement attend désormais la position au lieu de ne rien faire.',
          'iPhone: el botón «Usar mi ubicación» del formulario de aviso espera ahora la posición en lugar de no hacer nada.',
          'iPhone: przycisk „Użyj mojej lokalizacji” w formularzu zgłoszenia czeka teraz na pozycję, zamiast nic nie robić.',
        ),
      },
    ],
  },
  {
    date: '2026-12-12',
    title: t(
      'See the last visit before you start',
      'Die letzte Kontrolle im Blick, bevor du anfängst',
      'La dernière visite sous les yeux avant de commencer',
      'La última revisión a la vista antes de empezar',
      'Ostatni przegląd na oku, zanim zaczniesz',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Scan the QR code and the hive page now opens with a “Last visit” card: date, queen seen, brood, mood, varroa and your note from last time.',
          'Nach dem Scan zeigt die Stockseite oben die Karte „Letzte Kontrolle“: Datum, Königin gesehen, Brut, Stimmung, Varroa und deine Notiz vom letzten Mal.',
          'Après le scan, la page de la ruche s’ouvre avec une carte « Dernière visite » : date, reine vue, couvain, humeur, varroa et votre note de la dernière fois.',
          'Tras escanear, la página de la colmena se abre con una tarjeta «Última revisión»: fecha, reina vista, cría, ánimo, varroa y tu nota de la vez anterior.',
          'Po zeskanowaniu strona rodziny otwiera się z kartą „Ostatni przegląd”: data, matka widziana, czerw, temperament, Varroa i twoja notatka z ostatniego razu.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'While you record a new inspection, swipe sideways (or tap the switch at the top) to read the earlier visits, then swipe back. Nothing you entered is lost.',
          'Während du eine neue Kontrolle erfasst, wischst du zur Seite (oder tippst oben auf den Umschalter), um die früheren Kontrollen zu lesen, und wischst zurück. Nichts von deinen Eingaben geht verloren.',
          'Pendant que vous saisissez une nouvelle visite, glissez sur le côté (ou touchez le sélecteur en haut) pour lire les visites précédentes, puis revenez. Rien de ce que vous avez saisi n’est perdu.',
          'Mientras anotas una revisión nueva, desliza hacia un lado (o toca el selector de arriba) para leer las revisiones anteriores y vuelve. No se pierde nada de lo que escribiste.',
          'Podczas zapisu nowego przeglądu przesuń palcem w bok (albo dotknij przełącznika u góry), aby przeczytać poprzednie przeglądy, i wróć. Nic z tego, co wpisałeś, nie zginie.',
        ),
      },
    ],
  },
  {
    date: '2026-12-11',
    title: t(
      'HivePulse is in the App Store',
      'HivePulse ist im App Store',
      'HivePulse est sur l’App Store',
      'HivePulse está en la App Store',
      'HivePulse jest w App Store',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'The iPhone and iPad app is now in the App Store, free to download. No TestFlight and no invitation: search for HivePulse or use the button on our home page. Sign in with the account you already have and your apiaries are there. The Android app is still being tested and follows on Google Play.',
          'Die App für iPhone und iPad ist jetzt im App Store und kostenlos. Ohne TestFlight und ohne Einladung: such nach HivePulse oder nimm den Knopf auf unserer Startseite. Melde dich mit deinem bisherigen Konto an, und deine Bienenstände sind da. Die Android-App wird noch getestet und folgt bei Google Play.',
          'L’application iPhone et iPad est désormais sur l’App Store, en téléchargement gratuit. Sans TestFlight ni invitation : cherchez HivePulse ou utilisez le bouton de notre page d’accueil. Connectez-vous avec votre compte actuel et vos ruchers sont là. L’application Android est encore en test et suivra sur Google Play.',
          'La app para iPhone e iPad ya está en la App Store y es gratuita. Sin TestFlight ni invitación: busca HivePulse o usa el botón de nuestra página de inicio. Entra con tu cuenta de siempre y ahí están tus colmenares. La app de Android sigue en pruebas y llegará después a Google Play.',
          'Aplikacja na iPhone’a i iPada jest już w App Store i można ją pobrać za darmo. Bez TestFlight i bez zaproszenia: wyszukaj HivePulse albo użyj przycisku na naszej stronie głównej. Zaloguj się na swoje dotychczasowe konto, a pasieki już tam są. Aplikacja na Androida jest jeszcze testowana i trafi potem do Google Play.',
        ),
      },
    ],
  },
  {
    date: '2026-12-09',
    title: t(
      'Three things the apps got wrong',
      'Drei Dinge, die die Apps falsch gemacht haben',
      'Trois choses que les applications faisaient mal',
      'Tres cosas que las apps hacían mal',
      'Trzy rzeczy, które aplikacje robiły źle',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'In German, the two outer labels of the bottom bar broke across two lines and the first line was cut off at the screen edge: “Bienenstände” lost its last letter to a second line on the left, “Einstellungen” did the same on the right. Every label now stays on one line, shortened with an ellipsis where a word is longer than its tab. The words themselves are unchanged — both apps are held to the same wording on purpose.',
          'Auf Deutsch brachen die beiden äußeren Beschriftungen der unteren Leiste auf zwei Zeilen um, und die erste Zeile war am Bildschirmrand abgeschnitten: „Bienenstände“ verlor links seinen letzten Buchstaben an eine zweite Zeile, „Einstellungen“ rechts genauso. Jede Beschriftung bleibt jetzt auf einer Zeile und wird mit Auslassungspunkten gekürzt, wo ein Wort länger ist als sein Reiter. An den Worten selbst ändert sich nichts — beide Apps sind mit Vorsatz auf denselben Wortlaut festgelegt.',
          'En allemand, les deux libellés extêmes de la barre du bas se coupaient sur deux lignes et la première était tronquée au bord de l’écran : « Bienenstände » perdait sa dernière lettre à gauche, « Einstellungen » de même à droite. Chaque libellé tient désormais sur une ligne, abrégé par des points de suspension là où un mot dépasse son onglet. Les mots eux-mêmes ne changent pas — les deux applications sont tenues au même vocabulaire à dessein.',
          'En alemán, las dos etiquetas exteriores de la barra inferior se partían en dos líneas y la primera quedaba cortada en el borde de la pantalla: «Bienenstände» perdía su última letra a la izquierda y «Einstellungen» lo mismo a la derecha. Ahora cada etiqueta se queda en una línea y se acorta con puntos suspensivos donde una palabra es más larga que su pestaña. Las palabras no cambian — las dos apps se mantienen con el mismo texto a propósito.',
          'W niemieckim dwie skrajne etykiety dolnego paska łamały się na dwie linie, a pierwsza była ucinana przy krawędzi ekranu: „Bienenstände” traciło po lewej ostatnią literę, „Einstellungen” po prawej tak samo. Każda etykieta zostaje teraz w jednej linii i jest skracana wielokropkiem tam, gdzie słowo jest dłuższe niż jego zakładka. Same słowa się nie zmieniają — obie aplikacje są celowo trzymane przy tym samym brzmieniu.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Settings, and any other screen, could sit on its loading spinner for good — on a working connection, with nothing failing and nothing to report. When the stored access token had expired overnight, the app renewed it from inside a request that was still running, and it can only run five of those at once; with five screens asking at the same time, all five were waiting for renewals that could never start. Nothing timed out, because nothing had been given a deadline. The renewal now runs outside that limit, a request is retried once rather than up to twenty times, and no call may take longer than a minute — after which the cached apiaries and hives are shown rather than an empty screen.',
          'Die Einstellungen — und jeder andere Bildschirm — konnten endlos auf dem Ladekreis stehen, bei funktionierender Verbindung, ohne Fehler und ohne Meldung. War das gespeicherte Zugangstoken über Nacht abgelaufen, erneuerte die App es aus einer Anfrage heraus, die noch lief — und davon kann sie nur fünf gleichzeitig laufen lassen; fragten fünf Bildschirme zur selben Zeit, warteten alle fünf auf Erneuerungen, die nie starten konnten. Es lief auch nichts ab, weil nichts eine Frist hatte. Die Erneuerung läuft jetzt außerhalb dieser Grenze, eine Anfrage wird einmal wiederholt statt bis zu zwanzigmal, und keine Anfrage darf länger als eine Minute dauern — danach erscheinen die gespeicherten Bienenstände und Völker statt eines leeren Bildschirms.',
          'Les réglages — et n’importe quel autre écran — pouvaient rester indéfiniment sur l’indicateur de chargement, avec une connexion qui marchait, sans échec et sans message. Quand le jeton d’accès stocké avait expiré pendant la nuit, l’application le renouvelait depuis une requête encore en cours — et elle n’en exécute que cinq à la fois ; avec cinq écrans qui demandaient en même temps, les cinq attendaient des renouvellements qui ne pouvaient jamais démarrer. Rien n’expirait non plus, puisque rien n’avait de délai. Le renouvellement se fait désormais hors de cette limite, une requête est retentée une fois et non jusqu’à vingt, et aucun appel ne peut dépasser une minute — après quoi les ruchers et ruches en cache s’affichent au lieu d’un écran vide.',
          'Los ajustes — y cualquier otra pantalla — podían quedarse para siempre en el indicador de carga, con una conexión que funcionaba, sin fallos y sin nada que informar. Si el token de acceso guardado había caducado durante la noche, la app lo renovaba desde dentro de una petición que aún estaba en curso — y solo puede tener cinco a la vez; con cinco pantallas preguntando al mismo tiempo, las cinco esperaban renovaciones que nunca podían empezar. Tampoco expiraba nada, porque nada tenía plazo. La renovación ocurre ahora fuera de ese límite, una petición se reintenta una vez y no hasta veinte, y ninguna llamada puede durar más de un minuto — después se muestran los colmenares y colmenas guardados en lugar de una pantalla vacía.',
          'Ustawienia — i każdy inny ekran — mogły stać na kółku wczytywania bez końca, przy działającym połączeniu, bez błędu i bez żadnego komunikatu. Jeśli zapisany token dostępu wygasł przez noc, aplikacja odnawiała go z wewnątrz żądania, które wciąż trwało — a takich może prowadzić tylko pięć naraz; gdy pytało pięć ekranów jednocześnie, wszystkie pięć czekało na odnowienia, które nigdy nie mogły się rozpocząć. Nic też nie wygasało, bo nic nie miało terminu. Odnowienie dzieje się teraz poza tym limitem, żądanie jest powtarzane raz, a nie do dwudziestu razy, i żadne wywołanie nie może trwać dłużej niż minutę — po czym pokazują się zapisane pasieki i rodziny, a nie pusty ekran.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'At the bottom left of the apiary list, “redeem invitation link” was a text link, and a text link is as wide as its language makes it — in German it ran into the amber “new apiary” button beside it. It is now a round amber button with an invitation icon, the same width in every language; the words live on as the label a screen reader reads. On the iPhone and on Android, as those two always change together.',
          'Unten links in der Bienenstandsliste stand „Einladungslink einlösen“ als Textlink, und ein Textlink ist so breit, wie seine Sprache ihn macht — auf Deutsch lief er in den bernsteinfarbenen Knopf „Neuer Bienenstand“ daneben hinein. Jetzt ist es ein runder bernsteinfarbener Knopf mit Einladungssymbol, in jeder Sprache gleich breit; die Worte leben als Beschriftung für die Vorlesefunktion weiter. Auf iPhone und Android, wie sich die beiden immer zusammen ändern.',
          'En bas à gauche de la liste des ruchers, « utiliser un lien d’invitation » était un lien texte, et un lien texte est aussi large que sa langue le fait — en allemand il empiétait sur le bouton ambre « nouveau rucher » à côté. C’est désormais un bouton ambre rond avec une icône d’invitation, de même largeur dans toutes les langues ; les mots subsistent comme libellé lu par un lecteur d’écran. Sur iPhone et sur Android, comme ces deux-là changent toujours ensemble.',
          'Abajo a la izquierda de la lista de colmenares, «canjear enlace de invitación» era un enlace de texto, y un enlace de texto es tan ancho como lo haga su idioma — en alemán se metía en el botón ámbar «nuevo colmenar» de al lado. Ahora es un botón ámbar redondo con un icono de invitación, del mismo ancho en todos los idiomas; las palabras siguen como la etiqueta que lee un lector de pantalla. En el iPhone y en Android, como esos dos cambian siempre juntos.',
          'W lewym dolnym narożniku listy pasiek „wykorzystaj link zaproszenia” było linkiem tekstowym, a link tekstowy jest tak szeroki, jak zrobi go jego język — po niemiecku wchodził w bursztynowy przycisk „nowa pasieka” obok. Teraz jest to okrągły bursztynowy przycisk z ikoną zaproszenia, o tej samej szerokości w każdym języku; słowa zostają jako etykieta, którą czyta czytnik ekranu. Na iPhone’ie i na Androidzie, jak te dwa zmieniają się zawsze razem.',
        ),
      },
    ],
  },
  {
    date: '2026-12-04',
    title: t(
      'Invoices for French sales, on the website',
      'Rechnungen für Verkäufe in Frankreich, auf der Webseite',
      'Des factures pour vos ventes en France, sur le site',
      'Facturas para ventas en Francia, en la web',
      'Faktury dla sprzedaży we Francji, w serwisie',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Dashboard → Invoices: write invoices and credit notes for the shop, the market or the cooperative you sell to, and download them as Factur-X, the PDF with the electronic invoice inside. Your company details and logo, customers and products (honey by jar size, wax, swarms) are saved once. It is for France only, and only on the website: an invoice is made at a desk, not in front of a hive.',
          'Dashboard → Rechnungen: Schreibe Rechnungen und Gutschriften für den Laden, den Markt oder die Genossenschaft, an die du verkaufst, und lade sie als Factur-X herunter, das PDF mit der elektronischen Rechnung darin. Deine Firmendaten und das Logo, Kunden und Produkte (Honig nach Glasgröße, Wachs, Schwärme) speicherst du einmal. Es gilt nur für Frankreich und nur auf der Webseite: Eine Rechnung schreibt man am Schreibtisch, nicht am Bienenstand.',
          'Tableau de bord → Factures : établissez des factures et des avoirs pour le magasin, le marché ou la coopérative à qui vous vendez, et téléchargez-les au format Factur-X, le PDF qui contient la facture électronique. Vos coordonnées et votre logo, vos clients et vos produits (miel par taille de pot, cire, essaims) sont enregistrés une fois. Uniquement pour la France, et uniquement sur le site : une facture se fait au bureau, pas devant la ruche.',
          'Panel → Facturas: escribe facturas y abonos para la tienda, el mercado o la cooperativa a la que vendes, y descárgalos como Factur-X, el PDF con la factura electrónica dentro. Los datos de tu empresa y el logo, los clientes y los productos (miel por tamaño de tarro, cera, enjambres) se guardan una vez. Solo para Francia y solo en la web: una factura se hace en el escritorio, no delante de la colmena.',
          'Panel → Faktury: wystawiaj faktury i faktury korygujące dla sklepu, targu lub spółdzielni, której sprzedajesz, i pobieraj je jako Factur-X, czyli PDF z elektroniczną fakturą w środku. Dane firmy i logo, klienci oraz produkty (miód według rozmiaru słoika, wosk, roje) zapisują się raz. Tylko dla Francji i tylko w serwisie: fakturę wystawia się przy biurku, nie przy ulu.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'HivePulse makes the file but does not send it: upload the PDF to your own approved e-invoicing platform or give it to your accountant. An issued invoice is never changed or deleted; a mistake is corrected with a credit note. A ZIP backup of everything can be downloaded and imported again.',
          'HivePulse erstellt die Datei, versendet sie aber nicht: Lade das PDF auf deiner eigenen zugelassenen Plattform für elektronische Rechnungen hoch oder gib es deiner Buchhaltung. Eine ausgestellte Rechnung wird nie geändert oder gelöscht; einen Fehler korrigiert eine Gutschrift. Eine ZIP-Sicherung von allem lässt sich herunterladen und wieder einspielen.',
          'HivePulse produit le fichier mais ne l’envoie pas : déposez le PDF sur votre propre plateforme agréée de facturation électronique ou remettez-le à votre comptable. Une facture émise n’est jamais modifiée ni supprimée ; une erreur se corrige par un avoir. Une sauvegarde ZIP de l’ensemble peut être téléchargée puis réimportée.',
          'HivePulse crea el archivo pero no lo envía: sube el PDF a tu propia plataforma homologada de facturación electrónica o entrégaselo a tu gestor. Una factura emitida nunca se modifica ni se borra; un error se corrige con un abono. Se puede descargar una copia de seguridad en ZIP de todo y volver a importarla.',
          'HivePulse tworzy plik, ale go nie wysyła: wgraj PDF na własną zatwierdzoną platformę faktur elektronicznych albo przekaż go księgowemu. Wystawionej faktury nigdy się nie zmienia ani nie usuwa; błąd poprawia faktura korygująca. Kopię zapasową wszystkiego w ZIP można pobrać i wczytać z powrotem.',
        ),
      },
    ],
  },
  {
    date: '2026-12-03',
    title: t(
      'The iPhone app runs on the iPad',
      'Die iPhone-App läuft auf dem iPad',
      'L’application iPhone fonctionne sur iPad',
      'La app de iPhone funciona en el iPad',
      'Aplikacja na iPhone’a działa na iPadzie',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'HivePulse now installs on an iPad from the App Store. It is the same app, not a second one: the same five tabs in the same order, the amber button at the bottom right, every screen where it is on the phone and the same words. iPadOS puts the tabs along the top of the window rather than the bottom \— Apple\’s placement, not a layout of ours. What changes is the room — a hive and its visits on a screen you can read at the kitchen table while the record for the year gets written.',
          'HivePulse lässt sich jetzt aus dem App Store auf einem iPad installieren. Es ist dieselbe App, keine zweite: dieselben fünf Reiter in derselben Reihenfolge, der bernsteinfarbene Knopf unten rechts, jeder Bildschirm da, wo er auf dem Telefon ist, dieselben Worte. Die Reiter setzt iPadOS oben an den Fensterrand statt unten \— Apples Platzierung, kein Layout von uns. Anders ist der Platz — ein Volk und seine Kontrollen auf einem Bildschirm, den man am Küchentisch lesen kann, während das Bestandsbuch fürs Jahr geschrieben wird.',
          'HivePulse s’installe désormais sur un iPad depuis l’App Store. C’est la même application, pas une seconde : les mêmes cinq onglets dans le même ordre, le bouton ambre en bas à droite, chaque écran là où il est sur le téléphone, les mêmes mots. iPadOS place les onglets en haut de la fenêtre et non en bas \— c’est le placement d’Apple, pas une mise en page de notre fait. Ce qui change, c’est la place — une ruche et ses visites sur un écran lisible à la table de la cuisine, pendant que le registre de l’année s’écrit.',
          'HivePulse ya se instala en un iPad desde la App Store. Es la misma aplicación, no una segunda: las mismas cinco pestañas en el mismo orden, el botón ámbar abajo a la derecha, cada pantalla donde está en el teléfono y las mismas palabras. iPadOS coloca las pestañas en la parte superior de la ventana y no abajo \— es la colocación de Apple, no una disposición nuestra. Lo que cambia es el espacio — una colmena y sus revisiones en una pantalla que se lee en la mesa de la cocina mientras se escribe el libro del año.',
          'HivePulse instaluje się teraz na iPadzie z App Store. To ta sama aplikacja, nie druga: te same pięć zakładek w tej samej kolejności, bursztynowy przycisk w prawym dolnym rogu, każdy ekran tam, gdzie w telefonie, te same słowa. Zakładki iPadOS umieszcza u góry okna, a nie u dołu \— to rozmieszczenie Apple\’a, nie nasz układ. Zmienia się miejsce — rodzina i jej przeglądy na ekranie, który da się czytać przy kuchennym stole, kiedy pisze się księgę na rok.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'A guided tour step that points at one of the five tabs now finds it on an iPad. The spotlight was worked out by splitting the bar’s width into five, which is where the buttons are on a phone; on an iPad they sit as a group in the middle of a bar as wide as the screen, so the first step of the hornet tour lit up empty chrome.',
          'Ein Tourschritt, der auf einen der fünf Reiter zeigt, findet ihn jetzt auch auf dem iPad. Der Lichtkegel wurde aus der Leistenbreite geteilt durch fünf berechnet — da sitzen die Knöpfe auf dem Telefon; auf dem iPad stehen sie als Gruppe in der Mitte einer bildschirmbreiten Leiste, und so leuchtete der erste Schritt der Hornissen-Tour auf leere Leiste.',
          'Une étape de visite qui pointe l’un des cinq onglets le trouve maintenant sur iPad. Le halo était calculé en divisant la largeur de la barre par cinq — c’est là que sont les boutons sur un téléphone ; sur iPad ils forment un groupe au milieu d’une barre large comme l’écran, et la première étape de la visite frelons éclairait donc du vide.',
          'Un paso de tour que señala una de las cinco pestañas ahora la encuentra en el iPad. El foco se calculaba dividiendo el ancho de la barra entre cinco — ahí están los botones en un teléfono; en el iPad forman un grupo en el centro de una barra tan ancha como la pantalla, así que el primer paso del tour de avispas iluminaba barra vacía.',
          'Krok przewodnika wskazujący jedną z pięciu zakładek znajduje ją teraz na iPadzie. Światło wyliczano, dzieląc szerokość paska na pięć — tam są przyciski w telefonie; na iPadzie stoją grupą w środku paska szerokiego jak ekran, więc pierwszy krok przewodnika o szerszeniach świecił na pusty pasek.',
        ),
      },
    ],
  },
  {
    date: '2026-11-23',
    title: t(
      'The apps point at the real button too',
      'Auch die Apps zeigen auf den echten Knopf',
      'Les applications pointent aussi le vrai bouton',
      'Las apps también señalan el botón de verdad',
      'Aplikacje też wskazują prawdziwy przycisk',
    ),
    items: [
      {
        kind: 'changed',
        text: t(
          'The swipeable tour is gone from the iPhone and Android apps. It ran once after the first sign-in, described features in the voice of a product page, and then left you on a screen saying “No apiaries yet” with nothing pointed at. In its place are the same nine tours the website has: each dims the screen around one real control, says why it is the one, and waits for you to tap it. The control stays a control — the overlay is drawn around it, not over it.',
          'Die Tour zum Durchwischen ist aus der iPhone- und der Android-App verschwunden. Sie lief einmal nach der ersten Anmeldung, beschrieb Funktionen im Ton einer Produktseite und ließ dich dann auf einem Bildschirm zurück, auf dem „Noch keine Bienenstände“ stand und auf nichts gezeigt wurde. An ihrer Stelle stehen dieselben neun Touren wie auf der Webseite: jede dunkelt den Bildschirm um ein echtes Bedienelement ab, sagt, warum es dieses ist, und wartet, bis du es antippst. Der Knopf bleibt ein Knopf — die Abdunklung liegt um ihn herum, nicht über ihm.',
          'La visite à faire défiler a disparu des applications iPhone et Android. Elle se jouait une fois après la première connexion, décrivait les fonctionnalités sur le ton d’une page produit, puis vous laissait devant un écran disant « Aucun rucher » sans rien montrer. À sa place, les neuf mêmes visites que sur le site : chacune assombrit l’écran autour d’une vraie commande, dit pourquoi c’est celle-là, et attend que vous appuyiez. Le bouton reste un bouton — l’assombrissement l’entoure, il ne le recouvre pas.',
          'El recorrido deslizable ha desaparecido de las apps de iPhone y Android. Se reproducía una vez tras el primer inicio de sesión, describía funciones con voz de página de producto y luego te dejaba ante una pantalla que decía «Aún no hay colmenares» sin señalar nada. En su lugar están los mismos nueve tours que en la web: cada uno oscurece la pantalla alrededor de un control de verdad, dice por qué es ese, y espera a que lo pulses. El botón sigue siendo un botón — el oscurecimiento lo rodea, no lo cubre.',
          'Przewodnik do przewijania zniknął z aplikacji na iPhone’a i Androida. Uruchamiał się raz po pierwszym logowaniu, opisywał funkcje głosem strony produktowej, a potem zostawiał Cię przed ekranem z napisem „Brak pasiek”, nie wskazując niczego. Na jego miejscu jest tych samych dziewięć przewodników co w serwisie: każdy przygasza ekran wokół jednego prawdziwego elementu, mówi, dlaczego to właśnie ten, i czeka, aż go dotkniesz. Przycisk zostaje przyciskiem — przygaszenie go otacza, a nie przykrywa.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'And the apps got the half that matters most: Settings → Guided tours lists all nine and starts any of them, taking you to the screen it begins on first. Nothing is spent by being watched — start the QR tour again next spring, when you have forgotten what a batch is for.',
          'Und die Apps haben die Hälfte bekommen, auf die es am meisten ankommt: Einstellungen → Geführte Touren listet alle neun und startet jede, und bringt dich zuerst auf den Bildschirm, auf dem sie anfängt. Durchs Ansehen ist nichts verbraucht — starte die QR-Tour im nächsten Frühjahr wieder, wenn du vergessen hast, wofür ein Batch gut ist.',
          'Et les applications ont reçu la moitié qui compte le plus : Paramètres → Visites guidées les liste toutes les neuf et en lance n’importe laquelle, en vous amenant d’abord sur l’écran où elle commence. Rien n’est épuisé par le fait d’avoir été vu — relancez la visite des QR codes au printemps prochain, quand vous aurez oublié à quoi sert un lot.',
          'Y las apps han recibido la mitad que más importa: Ajustes → Tours guiados los lista todos y empieza cualquiera, llevándote primero a la pantalla en la que arranca. Nada se gasta por haberlo visto — vuelve a empezar el tour de los QR la próxima primavera, cuando hayas olvidado para qué sirve un lote.',
          'A aplikacje dostały tę połowę, która liczy się najbardziej: Ustawienia → Przewodniki wymieniają wszystkie dziewięć i uruchamiają dowolny, zabierając Cię najpierw na ekran, na którym się zaczyna. Nic nie zużywa się przez obejrzenie — uruchom przewodnik po kodach QR następnej wiosny, gdy zapomnisz, do czego służy partia.',
        ),
      },
    ],
  },
  {
    date: '2026-11-23',
    title: t(
      'Tours that point at the real button',
      'Touren, die auf den echten Knopf zeigen',
      'Des visites qui pointent le vrai bouton',
      'Tours que señalan el botón de verdad',
      'Przewodniki, które wskazują prawdziwy przycisk',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'The website now has nine guided tours, and none of them describes the app. Each points at the actual button on the actual screen, dims everything around it and waits for you to press it — a first colony from an empty account, QR stickers, recording with no signal, hornet traps, the beekeeping year, treatments, sharing an apiary, your own inspection fields, and moving colonies. Every feature carries a small amber “?” next to its heading that starts the one about it.',
          'Die Webseite hat jetzt neun geführte Touren, und keine beschreibt die App. Jede zeigt auf den echten Knopf auf dem echten Bildschirm, dunkelt alles darum ab und wartet, bis du ihn drückst — das erste Volk aus einem leeren Konto, QR-Aufkleber, Erfassen ohne Netz, Hornissenfallen, das Bienenjahr, Behandlungen, einen Bienenstand teilen, eigene Felder in der Kontrolle, und Völker wandern. Jede Funktion trägt neben ihrer Überschrift ein kleines bernsteinfarbenes „?“, das die Tour dazu startet.',
          'Le site compte désormais neuf visites guidées, et aucune ne décrit l’application. Chacune pointe le vrai bouton sur le vrai écran, assombrit tout autour et attend que vous appuyiez — une première colonie à partir d’un compte vide, les autocollants QR, l’enregistrement sans réseau, les pièges à frelons, l’année apicole, les traitements, le partage d’un rucher, vos propres champs de visite, et la transhumance. Chaque fonctionnalité porte un petit « ? » ambre à côté de son titre qui lance la visite correspondante.',
          'La web tiene ahora nueve tours guiados, y ninguno describe la app. Cada uno señala el botón de verdad en la pantalla de verdad, oscurece todo alrededor y espera a que lo pulses — una primera colonia desde una cuenta vacía, las pegatinas QR, registrar sin cobertura, las trampas para avispas asiáticas, el año apícola, los tratamientos, compartir un colmenar, tus propios campos de revisión, y la trashumancia. Cada función lleva una pequeña «?» ámbar junto a su título que empieza el tour correspondiente.',
          'Serwis ma teraz dziewięć przewodników i żaden nie opisuje aplikacji. Każdy wskazuje prawdziwy przycisk na prawdziwym ekranie, przygasza wszystko wokół i czeka, aż go naciśniesz — pierwsza rodzina z pustego konta, naklejki QR, zapis bez zasięgu, pułapki na szerszenie, rok pasieczny, zabiegi, udostępnianie pasieki, własne pola przeglądu i wędrówka rodzin. Każda funkcja ma obok nagłówka mały bursztynowy „?”, który uruchamia przewodnik o niej.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'A tour is no longer something that happened once. Settings → Guided tours lists all nine and starts any of them, taking you to the page it begins on first, and marks what this browser has already seen without spending it — start it again a year later, as often as you like.',
          'Eine Tour ist nicht mehr etwas, das einmal passiert ist. Einstellungen → Geführte Touren listet alle neun und startet jede, bringt dich zuerst auf die Seite, auf der sie anfängt, und vermerkt, was dieser Browser schon gesehen hat, ohne es zu verbrauchen — starte sie ein Jahr später wieder, so oft du willst.',
          'Une visite n’est plus quelque chose qui a eu lieu une fois. Paramètres → Visites guidées les liste toutes les neuf et en lance n’importe laquelle, en vous amenant d’abord sur la page où elle commence, et marque ce que ce navigateur a déjà vu sans l’épuiser — relancez-la un an plus tard, autant de fois que vous voulez.',
          'Un tour ya no es algo que ocurrió una vez. Ajustes → Tours guiados los lista todos y empieza cualquiera, llevándote primero a la página en la que arranca, y marca lo que este navegador ya ha visto sin gastarlo — vuelve a empezarlo un año después, tantas veces como quieras.',
          'Przewodnik nie jest już czymś, co zdarzyło się raz. Ustawienia → Przewodniki wymieniają wszystkie dziewięć i uruchamiają dowolny, zabierając Cię najpierw na stronę, na której się zaczyna, i zaznaczają, co ta przeglądarka już widziała, nie zużywając tego — zacznij go znowu rok później, tyle razy, ile chcesz.',
        ),
      },
    ],
  },
  {
    date: '2026-11-23',
    title: t(
      'Android draws the hornet map',
      'Android zeichnet die Hornissenkarte',
      'Android dessine la carte des frelons',
      'Android dibuja el mapa de avispas',
      'Android rysuje mapę szerszeni',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'The Hornets tab called one of its screens “Map” and then showed a list of cards — on Android only, and ever since the tracker was built. It now draws a real map: every reported nest as a dot in the colour of its status, and a tap on one shows the note, who reported it and when. It opens where the iPhone and the website already open — in your own surroundings when the app may already use your location, otherwise fitted around the reported nests — and it shows your region even when nothing has been reported there, because that is an answer too. It asks for nothing: the location is taken only where the permission is already given.',
          'Der Reiter Hornissen nannte einen seiner Bildschirme „Karte“ und zeigte dann eine Liste von Karteikarten — nur auf Android, und das, seit es den Tracker gibt. Jetzt zeichnet er eine echte Karte: jedes gemeldete Nest als Punkt in der Farbe seines Status, und ein Tipp darauf zeigt die Notiz, wer es gemeldet hat und wann. Sie öffnet dort, wo iPhone und Webseite längst öffnen — in deiner Umgebung, wenn die App deinen Standort schon nutzen darf, sonst um die gemeldeten Nester gelegt — und sie zeigt deine Gegend auch dann, wenn dort nichts gemeldet ist, denn auch das ist eine Antwort. Gefragt wird nichts: der Standort wird nur genommen, wo die Erlaubnis schon da ist.',
          'L’onglet Frelons appelait l’un de ses écrans « Carte » et affichait ensuite une liste de fiches — sur Android seulement, et depuis la création du suivi. Il dessine désormais une vraie carte : chaque nid signalé comme un point à la couleur de son état, et une pression dessus montre la note, qui l’a signalé et quand. Elle s’ouvre là où l’iPhone et le site s’ouvrent déjà — chez vous si l’application peut déjà utiliser votre position, sinon cadrée autour des nids signalés — et elle montre votre région même si rien n’y a été signalé, car c’est une réponse aussi. Elle ne demande rien : la position n’est prise que là où l’autorisation existe déjà.',
          'La pestaña Avispones llamaba «Mapa» a una de sus pantallas y luego mostraba una lista de fichas — solo en Android, y desde que existe el rastreador. Ahora dibuja un mapa de verdad: cada nido notificado como un punto del color de su estado, y al tocarlo aparece la nota, quién lo notificó y cuándo. Se abre donde ya se abren el iPhone y la web — en tu entorno si la app ya puede usar tu ubicación, y si no encuadrada en torno a los nidos notificados — y muestra tu zona aunque allí no haya nada notificado, porque eso también es una respuesta. No pregunta nada: la ubicación solo se toma donde el permiso ya está dado.',
          'Zakładka Szerszenie nazywała jeden ze swoich ekranów „Mapą”, a potem pokazywała listę kart — tylko na Androidzie i od początku istnienia tropiciela. Teraz rysuje prawdziwą mapę: każde zgłoszone gniazdo jako kropkę w kolorze jego stanu, a po dotknięciu widać notatkę, kto je zgłosił i kiedy. Otwiera się tam, gdzie otwierają się już iPhone i serwis — w Twojej okolicy, jeśli aplikacja może już korzystać z Twojej lokalizacji, a jeśli nie, to skadrowana wokół zgłoszonych gniazd — i pokazuje Twój region nawet wtedy, gdy nic tam nie zgłoszono, bo to też jest odpowiedź. O nic nie pyta: lokalizacja jest brana tylko tam, gdzie zgoda już jest.',
        ),
      },
    ],
  },
  {
    date: '2026-11-22',
    title: t(
      'The hornet map opens where you are',
      'Die Hornissenkarte öffnet dort, wo du bist',
      'La carte des frelons s’ouvre là où vous êtes',
      'El mapa de avispas se abre donde estás',
      'Mapa szerszeni otwiera się tam, gdzie jesteś',
    ),
    items: [
      {
        kind: 'changed',
        text: t(
          'It used to open over the middle of France on the iPhone, and over the whole of Europe on the website. Now it goes to your own surroundings as soon as it opens, close enough to tell one village from the next — and shows your region even when nothing has been reported there, because that is an answer too. It asks for nothing: if the app may already use your location it uses it, and otherwise it fits the reported nests as before.',
          'Auf dem iPhone öffnete sie bisher über der Mitte Frankreichs, auf der Webseite über ganz Europa. Jetzt springt sie beim Öffnen in deine Umgebung, nah genug, um ein Dorf vom nächsten zu unterscheiden — und zeigt deine Gegend auch dann, wenn dort nichts gemeldet ist, denn auch das ist eine Antwort. Gefragt wird nichts: darf die App deinen Standort schon nutzen, nutzt sie ihn, sonst zeigt sie wie bisher die gemeldeten Nester.',
          'Sur iPhone elle s’ouvrait au milieu de la France, sur le site sur toute l’Europe. Elle vient maintenant chez vous dès l’ouverture, d’assez près pour distinguer un village du suivant — et montre votre région même si rien n’y a été signalé, car c’est une réponse aussi. Elle ne demande rien : si l’application peut déjà utiliser votre position elle l’utilise, sinon elle cadre les nids signalés comme avant.',
          'En el iPhone se abría en el centro de Francia, y en la web sobre toda Europa. Ahora va a tu entorno nada más abrirse, lo bastante cerca para distinguir un pueblo del siguiente — y muestra tu zona aunque allí no haya nada notificado, porque eso también es una respuesta. No pregunta nada: si la app ya puede usar tu ubicación la usa, y si no encuadra los nidos notificados como antes.',
          'Na iPhonie otwierał się nad środkiem Francji, a w serwisie nad całą Europą. Teraz zaraz po otwarciu trafia w Twoją okolicę, na tyle blisko, by odróżnić jedną wieś od drugiej — i pokazuje Twój region nawet wtedy, gdy nic tam nie zgłoszono, bo to też jest odpowiedź. O nic nie pyta: jeśli aplikacja może już korzystać z Twojej lokalizacji, korzysta, a jeśli nie, kadruje zgłoszone gniazda jak dotąd.',
        ),
      },
    ],
  },
  {
    date: '2026-11-22',
    title: t(
      'The app asks what you think',
      'Die App fragt, was du denkst',
      'L’application vous demande votre avis',
      'La app te pregunta qué opinas',
      'Aplikacja pyta, co sądzisz',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Three days after you start, a card on the apiary list asks once how it is going and offers a way to say so — in the apps and on the website. One question, once: whichever button you press, it does not come back. Until now the only way to send anything was Settings → Send feedback, and nobody goes looking in Settings to volunteer an opinion.',
          'Drei Tage nach dem Start fragt eine Karte in der Bienenstand-Liste einmal, wie es läuft, und bietet einen Weg, es zu sagen — in den Apps und auf der Webseite. Eine Frage, einmal: welchen Knopf du auch drückst, sie kommt nicht wieder. Bisher führte der einzige Weg über Einstellungen → Rückmeldung, und dort sucht niemand von sich aus danach.',
          'Trois jours après vos débuts, une carte sur la liste des ruchers demande une fois comment ça se passe et propose de le dire — dans les applications et sur le site. Une question, une seule fois : quel que soit le bouton choisi, elle ne revient pas. Jusqu’ici le seul chemin était Réglages → Envoyer un retour, et personne ne va l’y chercher.',
          'Tres días después de empezar, una tarjeta en la lista de colmenares pregunta una vez cómo va y ofrece una forma de decirlo — en las apps y en la web. Una pregunta, una vez: pulses el botón que pulses, no vuelve. Hasta ahora el único camino era Ajustes → Enviar comentarios, y nadie lo busca allí por su cuenta.',
          'Trzy dni po starcie karta na liście pasiek pyta raz, jak idzie, i proponuje sposób, żeby to powiedzieć — w aplikacjach i w serwisie. Jedno pytanie, raz: którykolwiek przycisk naciśniesz, nie wraca. Dotychczas jedyną drogą było Ustawienia → Prześlij opinię, a tam nikt sam nie zagląda.',
        ),
      },
    ],
  },
  {
    date: '2026-11-21',
    title: t(
      'Paying on the website happens on the website',
      'Bezahlen auf der Webseite passiert auf der Webseite',
      'Le paiement sur le site se fait sur le site',
      'Pagar en la web ocurre en la web',
      'Płatność w serwisie odbywa się w serwisie',
    ),
    items: [
      {
        kind: 'changed',
        text: t(
          'The payment form now opens on the Subscription page itself instead of sending you to another site to pay. You stay signed in, on hivepulse.multihead.de, and you come back to your own account the moment it is done — there is no longer a trip through a page somewhere else that then has to find its way back to you.',
          'Das Zahlungsfenster öffnet sich jetzt auf der Abo-Seite selbst, statt dich zum Bezahlen auf eine andere Seite zu schicken. Du bleibst angemeldet, auf hivepulse.multihead.de, und bist in dem Moment wieder in deinem Konto, in dem es durch ist — der Umweg über eine fremde Seite, die anschließend zurückfinden muss, fällt weg.',
          'Le formulaire de paiement s’ouvre désormais sur la page Abonnement elle-même au lieu de vous envoyer payer ailleurs. Vous restez connecté, sur hivepulse.multihead.de, et vous retrouvez votre compte dès que c’est fait — fini le détour par une page extérieure qui doit ensuite vous ramener.',
          'El formulario de pago se abre ahora en la propia página de Suscripción en vez de enviarte a otro sitio a pagar. Sigues con la sesión iniciada, en hivepulse.multihead.de, y vuelves a tu cuenta en cuanto termina — se acabó el rodeo por una página ajena que luego tenía que encontrar el camino de vuelta.',
          'Formularz płatności otwiera się teraz na samej stronie Abonamentu, zamiast odsyłać Cię do zapłaty gdzie indziej. Pozostajesz zalogowany, na hivepulse.multihead.de, i wracasz do swojego konta w chwili, gdy płatność się kończy — znika objazd przez obcą stronę, która potem musi trafić z powrotem.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The button shows the price you will actually be charged, in your own currency, and the payment form is in your language. Before, the button read €19.99 to everybody, whatever the till was about to say.',
          'Auf dem Knopf steht der Preis, der dir tatsächlich berechnet wird, in deiner Währung, und das Zahlungsfenster ist in deiner Sprache. Vorher stand dort für alle 19,99 €, egal was die Kasse gleich sagen würde.',
          'Le bouton affiche le prix qui vous sera réellement facturé, dans votre monnaie, et le formulaire de paiement est dans votre langue. Auparavant il affichait 19,99 € pour tout le monde, quoi que la caisse s’apprête à annoncer.',
          'El botón muestra el precio que de verdad se te va a cobrar, en tu moneda, y el formulario de pago está en tu idioma. Antes ponía 19,99 € para todo el mundo, dijera lo que dijera luego la caja.',
          'Na przycisku widać cenę, która zostanie naprawdę pobrana, w Twojej walucie, a formularz płatności jest w Twoim języku. Wcześniej widniało tam 19,99 € dla wszystkich, cokolwiek miała za chwilę powiedzieć kasa.',
        ),
      },
    ],
  },
  {
    date: '2026-11-21',
    title: t(
      'The subscription can be bought in the apps',
      'Das Abo lässt sich in den Apps kaufen',
      'L’abonnement s’achète dans les applications',
      'La suscripción se puede comprar en las apps',
      'Abonament można kupić w aplikacjach',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'On the iPhone and on Android the supporter subscription is now bought in the app, under Settings → Supporter or from the card on the Members tab. The purchase goes through the App Store or Google Play, at the same price, and the subscription still belongs to your account rather than to the phone: buy it on the phone and the website knows within seconds.',
          'Auf dem iPhone und auf Android wird das Unterstützer-Abo jetzt in der App gekauft, unter Einstellungen → Unterstützer oder über die Karte im Mitglieder-Tab. Der Kauf läuft über den App Store beziehungsweise Google Play, zum selben Preis, und das Abo gehört weiterhin zum Konto und nicht zum Handy: kauf es am Handy, und die Webseite weiß es Sekunden später.',
          'Sur iPhone et sur Android, l’abonnement Soutien s’achète désormais dans l’application, dans Réglages → Soutien ou depuis la carte de l’onglet Membres. L’achat passe par l’App Store ou Google Play, au même prix, et l’abonnement appartient toujours au compte et non au téléphone : achetez-le sur le téléphone et le site le sait quelques secondes plus tard.',
          'En el iPhone y en Android la suscripción de colaborador ya se compra en la app, en Ajustes → Colaborador o desde la tarjeta de la pestaña Miembros. La compra pasa por la App Store o Google Play, al mismo precio, y la suscripción sigue perteneciendo a la cuenta y no al móvil: cómprala en el móvil y la web lo sabe segundos después.',
          'Na iPhonie i Androidzie abonament wspierającego kupuje się teraz w aplikacji, w Ustawieniach → Wspierający albo z karty w zakładce Członkowie. Zakup przechodzi przez App Store lub Google Play, w tej samej cenie, a abonament nadal należy do konta, a nie do telefonu: kup go na telefonie, a serwis wie o tym kilka sekund później.',
        ),
      },
      {
        kind: 'added',
        text: t(
          '"Restore purchase", at the bottom of that page, brings back a subscription bought in a store after a new phone or a reinstall. You never need it for one bought on the website — that one follows the account anyway.',
          '„Kauf wiederherstellen" unten auf derselben Seite holt ein im Store gekauftes Abo nach einem neuen Handy oder einer Neuinstallation zurück. Für ein auf der Webseite gekauftes brauchst du das nie — das folgt ohnehin dem Konto.',
          '« Restaurer l’achat », en bas de cette page, récupère un abonnement acheté en magasin après un changement de téléphone ou une réinstallation. Pour un abonnement acheté sur le site, vous n’en avez jamais besoin : il suit le compte de toute façon.',
          '«Restaurar la compra», al final de esa página, recupera una suscripción comprada en una tienda tras cambiar de móvil o reinstalar. Para una comprada en la web no lo necesitas nunca: esa sigue a la cuenta de todos modos.',
          '„Przywróć zakup" na dole tej strony odzyskuje abonament kupiony w sklepie po zmianie telefonu lub ponownej instalacji. Dla kupionego w serwisie nigdy tego nie potrzebujesz — ten i tak idzie za kontem.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The "become a supporter" button on the Members tab used to open a web page in a browser, and that page had stopped mentioning the subscription at all. It now opens the page in the app that actually sells it.',
          'Der Knopf „Unterstützer werden" im Mitglieder-Tab öffnete eine Webseite im Browser, und diese Seite erwähnte das Abo längst nicht mehr. Er öffnet jetzt die Seite in der App, die es tatsächlich verkauft.',
          'Le bouton « Devenir soutien » de l’onglet Membres ouvrait une page web dans un navigateur, page qui ne mentionnait plus l’abonnement du tout. Il ouvre désormais la page de l’application qui le vend réellement.',
          'El botón «Hazte colaborador» de la pestaña Miembros abría una página web en el navegador, y esa página ya no mencionaba la suscripción. Ahora abre la página de la app que de verdad la vende.',
          'Przycisk „Zostań wspierającym" w zakładce Członkowie otwierał stronę w przeglądarce, a ta strona już w ogóle nie wspominała o abonamencie. Teraz otwiera stronę w aplikacji, która go rzeczywiście sprzedaje.',
        ),
      },
    ],
  },
  {
    date: '2026-11-20',
    title: t(
      'The price has a page, and the website stops asking for donations',
      'Der Preis hat eine Seite, und die Website bittet nicht mehr um Spenden',
      'Le tarif a sa page, et le site ne demande plus de dons',
      'El precio tiene su página y la web deja de pedir donativos',
      'Cena ma własną stronę, a serwis przestaje prosić o datki',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'A pricing page of its own, at /pricing, linked from the top of every page. It states what the subscription costs, what each plan includes, what happens when a free account reaches ten colonies — nothing already recorded is ever hidden, locked or deleted — how to cancel, and where the terms and the refund policy are.',
          'Eine eigene Preisseite unter /pricing, von oben auf jeder Seite verlinkt. Sie nennt, was das Abo kostet, was in welchem Tarif steckt, was passiert, wenn ein kostenloses Konto zehn Völker erreicht — nichts, was schon erfasst ist, wird je versteckt, gesperrt oder gelöscht —, wie man kündigt und wo die Nutzungsbedingungen und die Erstattungsrichtlinie stehen.',
          'Une page de tarifs à part, sur /pricing, liée depuis le haut de chaque page. Elle indique le prix de l’abonnement, le contenu de chaque offre, ce qui se passe quand un compte gratuit atteint dix ruches — rien de déjà enregistré n’est jamais masqué, bloqué ni supprimé —, comment résilier, et où se trouvent les conditions et la politique de remboursement.',
          'Una página de precios propia, en /pricing, enlazada desde la parte superior de cada página. Dice lo que cuesta la suscripción, lo que incluye cada plan, qué pasa cuando una cuenta gratuita llega a diez colmenas — nada de lo ya registrado se oculta, se bloquea ni se borra nunca —, cómo cancelar y dónde están las condiciones y la política de reembolsos.',
          'Własna strona cennika pod /pricing, podlinkowana z góry każdej strony. Podaje, ile kosztuje abonament, co zawiera każdy plan, co się dzieje, gdy bezpłatne konto osiągnie dziesięć rodzin — nic z tego, co już zapisane, nigdy nie zostaje ukryte, zablokowane ani usunięte —, jak zrezygnować i gdzie są warunki oraz polityka zwrotów.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The Ko-fi and PayPal donation links are gone from the website, and with them the "pay what you want" card that sat beside the subscription. Mixing a donation with a price made it unclear what was actually being sold — to readers, and to the payment provider, which refused to process payments for the site at all because of it.',
          'Die Ko-fi- und PayPal-Spendenlinks sind von der Website verschwunden, und mit ihnen die „zahl was du willst"-Karte neben dem Abo. Eine Spende neben einem Preis machte unklar, was hier eigentlich verkauft wird — für Leser, und für den Zahlungsanbieter, der die Seite deswegen gar nicht erst abwickeln wollte.',
          'Les liens de don Ko-fi et PayPal ont disparu du site, ainsi que la carte « payez ce que vous voulez » qui côtoyait l’abonnement. Mêler un don à un prix rendait flou ce qui était réellement vendu — pour les lecteurs, et pour le prestataire de paiement, qui a refusé le site pour cette raison.',
          'Los enlaces de donativo de Ko-fi y PayPal han desaparecido de la web, y con ellos la tarjeta de «paga lo que quieras» que acompañaba a la suscripción. Mezclar un donativo con un precio dejaba poco claro qué se vendía — para los lectores y para el proveedor de pago, que por eso rechazó el sitio.',
          'Linki do datków Ko-fi i PayPal zniknęły ze strony, a wraz z nimi karta „zapłać ile chcesz" stojąca obok abonamentu. Mieszanie datku z ceną zacierało, co właściwie jest sprzedawane — dla czytelników i dla dostawcy płatności, który z tego powodu w ogóle odmówił obsługi serwisu.',
        ),
      },
    ],
  },
  {
    date: '2026-11-19',
    title: t(
      'Deleting your account does not cancel your subscription',
      'Dein Konto zu l\u00f6schen k\u00fcndigt dein Abo nicht',
      'Supprimer votre compte ne r\u00e9silie pas votre abonnement',
      'Borrar tu cuenta no cancela tu suscripci\u00f3n',
      'Usuni\u0119cie konta nie anuluje abonamentu',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Before you delete your account, HivePulse now tells you if a subscription is running and where to cancel it \u2014 in the App Store, on Google Play or on the website. A subscription belongs to the shop you bought it from, and nothing here can cancel it for you. Delete first and you keep paying for something you can no longer reach.',
          'Bevor du dein Konto l\u00f6schst, sagt HivePulse dir jetzt, ob ein Abo l\u00e4uft und wo du es k\u00fcndigst \u2014 im App Store, bei Google Play oder auf der Webseite. Ein Abo geh\u00f6rt dem Laden, in dem du es gekauft hast, und von hier aus l\u00e4sst sich keines k\u00fcndigen. Wer zuerst l\u00f6scht, zahlt weiter f\u00fcr etwas, an das er nicht mehr herankommt.',
          'Avant de supprimer votre compte, HivePulse vous dit d\u00e9sormais si un abonnement est en cours et o\u00f9 le r\u00e9silier\u00a0: sur l\u2019App Store, sur Google Play ou sur le site. Un abonnement appartient \u00e0 la boutique o\u00f9 vous l\u2019avez achet\u00e9, et rien ici ne peut le r\u00e9silier \u00e0 votre place.',
          'Antes de borrar tu cuenta, HivePulse te dice ahora si hay una suscripci\u00f3n activa y d\u00f3nde cancelarla: en la App Store, en Google Play o en la web. Una suscripci\u00f3n pertenece a la tienda donde la compraste, y desde aqu\u00ed no se puede cancelar ninguna.',
          'Zanim usuniesz konto, HivePulse mówi ci teraz, czy abonament dzia\u0142a i gdzie go anulowa\u0107 \u2014 w App Store, w Google Play albo w serwisie. Abonament nale\u017cy do sklepu, w którym go kupi\u0142e\u015b, i st\u0105d nie da si\u0119 go anulowa\u0107.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'An account with a subscription could not be deleted at all \u2014 the request stopped with an error. Deleting your data is a right, not something that may depend on whether you pay.',
          'Ein Konto mit Abo liess sich \u00fcberhaupt nicht l\u00f6schen \u2014 die Anfrage brach mit einem Fehler ab. Seine Daten zu l\u00f6schen ist ein Recht und darf nicht davon abh\u00e4ngen, ob jemand zahlt.',
          'Un compte avec un abonnement ne pouvait pas \u00eatre supprim\u00e9 du tout\u00a0: la demande \u00e9chouait. Supprimer ses donn\u00e9es est un droit, pas quelque chose qui d\u00e9pend du fait de payer.',
          'Una cuenta con suscripci\u00f3n no se pod\u00eda borrar en absoluto: la petici\u00f3n fallaba. Borrar tus datos es un derecho, no algo que dependa de si pagas.',
          'Konta z abonamentem w ogóle nie da\u0142o si\u0119 usun\u0105\u0107 \u2014 \u017c\u0105danie ko\u0144czy\u0142o si\u0119 b\u0142\u0119dem. Usuni\u0119cie swoich danych to prawo, a nie co\u015b, co zale\u017cy od tego, czy p\u0142acisz.',
        ),
      },
    ],
  },
  {
    date: '2026-11-19',
    title: t(
      'The record you have to keep, out of what you already logged',
      'Das Bestandsbuch — aus dem, was du ohnehin erfasst',
      'Le registre à tenir, à partir de ce que vous saisissez déjà',
      'El libro que hay que llevar, con lo que ya registras',
      'Książka, którą trzeba prowadzić — z tego, co już zapisujesz',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Every treatment carried out at an apiary in one year, as a PDF to print and keep: product, amount, how many colonies, the planned and the actual date, who recorded it, and the year’s varroa readings beside them. Part of the supporter subscription.',
          'Alle Behandlungen eines Bienenstands in einem Jahr als PDF zum Ausdrucken und Aufbewahren: Arzneimittel, Menge, Anzahl der Völker, geplantes und tatsächliches Datum, wer es eingetragen hat, und daneben die Varroa-Befunde des Jahres. Gehört zum Supporter-Abo.',
          'Tous les traitements d’un rucher sur une année, en PDF à imprimer et conserver : médicament, quantité, nombre de ruches, date prévue et date réelle, qui l’a saisi, et les relevés varroa de l’année à côté. Compris dans l’abonnement Supporter.',
          'Todos los tratamientos de un colmenar en un año, en PDF para imprimir y conservar: medicamento, cantidad, cuántas colmenas, fecha prevista y real, quién lo anotó, y al lado los recuentos de varroa del año. Incluido en la suscripción Supporter.',
          'Wszystkie zabiegi w pasiece w ciągu roku jako PDF do wydrukowania i przechowania: lek, ilość, liczba rodzin, data planowana i rzeczywista, kto zanotował, a obok pomiary warrozy z tego roku. W ramach abonamentu Supporter.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Treatments now take the amount — free text, so you can write it the way the product is applied — and a withdrawal period. The number of colonies a treatment covered is frozen when you mark it done, so a record never claims you treated fewer colonies than you did.',
          'Behandlungen nehmen jetzt die Menge auf — als Textfeld, damit du sie so schreiben kannst, wie das Mittel angewendet wird — und eine Wartezeit. Die Anzahl der behandelten Völker wird beim Abhaken eingefroren, damit das Bestandsbuch nie weniger Völker behauptet, als du behandelt hast.',
          'Les traitements acceptent désormais la quantité — en texte libre, pour l’écrire comme le produit s’applique — et un temps d’attente. Le nombre de ruches traitées est figé au moment où vous cochez le traitement, pour que le registre n’indique jamais moins de ruches que vous n’en avez traité.',
          'Los tratamientos ahora admiten la cantidad — texto libre, para escribirla como se aplica el producto — y un tiempo de espera. El número de colmenas tratadas se congela al marcar el tratamiento, para que el libro nunca diga menos colmenas de las que trataste.',
          'Zabiegi przyjmują teraz ilość — tekst dowolny, aby zapisać ją tak, jak lek się podaje — oraz okres karencji. Liczba leczonych rodzin zostaje zamrożona przy odhaczeniu zabiegu, żeby książka nigdy nie podawała mniej rodzin, niż leczyłeś.',
        ),
      },
    ],
  },
  {
    date: '2026-11-18',
    title: t(
      'What HivePulse costs, and what it never does',
      'Was HivePulse kostet \u2014 und was es niemals tut',
      'Ce que co\u00fbte HivePulse, et ce qu\u2019il ne fera jamais',
      'Lo que cuesta HivePulse y lo que nunca hace',
      'Ile kosztuje HivePulse \u2014 i czego nigdy nie robi',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Up to 10 colonies stay free, with as many apiaries as you like. A supporter subscription of \u20ac19.99 a year lifts the limit and adds inviting somebody onto an apiary, your own fields, the whole statistics history and the regional health map. The hornet tracker, the beekeeping year, QR codes, offline inspections and the export of your own data stay free and are meant to.',
          'Bis zu 10 V\u00f6lker bleiben kostenlos, mit beliebig vielen Bienenst\u00e4nden. Ein Supporter-Abo f\u00fcr 19,99 \u20ac im Jahr hebt die Grenze auf und bringt dazu: jemanden auf einen Bienenstand einladen, eigene Felder, die ganze Statistik-Historie und die regionale Gesundheitskarte. Der Hornissen-Tracker, das Imkerjahr, QR-Codes, Kontrollen ohne Netz und der Export der eigenen Daten bleiben kostenlos, und das ist so gewollt.',
          'Jusqu\u2019\u00e0 10 ruches restent gratuites, avec autant de ruchers que vous voulez. Un abonnement Supporter \u00e0 19,99 \u20ac par an l\u00e8ve la limite et ajoute\u00a0: inviter quelqu\u2019un sur un rucher, vos propres champs, tout l\u2019historique des statistiques et la carte sanitaire r\u00e9gionale. Le suivi du frelon asiatique, l\u2019ann\u00e9e apicole, les QR codes, les visites hors ligne et l\u2019export de vos donn\u00e9es restent gratuits, et c\u2019est voulu.',
          'Hasta 10 colmenas siguen siendo gratuitas, con todos los colmenares que quieras. Una suscripci\u00f3n Supporter de 19,99 \u20ac al a\u00f1o quita el l\u00edmite y a\u00f1ade: invitar a alguien a un colmenar, tus propios campos, todo el historial de estad\u00edsticas y el mapa sanitario regional. El rastreador de avispa asi\u00e1tica, el a\u00f1o ap\u00edcola, los c\u00f3digos QR, las revisiones sin conexi\u00f3n y la exportaci\u00f3n de tus datos siguen siendo gratuitos, y as\u00ed debe ser.',
          'Do 10 rodzin pszczelich pozostaje bezp\u0142atnie, przy dowolnej liczbie pasiek. Abonament Supporter za 19,99 \u20ac rocznie znosi limit i dodaje: zaproszenie kogo\u015b do pasieki, w\u0142asne pola, ca\u0142\u0105 histori\u0119 statystyk i regionaln\u0105 map\u0119 zdrowia. Tropiciel szerszenia azjatyckiego, rok pszczelarski, kody QR, przegl\u0105dy bez sieci i eksport w\u0142asnych danych pozostaj\u0105 bezp\u0142atne \u2014 i tak ma by\u0107.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Reaching the limit never closes what is already there. Nothing is hidden, nothing becomes read-only, nothing is deleted \u2014 the only thing that stops is adding the eleventh colony. Somebody whose subscription ends keeps every colony they had.',
          'Eine erreichte Grenze schlie\u00dft nie, was schon da ist. Nichts wird versteckt, nichts nur lesbar, nichts gel\u00f6scht \u2014 es stoppt einzig das elfte Volk. Wessen Abo endet, beh\u00e4lt alle V\u00f6lker, die er hatte.',
          'Atteindre la limite ne ferme jamais ce qui existe d\u00e9j\u00e0. Rien n\u2019est cach\u00e9, rien ne passe en lecture seule, rien n\u2019est supprim\u00e9\u00a0: seule s\u2019arr\u00eate l\u2019ajout de la onzi\u00e8me ruche. Qui voit son abonnement se terminer garde toutes ses ruches.',
          'Alcanzar el l\u00edmite nunca cierra lo que ya existe. Nada se oculta, nada pasa a solo lectura, nada se borra: lo \u00fanico que se detiene es a\u00f1adir la und\u00e9cima colmena. Quien termina su suscripci\u00f3n conserva todas las colmenas que ten\u00eda.',
          'Osi\u0105gni\u0119cie limitu nigdy nie zamyka tego, co ju\u017c jest. Nic nie znika, nic nie staje si\u0119 tylko do odczytu, nic nie jest usuwane \u2014 zatrzymuje si\u0119 wy\u0142\u0105cznie dodanie jedenastej rodziny. Kto ko\u0144czy abonament, zachowuje wszystkie rodziny, które mia\u0142.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'The website never asked the server which language to answer in, so its error messages arrived in English however the page was set. They were translated into all five languages the whole time and were simply never asked for.',
          'Die Webseite hat den Server nie nach einer Sprache gefragt, also kamen seine Meldungen auf Englisch an, egal worauf die Seite stand. \u00dcbersetzt waren sie die ganze Zeit in alle f\u00fcnf Sprachen \u2014 sie wurden nur nie angefordert.',
          'Le site ne demandait jamais au serveur dans quelle langue r\u00e9pondre\u00a0: ses messages arrivaient donc en anglais quelle que soit la langue de la page. Ils \u00e9taient traduits dans les cinq langues depuis toujours, et n\u2019\u00e9taient simplement jamais demand\u00e9s.',
          'La web nunca le ped\u00eda al servidor en qu\u00e9 idioma responder, as\u00ed que sus mensajes llegaban en ingl\u00e9s fuera cual fuera el idioma de la p\u00e1gina. Estaban traducidos a los cinco idiomas desde siempre; sencillamente nunca se ped\u00edan.',
          'Serwis nigdy nie pyta\u0142 serwera, w jakim j\u0119zyku ma odpowiada\u0107, wi\u0119c jego komunikaty przychodzi\u0142y po angielsku niezale\u017cnie od ustawienia strony. Przez ca\u0142y czas by\u0142y przet\u0142umaczone na pi\u0119\u0107 j\u0119zyków \u2014 po prostu nikt o nie nie prosi\u0142.',
        ),
      },
    ],
  },
  {
    date: '2026-11-18',
    title: t(
      'NaN% calm',
      'NaN % ruhig',
      'NaN % calmes',
      'NaN % tranquilas',
      'NaN% spokojnych',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'A new apiary showed its mood distribution as “Calm NaN% ()” until the first inspection was recorded — on the apiary page and on the hive page. Both now show “No mood data yet.”, the same sentence the varroa trend already used, until there is something to divide.',
          'Ein neuer Bienenstand zeigte seine Stimmungsverteilung als „Ruhig NaN% ()“, bis die erste Kontrolle erfasst war — auf der Seite des Bienenstands und auf der des Volks. Beide zeigen jetzt „Noch keine Stimmungsdaten.“, denselben Satz wie schon der Varroa-Verlauf, solange es nichts zu teilen gibt.',
          'Un nouveau rucher affichait sa répartition des humeurs comme « Calmes NaN % () » jusqu’à la première visite enregistrée — sur la page du rucher comme sur celle de la ruche. Les deux affichent désormais « Pas encore de données d’humeur. », la même phrase que la courbe varroa, tant qu’il n’y a rien à diviser.',
          'Un colmenar nuevo mostraba su distribución de comportamiento como «Tranquilas NaN% ()» hasta que se registraba la primera revisión — tanto en la página del colmenar como en la de la colmena. Ahora las dos muestran «Aún no hay datos de comportamiento.», la misma frase que ya usaba la evolución de varroa, mientras no haya nada que dividir.',
          'Nowa pasieka pokazywała rozkład temperamentu jako „Spokojne NaN% ()” do pierwszego zapisanego przeglądu — i na stronie pasieki, i na stronie rodziny. Obie pokazują teraz „Brak jeszcze danych o temperamencie.”, to samo zdanie, które miał już przebieg warrozy, dopóki nie ma czego dzielić.',
        ),
      },
    ],
  },
  {
    date: '2026-11-17',
    title: t(
      'The session that would not end',
      'Die Sitzung, die nicht enden wollte',
      'La session qui ne voulait pas finir',
      'La sesión que no quería terminar',
      'Sesja, która nie chciała się skończyć',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'After about a month the app would stop working without saying so usefully: the apiary list stayed empty behind a message about credentials, while the app still believed it was signed in. The only way out was finding Sign out in Settings. A session that has run out now ends properly — the app says so and returns to the sign-in screen.',
          'Nach etwa einem Monat hörte die App auf zu arbeiten, ohne es brauchbar zu sagen: die Liste der Bienenstände blieb leer hinter einer Meldung über Anmeldedaten, während die App sich weiter für angemeldet hielt. Heraus kam man nur über Abmelden in den Einstellungen. Eine abgelaufene Sitzung endet jetzt richtig — die App sagt es und führt zur Anmeldung zurück.',
          'Au bout d’un mois environ, l’application cessait de fonctionner sans le dire utilement : la liste des ruchers restait vide derrière un message sur les identifiants, alors que l’application se croyait toujours connectée. La seule issue était de trouver Déconnexion dans les réglages. Une session expirée se termine désormais correctement : l’application le dit et ramène à l’écran de connexion.',
          'Al cabo de un mes aproximadamente, la app dejaba de funcionar sin decirlo de forma útil: la lista de colmenares se quedaba vacía detrás de un mensaje sobre credenciales, mientras la app seguía creéndose con la sesión iniciada. La única salida era encontrar Cerrar sesión en los ajustes. Una sesión caducada ahora termina como debe: la app lo dice y vuelve a la pantalla de inicio de sesión.',
          'Po mniej więcej miesiącu aplikacja przestawała działać, nie mówiąc tego w sposób przydatny: lista pasiek zostawała pusta za komunikatem o danych logowania, a aplikacja wciąż uważała się za zalogowaną. Jedynym wyjściem było znalezienie Wyloguj w ustawieniach. Wygasła sesja kończy się teraz jak należy — aplikacja mówi o tym i wraca do ekranu logowania.',
        ),
      },
    ],
  },
  {
    date: '2026-11-16',
    title: t(
      'One insect, one name',
      'Ein Insekt, ein Name',
      'Un insecte, un nom',
      'Un insecto, un nombre',
      'Jeden owad, jedna nazwa',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'In Spanish the iPhone said the app tracks \u2018avispas\u2019 \u2014 common wasps \u2014 on the bottom tab, on the catch counter and on the voting button, while Android said \u2018avispones\u2019 in the same places. The species this app is about is the avispa asi\u00e1tica, and the one that must never be trapped is the avisp\u00f3n europeo, which is protected. A name that does not say which insect is meant is not a matter of style here.',
          'Auf Spanisch sagte das iPhone, die App verfolge \u201eavispas\u201c \u2014 gew\u00f6hnliche Wespen \u2014, im Tab, beim Fangz\u00e4hler und auf dem Abstimmungsknopf, w\u00e4hrend Android an denselben Stellen \u201eavispones\u201c sagte. Die Art, um die es hier geht, ist die avispa asi\u00e1tica; die, die man niemals fangen darf, ist der avisp\u00f3n europeo, und der ist gesch\u00fctzt. Ein Name, der das Insekt nicht nennt, ist hier keine Stilfrage.',
          'En espagnol, l\u2019iPhone disait que l\u2019application suit des \u00ab avispas \u00bb \u2014 des gu\u00eapes communes \u2014 sur l\u2019onglet, sur le compteur de captures et sur le bouton de vote, l\u00e0 o\u00f9 Android disait \u00ab avispones \u00bb. L\u2019esp\u00e8ce dont il s\u2019agit est l\u2019avispa asi\u00e1tica, et celle qu\u2019il ne faut jamais pi\u00e9ger est l\u2019avisp\u00f3n europeo, qui est prot\u00e9g\u00e9. Un nom qui ne dit pas de quel insecte il s\u2019agit n\u2019est pas ici une question de style.',
          'En espa\u00f1ol, el iPhone dec\u00eda que la app sigue \u00abavispas\u00bb en la pesta\u00f1a, en el contador de capturas y en el bot\u00f3n de voto, mientras Android dec\u00eda \u00abavispones\u00bb en los mismos sitios. La especie de la que trata esta app es la avispa asi\u00e1tica, y la que nunca debe atraparse es el avisp\u00f3n europeo, que est\u00e1 protegido. Un nombre que no dice de qu\u00e9 insecto se habla no es aqu\u00ed una cuesti\u00f3n de estilo.',
          'W hiszpa\u0144skim iPhone mówi\u0142, \u017ce aplikacja \u015bledzi \u201eavispas\u201d \u2014 zwyk\u0142e osy \u2014 na zak\u0142adce, przy liczniku od\u0142owów i na przycisku g\u0142osowania, a Android w tych samych miejscach mówi\u0142 \u201eavispones\u201d. Gatunek, o który tu chodzi, to avispa asi\u00e1tica, a tym, którego nigdy nie wolno \u0142owi\u0107, jest avisp\u00f3n europeo \u2014 i ten jest chroniony. Nazwa, która nie mówi, o jakiego owada chodzi, nie jest tu kwesti\u0105 stylu.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The hornet tracker now has one name per language instead of three. The website\u2019s navigation, its page title and its help index each called it something different, and the apps a fourth thing. The name used everywhere is the one that says which species: Asian Hornet Tracker, Suivi du frelon asiatique, Rastreador de avispa asi\u00e1tica, Tropiciel szerszenia azjatyckiego.',
          'Der Hornissen-Tracker hat jetzt einen Namen pro Sprache statt drei. Die Navigation der Website, ihr Seitentitel und ihr Hilfeverzeichnis nannten ihn jeweils anders, die Apps noch ein viertes Mal. Verwendet wird \u00fcberall der Name, der die Art nennt: Asian Hornet Tracker, Suivi du frelon asiatique, Rastreador de avispa asi\u00e1tica, Tropiciel szerszenia azjatyckiego.',
          'Le suivi du frelon porte maintenant un seul nom par langue au lieu de trois. La navigation du site, le titre de la page et l\u2019index de l\u2019aide l\u2019appelaient chacun autrement, et les applications une quatri\u00e8me fois. Le nom retenu partout est celui qui nomme l\u2019esp\u00e8ce : Asian Hornet Tracker, Suivi du frelon asiatique, Rastreador de avispa asi\u00e1tica, Tropiciel szerszenia azjatyckiego.',
          'El rastreador tiene ahora un solo nombre por idioma en lugar de tres. La navegaci\u00f3n de la web, el t\u00edtulo de la p\u00e1gina y el \u00edndice de la ayuda lo llamaban cada uno de otra forma, y las apps de una cuarta. El nombre que se usa en todas partes es el que dice la especie: Asian Hornet Tracker, Suivi du frelon asiatique, Rastreador de avispa asi\u00e1tica, Tropiciel szerszenia azjatyckiego.',
          'Tropiciel szerszeni ma teraz jedn\u0105 nazw\u0119 na j\u0119zyk zamiast trzech. Nawigacja strony, tytu\u0142 strony i indeks pomocy nazywa\u0142y go ka\u017cde inaczej, a aplikacje po czwarte. Wsz\u0119dzie u\u017cywana jest nazwa, która mówi o gatunku: Asian Hornet Tracker, Suivi du frelon asiatique, Rastreador de avispa asi\u00e1tica, Tropiciel szerszenia azjatyckiego.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Two Spanish questions on the website were missing their opening question mark.',
          'Zwei spanischen Fragen auf der Website fehlte das \u00f6ffnende Fragezeichen.',
          'Deux questions en espagnol sur le site n\u2019avaient pas leur point d\u2019interrogation ouvrant.',
          'A dos preguntas en espa\u00f1ol de la web les faltaba el signo de interrogaci\u00f3n de apertura.',
          'Dwóm hiszpa\u0144skim pytaniom na stronie brakowa\u0142o otwieraj\u0105cego znaku zapytania.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Every page of the website now says what it is in the browser tab. All but a handful showed the site name instead, so seven open dashboard tabs read the same sentence seven times. An apiary now names itself, a hive does too, and the sign-in and sign-up pages carry a title of their own in all five languages.',
          'Jede Seite der Website sagt jetzt im Browser-Tab, was sie ist. Bis auf eine Handvoll zeigten alle stattdessen den Namen der Website, sodass sieben offene Dashboard-Tabs siebenmal denselben Satz lasen. Ein Bienenstand nennt sich jetzt selbst, ein Volk ebenso, und Anmeldung und Registrierung tragen in allen fünf Sprachen einen eigenen Titel.',
          'Chaque page du site dit maintenant ce qu’elle est dans l’onglet du navigateur. À quelques exceptions près, toutes affichaient le nom du site : sept onglets du tableau de bord ouverts, sept fois la même phrase. Un rucher se nomme désormais lui-même, une ruche aussi, et les pages de connexion et d’inscription portent leur propre titre dans les cinq langues.',
          'Cada página de la web dice ahora en la pestaña del navegador qué es. Salvo unas pocas, todas mostraban el nombre del sitio: siete pestañas del panel abiertas, siete veces la misma frase. Un colmenar se nombra ahora a sí mismo, una colmena también, y las páginas de inicio de sesión y de registro llevan su propio título en los cinco idiomas.',
          'Każda strona serwisu mówi teraz na karcie przeglądarki, czym jest. Poza kilkoma wszystkie pokazywały nazwę serwisu: siedem otwartych kart panelu, siedem razy to samo zdanie. Pasieka nazywa się teraz sama, rodzina pszczela także, a strony logowania i rejestracji mają własny tytuł we wszystkich pięciu językach.',
        ),
      },
    ],
  },
  {
    date: '2026-11-10',
    title: t(
      'What day it is, asked in one place',
      'Welcher Tag es ist, an einer Stelle gefragt',
      'Quel jour on est, demandé en un seul endroit',
      'Qué día es, preguntado en un solo sitio',
      'Który jest dzień, pytane w jednym miejscu',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'The inspection form on the website now records honey frames, weight, the treatment applied and notes. The apps had them, the help page described them and the server stored them — only the website\u2019s form was missing the four fields.',
          'Das Kontrollformular auf der Website erfasst jetzt Honigrahmen, Gewicht, die angewandte Behandlung und Notizen. Die Apps hatten sie, die Hilfeseite beschrieb sie und der Server speicherte sie \u2014 nur im Formular der Website fehlten die vier Felder.',
          'Le formulaire de visite sur le site enregistre maintenant les cadres de miel, le poids, le traitement appliqu\u00e9 et les notes. Les applications les avaient, la page d\u2019aide les d\u00e9crivait et le serveur les stockait \u2014 seul le formulaire du site n\u2019avait pas ces quatre champs.',
          'El formulario de revisi\u00f3n de la web ahora registra cuadros de miel, peso, el tratamiento aplicado y notas. Las apps los ten\u00edan, la p\u00e1gina de ayuda los describ\u00eda y el servidor los guardaba \u2014 solo faltaban los cuatro campos en el formulario de la web.',
          'Formularz przegl\u0105du na stronie zapisuje teraz ramki z miodem, wag\u0119, zastosowane leczenie i notatki. Aplikacje je mia\u0142y, strona pomocy je opisywa\u0142a, a serwer je przechowywa\u0142 \u2014 brakowa\u0142o tylko tych czterech p\u00f3l w formularzu strony.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Every field on the website can now be reached by its label. Of 102 fields, 50 had no name a screen reader could read: clicking the label above a box did nothing, and no password manager offered to fill in or save anything \u2014 not even on the sign-in and sign-up pages. With a mouse the forms looked fine, which is why nobody noticed.',
          'Jedes Feld auf der Website ist jetzt \u00fcber seine Beschriftung erreichbar. Von 102 Feldern hatten 50 keinen Namen, den ein Screenreader lesen kann: ein Klick auf die Beschriftung \u00fcber einem Kasten tat nichts, und kein Passwortmanager bot an, etwas auszuf\u00fcllen oder zu speichern \u2014 auch nicht beim Anmelden und Registrieren. Mit der Maus sahen die Formulare richtig aus, deshalb fiel es niemandem auf.',
          'Chaque champ du site est maintenant accessible par son libell\u00e9. Sur 102 champs, 50 n\u2019avaient aucun nom lisible par un lecteur d\u2019\u00e9cran : cliquer sur le libell\u00e9 au-dessus d\u2019une case ne faisait rien, et aucun gestionnaire de mots de passe ne proposait de remplir ou d\u2019enregistrer quoi que ce soit \u2014 m\u00eame pas sur les pages de connexion et d\u2019inscription. \u00c0 la souris, les formulaires avaient l\u2019air corrects, et c\u2019est pourquoi personne ne l\u2019a remarqu\u00e9.',
          'Ahora se puede acceder a cada campo de la web por su etiqueta. De 102 campos, 50 no ten\u00edan un nombre que un lector de pantalla pudiera leer: pulsar la etiqueta encima de una casilla no hac\u00eda nada, y ning\u00fan gestor de contrase\u00f1as ofrec\u00eda rellenar ni guardar nada \u2014 ni siquiera en las p\u00e1ginas de inicio de sesi\u00f3n y registro. Con el rat\u00f3n los formularios parec\u00edan correctos, y por eso nadie se dio cuenta.',
          'Do ka\u017cdego pola na stronie mo\u017cna teraz dotrze\u0107 przez jego etykiet\u0119. Z 102 p\u00f3l 50 nie mia\u0142o nazwy, kt\u00f3r\u0105 m\u00f3g\u0142by odczyta\u0107 czytnik ekranu: klikni\u0119cie etykiety nad polem nic nie robi\u0142o, a \u017caden mened\u017cer hase\u0142 nie proponowa\u0142 wype\u0142nienia ani zapisania \u2014 nawet na stronach logowania i rejestracji. Przy myszce formularze wygl\u0105da\u0142y poprawnie, dlatego nikt tego nie zauwa\u017cy\u0142.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'In the evening the apps and the website filed things under the wrong day. From about ten at night in central Europe, a new inspection, a hornet report and a treatment marked as done were all dated to the day before. The trap catches were the worst of it: there is one count per trap per day, so an evening entry overwrote the previous day’s number instead of recording its own. Every screen now sends the day your own phone or computer shows.',
          'Abends trugen die Apps und die Website Dinge unter dem falschen Tag ein. Ab etwa zehn Uhr abends bekamen eine neue Kontrolle, eine Hornissen-Meldung und eine als erledigt markierte Behandlung den Tag davor. Am schlimmsten waren die Fallenfänge: es gibt eine Zahl pro Falle und Tag, also überschrieb ein Eintrag am Abend die Zahl des Vortags statt seine eigene zu speichern. Jede Ansicht schickt jetzt den Tag, den dein eigenes Gerät anzeigt.',
          'Le soir, les applications et le site enregistraient les choses au mauvais jour. À partir de vingt-deux heures environ en Europe centrale, une nouvelle visite, un signalement de frelon et un traitement marqué comme fait étaient datés de la veille. Le pire était les captures de pièges : il y a un comptage par piège et par jour, donc une saisie du soir écrasait le chiffre de la veille au lieu d’enregistrer le sien. Chaque écran envoie désormais le jour qu’affiche votre propre appareil.',
          'Por la tarde, las apps y la web guardaban las cosas con el día equivocado. A partir de las diez de la noche aproximadamente en Europa central, una revisión nueva, un aviso de avispón y un tratamiento marcado como hecho llevaban la fecha del día anterior. Lo peor eran las capturas de las trampas: hay un recuento por trampa y día, así que una entrada de la tarde sobrescribía la cifra del día anterior en lugar de guardar la suya. Ahora cada pantalla envía el día que muestra tu propio dispositivo.',
          'Wieczorem aplikacje i strona zapisywały rzeczy pod niewłaściwym dniem. Od około dwudziestej drugiej w Europie środkowej nowy przegląd, zgłoszenie szerszenia i zabieg oznaczony jako wykonany dostawały datę dnia poprzedniego. Najgorzej było z odłowami z pułapek: na pułapkę i dzień przypada jedna liczba, więc wieczorny wpis nadpisywał liczbę z poprzedniego dnia zamiast zapisać własną. Każdy ekran wysyła teraz dzień, który pokazuje twoje własne urządzenie.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'The reminder for a hive that has never been inspected could be a day out. It was worked out from two clocks at once — the day the hive was created, counted in one time zone, and today, counted in another. The one job of that date is to say when, so it now has a single answer.',
          'Die Erinnerung für ein Volk, das noch nie kontrolliert wurde, konnte einen Tag daneben liegen. Sie wurde aus zwei Uhren zugleich berechnet — der Tag, an dem das Volk angelegt wurde, in einer Zeitzone gezählt, und heute, in einer anderen. Die einzige Aufgabe dieses Datums ist zu sagen, wann — also gibt es jetzt nur noch eine Antwort.',
          'Le rappel pour une ruche jamais visitée pouvait être décalé d’un jour. Il était calculé à partir de deux horloges à la fois : le jour de création de la ruche, compté dans un fuseau, et aujourd’hui, compté dans un autre. Le seul rôle de cette date est de dire quand, elle n’a donc plus qu’une seule réponse.',
          'El recordatorio de una colmena que nunca se ha revisado podía fallar por un día. Se calculaba con dos relojes a la vez: el día en que se creó la colmena, contado en una zona horaria, y hoy, contado en otra. La única tarea de esa fecha es decir cuándo, así que ahora tiene una sola respuesta.',
          'Przypomnienie dla rodziny pszczelej, której nigdy nie przeglądano, mogło się mylić o jeden dzień. Liczono je z dwóch zegarów naraz: dnia utworzenia rodziny, liczonego w jednej strefie czasowej, i dzisiaj, liczonego w innej. Jedynym zadaniem tej daty jest powiedzieć kiedy — ma więc teraz jedną odpowiedź.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'A phone set to a calendar other than the Gregorian one wrote that calendar’s year into the date. On a phone using the Thai Buddhist calendar, today is the year 2569, and that is what was being saved. Dates sent to the server are now always Gregorian, whatever the phone shows.',
          'Ein Telefon, das auf einen anderen als den gregorianischen Kalender eingestellt ist, schrieb dessen Jahr in das Datum. Auf einem Telefon mit thailändisch-buddhistischem Kalender ist heute das Jahr 2569 — und genau das wurde gespeichert. Daten, die zum Server gehen, sind jetzt immer gregorianisch, egal was das Telefon anzeigt.',
          'Un téléphone réglé sur un calendrier autre que grégorien inscrivait l’année de ce calendrier dans la date. Sur un téléphone utilisant le calendrier bouddhiste thaï, nous sommes en 2569, et c’est ce qui était enregistré. Les dates envoyées au serveur sont désormais toujours grégoriennes, quoi qu’affiche le téléphone.',
          'Un teléfono configurado con un calendario distinto del gregoriano escribía el año de ese calendario en la fecha. En un teléfono con el calendario budista tailandés, hoy es el año 2569, y eso es lo que se guardaba. Las fechas que van al servidor son ahora siempre gregorianas, sea lo que sea que muestre el teléfono.',
          'Telefon ustawiony na kalendarz inny niż grigoriański wpisywał w datę rok tego kalendarza. Na telefonie z tajskim kalendarzem buddyjskim dzisiaj jest rok 2569 — i to było zapisywane. Daty wysyłane na serwer są teraz zawsze grigoriańskie, niezależnie od tego, co pokazuje telefon.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'Two fields are called the same thing everywhere now. In German, honey frames are “Honigrahmen”, beside brood frames as “Brutrahmen” — the chart next to the field said “Honigrähmchen-Verlauf”, a third word for the same thing. In Spanish the mood field is “Comportamiento” on every platform: Android said “Estado de ánimo”, one page said “Buen humor”, and the help pages called brood frames “marcos de cría” where every screen says “Cuadros de cría”.',
          'Zwei Felder heißen jetzt überall gleich. Auf Deutsch sind Honigwaben „Honigrahmen“, passend zu „Brutrahmen“ — das Diagramm neben dem Feld sagte „Honigrähmchen-Verlauf“, ein drittes Wort für dieselbe Sache. Auf Spanisch heißt das Stimmungsfeld auf jeder Plattform „Comportamiento“: Android sagte „Estado de ánimo“, eine Seite „Buen humor“, und die Hilfeseiten nannten Brutrahmen „marcos de cría“, während jeder Bildschirm „Cuadros de cría“ sagt.',
          'Deux champs portent désormais le même nom partout. En allemand, les cadres de miel s’appellent « Honigrahmen », à côté de « Brutrahmen » pour le couvain — le graphique voisin disait « Honigrähmchen-Verlauf », un troisième mot pour la même chose. En espagnol, le champ d’humeur s’appelle « Comportamiento » sur toutes les plateformes : Android disait « Estado de ánimo », une page « Buen humor », et les pages d’aide appelaient les cadres de couvain « marcos de cría » alors que chaque écran dit « Cuadros de cría ».',
          'Dos campos se llaman ahora igual en todas partes. En alemán, los cuadros de miel son «Honigrahmen», junto a «Brutrahmen» para la cría — el gráfico de al lado decía «Honigrähmchen-Verlauf», una tercera palabra para lo mismo. En español, el campo de comportamiento se llama «Comportamiento» en todas las plataformas: Android decía «Estado de ánimo», una página «Buen humor», y las páginas de ayuda llamaban «marcos de cría» a lo que cada pantalla llama «Cuadros de cría».',
          'Dwa pola nazywają się teraz wszędzie tak samo. Po niemiecku ramki z miodem to „Honigrahmen”, obok „Brutrahmen” dla czerwiu — wykres obok pola mówił „Honigrähmchen-Verlauf”, trzecie słowo na to samo. Po hiszpańsku pole temperamentu to „Comportamiento” na każdej platformie: Android mówił „Estado de ánimo”, jedna strona „Buen humor”, a strony pomocy nazywały ramki z czerwiem „marcos de cría”, choć każdy ekran mówi „Cuadros de cría”.',
        ),
      },
    ],
  },
  {
    date: '2026-11-10',
    title: t(
      'The words the apps use, gone over one by one',
      'Die Worte der Apps, einmal durchgegangen',
      'Les mots des applications, repris un par un',
      'Las palabras de las apps, repasadas una a una',
      'Słowa aplikacji, przejrzane po kolei',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'Two sentences were not grammatical in the language they were written in. Spanish said “colmenas e revisiones” in nine places — the word for “and” only takes that form before an i sound — and the French reminder settings said “Rappels d’visite” twice. Both came from replacing one word and leaving the one in front of it alone.',
          'Zwei Sätze waren in ihrer eigenen Sprache nicht richtig. Spanisch sagte an neun Stellen „colmenas e revisiones“ — das Wort für „und“ lautet so nur vor einem i-Laut — und die französischen Erinnerungs-Einstellungen zweimal „Rappels d’visite“. Beides kam davon, ein Wort zu ersetzen und das davor stehen zu lassen.',
          'Deux phrases n’étaient pas correctes dans leur propre langue. L’espagnol disait « colmenas e revisiones » à neuf endroits — le mot pour « et » ne prend cette forme que devant un son i — et les réglages de rappels en français disaient deux fois « Rappels d’visite ». Dans les deux cas, un mot avait été remplacé sans toucher à celui qui le précédait.',
          'Dos frases no eran correctas en su propio idioma. En español decía «colmenas e revisiones» en nueve sitios — la «e» solo sustituye a la «y» ante sonido i — y los ajustes de recordatorios en francés decían dos veces «Rappels d’visite». En ambos casos se sustituyó una palabra y se dejó la de delante.',
          'Dwa zdania były niepoprawne we własnym języku. Hiszpański mówił „colmenas e revisiones” w dziewięciu miejscach — ta forma „i” występuje tylko przed dźwiękiem i — a francuskie ustawienia przypomnień dwukrotnie „Rappels d’visite”. Oba wzięły się z zamiany jednego słowa i pozostawienia tego przed nim.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'The Spanish iPhone app called a hornet a wasp. The whole tab was named “Seguimiento de avispas”, and it is about one hornet species. It also called a frame of brood a picture frame. Android had all of it right, which is how it was found.',
          'Die spanische iPhone-App nannte eine Hornisse eine Wespe. Der ganze Reiter hieß „Seguimiento de avispas“, und es geht dort um eine Hornissenart. Eine Brutwabe nannte sie einen Bilderrahmen. Android hatte alles richtig — so ist es aufgefallen.',
          'L’application iPhone en espagnol appelait un frelon une guêpe. L’onglet entier s’appelait « Seguimiento de avispas », alors qu’il traite d’une espèce de frelon. Elle appelait aussi un cadre de couvain un cadre de tableau. Android avait tout juste, ce qui a permis de le voir.',
          'La aplicación de iPhone en español llamaba avispa a un avispón. La pestaña entera se llamaba «Seguimiento de avispas», y trata de una especie de avispón. También llamaba marco a un cuadro de cría. Android lo tenía todo bien, y así se vio.',
          'Hiszpańska aplikacja na iPhone’a nazywała szerszenia osą. Cała zakładka nazywała się „Seguimiento de avispas”, a dotyczy jednego gatunku szerszenia. Ramkę z czerwiem nazywała ramą obrazu. Android miał wszystko dobrze — i tak to wyszło.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The hornet tracker had a different name on every platform, in every language. On three of the five the apps dropped “Asian”, which is the part that matters: the European hornet is protected and must not be trapped. It is now called the same thing everywhere, and that name says which species it is about.',
          'Der Hornissen-Tracker hieß auf jeder Plattform anders, in jeder Sprache. In drei von fünf ließen die Apps „asiatisch“ weg, und genau darauf kommt es an: die europäische Hornisse ist geschützt und darf nicht gefangen werden. Jetzt heißt er überall gleich, und der Name sagt, um welche Art es geht.',
          'Le suivi des frelons portait un nom différent sur chaque plateforme, dans chaque langue. Dans trois langues sur cinq, les applications omettaient « asiatique », ce qui est précisément ce qui compte : le frelon d’Europe est protégé et ne doit pas être piégé. Il porte désormais partout le même nom, et ce nom dit de quelle espèce il s’agit.',
          'El rastreador de avispas se llamaba distinto en cada plataforma y en cada idioma. En tres de los cinco, las apps omitían «asiática», que es justo lo que importa: el avispón europeo está protegido y no se debe atrapar. Ahora se llama igual en todas partes, y el nombre dice de qué especie se trata.',
          'Tropiciel szerszeni nazywał się inaczej na każdej platformie i w każdym języku. W trzech z pięciu aplikacje pomijały „azjatycki”, a to właśnie jest istotne: szerszeń europejski jest chroniony i nie wolno go odławiać. Teraz nazywa się wszędzie tak samo, i ta nazwa mówi, o jaki gatunek chodzi.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Android and the iPhone said different things in 109 places where the English was identical. German used two different words for an inspection, and each app contradicted itself about whether a frame of brood is a comb or a wooden frame — in opposite directions. Polish, for what it is worth, had not a single difference.',
          'Android und iPhone sagten an 109 Stellen Verschiedenes, wo das Englische identisch war. Deutsch benutzte zwei Wörter für eine Kontrolle, und jede App widersprach sich selbst, ob eine Brutwabe eine Wabe oder ein Rähmchen ist — und zwar jeweils andersherum. Polnisch hatte, der Ordnung halber, keine einzige Abweichung.',
          'Android et l’iPhone disaient des choses différentes à 109 endroits où l’anglais était identique. L’allemand employait deux mots pour une visite, et chaque application se contredisait sur la nature d’un cadre de couvain — chacune dans l’autre sens. Le polonais, pour mémoire, n’avait pas une seule différence.',
          'Android y el iPhone decían cosas distintas en 109 sitios donde el inglés era idéntico. El alemán usaba dos palabras para una revisión, y cada aplicación se contradecía sobre qué es un cuadro de cría, cada una al revés de la otra. El polaco, para que quede dicho, no tenía ni una sola diferencia.',
          'Android i iPhone mówiły co innego w 109 miejscach, gdzie angielski był identyczny. Niemiecki używał dwóch słów na przegląd, a każda aplikacja sama sobie przeczyła, czym jest ramka z czerwiem — każda odwrotnie. Polski, dla porządku, nie miał ani jednej różnicy.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Every link in the website’s navigation dropped the language. It was invisible in normal use, because a cookie redirected you back; it broke when someone sent you a page in their language and your browser was set to another, and it meant search engines never saw the translated site link to itself.',
          'Jeder Link in der Navigation der Website verlor die Sprache. Im Alltag war das nicht zu sehen, weil ein Cookie zurückleitete; es brach, wenn jemand dir eine Seite in seiner Sprache schickte und dein Browser auf eine andere stand — und es hieß, dass Suchmaschinen die übersetzte Website nie auf sich selbst verweisen sahen.',
          'Chaque lien de la navigation du site perdait la langue. Invisible à l’usage, parce qu’un cookie vous ramenait ; cassé dès que quelqu’un vous envoyait une page dans sa langue alors que votre navigateur était dans une autre. Et les moteurs de recherche ne voyaient jamais le site traduit se lier à lui-même.',
          'Todos los enlaces de la navegación del sitio perdían el idioma. No se notaba en el uso normal, porque una cookie te devolvía; se rompía cuando alguien te enviaba una página en su idioma y tu navegador estaba en otro. Y los buscadores nunca veían el sitio traducido enlazarse a sí mismo.',
          'Każdy link w nawigacji strony tracił język. W normalnym użyciu nie było tego widać, bo ciasteczko cofało cię z powrotem; psuło się, gdy ktoś przysłał ci stronę w swoim języku, a twoja przeglądarka była w innym. I wyszukiwarki nigdy nie widziały, by przetłumaczona strona linkowała do siebie.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Eleven public pages now carry a title and a description of their own, in all five languages. They all shared the home page’s before, so a browser with several tabs open showed the same words on each.',
          'Elf öffentliche Seiten tragen jetzt einen eigenen Titel und eine eigene Beschreibung, in allen fünf Sprachen. Vorher teilten sie den der Startseite — wer mehrere Reiter offen hatte, sah auf jedem dieselben Worte.',
          'Onze pages publiques ont désormais leur propre titre et leur propre description, dans les cinq langues. Elles partageaient celui de l’accueil : avec plusieurs onglets ouverts, on lisait les mêmes mots sur chacun.',
          'Once páginas públicas tienen ya título y descripción propios, en los cinco idiomas. Antes compartían el de la portada: con varias pestañas abiertas se leían las mismas palabras en todas.',
          'Jedenaście publicznych stron ma teraz własny tytuł i opis, we wszystkich pięciu językach. Wcześniej dzieliły tytuł strony głównej — przy kilku otwartych kartach na każdej było to samo.',
        ),
      },
    ],
  },
  {
    date: '2026-11-09',
    title: t(
      'The scanner shows you where to aim',
      'Der Scanner zeigt, wohin du zielen sollst',
      'Le scanner montre où viser',
      'El escáner muestra dónde apuntar',
      'Skaner pokazuje, gdzie celować',
    ),
    items: [
      {
        kind: 'fixed',
        text: t(
          'The scan screen on Android showed a live camera picture and nothing else: no frame to aim with, and no line saying what it wanted. It now draws an amber frame and the sentence iPhone has always shown. The frame was in the code from the beginning — drawn in a colour with no opacity, so it was never once visible on a phone.',
          'Der Scan-Bildschirm auf Android zeigte ein Kamerabild und sonst nichts: keinen Rahmen zum Zielen und keinen Satz, der sagt, was er will. Jetzt zeichnet er einen amberfarbenen Rahmen und den Satz, den das iPhone immer schon zeigt. Den Rahmen gab es von Anfang an im Code — in einer Farbe ohne Deckkraft, also war er auf keinem Telefon je zu sehen.',
          'L’écran de scan sur Android affichait une image de la caméra et rien d’autre : aucun cadre pour viser, aucune phrase disant ce qu’il attendait. Il dessine désormais un cadre ambre et la phrase que l’iPhone affiche depuis toujours. Le cadre était dans le code depuis le début — dessiné dans une couleur sans opacité, donc jamais visible sur un téléphone.',
          'La pantalla de escaneo en Android mostraba una imagen de la cámara y nada más: ni marco para apuntar, ni una frase que dijera qué quería. Ahora dibuja un marco ámbar y la frase que el iPhone ha mostrado siempre. El marco estaba en el código desde el principio — dibujado en un color sin opacidad, así que nunca llegó a verse en un teléfono.',
          'Ekran skanowania na Androidzie pokazywał obraz z aparatu i nic poza tym: żadnej ramki do celowania ani zdania mówiącego, czego oczekuje. Teraz rysuje bursztynową ramkę i zdanie, które iPhone pokazuje od zawsze. Ramka była w kodzie od początku — narysowana w kolorze bez krycia, więc nigdy nie pojawiła się na żadnym telefonie.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Four screens showed a value from the server instead of its translation: the hive type on the Android hive list, the queen colour on an Android inspection, and the colony mood on the iPhone hive page and in its statistics. A German beekeeper read "Top Bar" where the edit dialog on the same screen said "Oberträgerbeute". The translations existed the whole time — nothing looked them up.',
          'Vier Bildschirme zeigten einen Wert vom Server statt seiner Übersetzung: den Beutentyp in der Android-Volksliste, die Königinnenfarbe in einer Android-Kontrolle und die Stimmung des Volkes auf der iPhone-Volkseite und in deren Statistik. Ein deutscher Imker las „Top Bar“, wo der Bearbeiten-Dialog auf demselben Bildschirm „Oberträgerbeute“ sagte. Die Übersetzungen gab es die ganze Zeit — niemand schlug sie nach.',
          'Quatre écrans affichaient une valeur du serveur au lieu de sa traduction : le type de ruche dans la liste Android, la couleur de la reine dans une visite Android, et l\'humeur de la colonie sur la page ruche de l\'iPhone et dans ses statistiques. Un apiculteur allemand lisait « Top Bar » là où la boîte d\'édition du même écran disait « Oberträgerbeute ». Les traductions existaient depuis toujours — personne ne les consultait.',
          'Cuatro pantallas mostraban un valor del servidor en lugar de su traducción: el tipo de colmena en la lista de Android, el color de la reina en una revisión de Android, y el humor de la colonia en la página de colmena del iPhone y en sus estadísticas. Un apicultor alemán leía «Top Bar» donde el diálogo de edición de la misma pantalla decía «Oberträgerbeute». Las traducciones existían desde siempre — nadie las consultaba.',
          'Cztery ekrany pokazywały wartość z serwera zamiast jej tłumaczenia: typ ula na androidowej liście rodzin, kolor matki w androidowym przeglądzie oraz nastrój rodziny na iPhone\'owej stronie rodziny i w jej statystykach. Niemiecki pszczelarz czytał „Top Bar” tam, gdzie okno edycji na tym samym ekranie mówiło „Oberträgerbeute”. Tłumaczenia istniały przez cały czas — nikt do nich nie sięgał.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Six labels on Android — hive type, forage, two hornet statuses, an advice label — were drawn as chips, which are buttons. They rippled when tapped and did nothing, and a screen reader offered each one as something to activate. They are labels now, as they always were on iPhone.',
          'Sechs Beschriftungen auf Android — Beutentyp, Tracht, zwei Hornissen-Status, ein Hinweis-Etikett — waren als Chips gezeichnet, und Chips sind Schaltflächen. Sie reagierten auf einen Tipp und taten nichts, und die Sprachausgabe bot jede davon als etwas zum Auslösen an. Jetzt sind es Beschriftungen, so wie auf dem iPhone immer schon.',
          'Six libellés sur Android — type de ruche, miellée, deux statuts de frelon, une étiquette de conseil — étaient dessinés comme des chips, c\'est-à-dire des boutons. Ils réagissaient au toucher sans rien faire, et un lecteur d\'écran proposait chacun comme une action. Ce sont désormais des libellés, comme sur iPhone depuis toujours.',
          'Seis etiquetas en Android — tipo de colmena, floración, dos estados de avispa, una etiqueta de consejo — estaban dibujadas como chips, que son botones. Respondían al toque sin hacer nada, y un lector de pantalla ofrecía cada una como algo que activar. Ahora son etiquetas, como siempre lo fueron en el iPhone.',
          'Sześć etykiet na Androidzie — typ ula, pożytek, dwa statusy szerszeń, etykieta porady — narysowano jako chipy, czyli przyciski. Reagowały na dotknięcie i nic nie robiły, a czytnik ekranu oferował każdą jako coś do uruchomienia. Teraz są etykietami, tak jak na iPhonie od zawsze.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The Scan tab on iPhone opens the camera, as it does on Android. It used to be a page with a glyph, a sentence and a button, with the scanner behind it in a sheet — one tap too many at the hive, in gloves. What the page said is now drawn over the preview.',
          'Der Scan-Reiter auf dem iPhone öffnet die Kamera, wie auf Android. Er war eine Seite mit Glyphe, Satz und Knopf, den Scanner dahinter in einem Blatt — am Volk, mit Handschuhen, ein Tipp zu viel. Was die Seite sagte, steht jetzt über der Vorschau.',
          'L\'onglet Scan sur iPhone ouvre la caméra, comme sur Android. C\'était une page avec un glyphe, une phrase et un bouton, le scanner derrière dans une feuille — une tape de trop à la ruche, avec des gants. Ce que disait la page est désormais dessiné sur l\'aperçu.',
          'La pestaña Escanear en el iPhone abre la cámara, como en Android. Era una página con un glifo, una frase y un botón, con el escáner detrás en una hoja — un toque de más en la colmena, con guantes. Lo que decía la página se dibuja ahora sobre la vista previa.',
          'Zakładka Skanuj na iPhonie otwiera aparat, tak jak na Androidzie. Była stroną z symbolem, zdaniem i przyciskiem, a skaner czekał za nią w arkuszu — o jedno dotknięcie za dużo przy ulu, w rękawicach. To, co mówiła strona, rysuje się teraz nad podglądem.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The German iPhone app said "Sie" on a dozen screens and "du" on the rest, often one after the other. It now says "du" everywhere, as the website and the Android app already did.',
          'Die deutsche iPhone-App sagte auf einem Dutzend Bildschirmen „Sie" und auf dem Rest „du", oft direkt nacheinander. Jetzt sagt sie überall „du", so wie die Website und die Android-App es schon taten.',
          'L’application iPhone en allemand disait « Sie » sur une douzaine d’écrans et « du » sur les autres, souvent l’un après l’autre. Elle dit désormais « du » partout, comme le site et l’application Android le faisaient déjà.',
          'La aplicación de iPhone en alemán decía «Sie» en una docena de pantallas y «du» en el resto, a menudo una tras otra. Ahora dice «du» en todas partes, como ya hacían la web y la aplicación de Android.',
          'Niemiecka aplikacja na iPhone’a mówiła „Sie" na kilkunastu ekranach i „du" na pozostałych, często jedno po drugim. Teraz wszędzie mówi „du", tak jak strona i aplikacja na Androida już to robiły.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'Two pictures in the help pages had not been retaken since June and showed an interface that no longer exists — a navigation bar with three tabs instead of five. Their captions described fields that were not in the picture. Both are now taken by the same script as the rest, so they cannot fall behind again.',
          'Zwei Bilder in den Hilfeseiten waren seit Juni nicht neu aufgenommen worden und zeigten eine Oberfläche, die es nicht mehr gibt — eine Navigationsleiste mit drei statt fünf Reitern. Ihre Unterschriften beschrieben Felder, die gar nicht im Bild waren. Beide nimmt jetzt dasselbe Skript auf wie den Rest, damit sie nicht wieder zurückfallen können.',
          'Deux images des pages d’aide n’avaient pas été reprises depuis juin et montraient une interface qui n’existe plus — une barre de navigation à trois onglets au lieu de cinq. Leurs légendes décrivaient des champs absents de l’image. Les deux sont désormais prises par le même script que les autres et ne peuvent plus prendre de retard.',
          'Dos imágenes de las páginas de ayuda no se habían vuelto a tomar desde junio y mostraban una interfaz que ya no existe — una barra de navegación con tres pestañas en lugar de cinco. Sus pies describían campos que no estaban en la imagen. Ahora las toma el mismo script que el resto, así que no pueden volver a quedarse atrás.',
          'Dwa obrazy na stronach pomocy nie były odnawiane od czerwca i pokazywały interfejs, który już nie istnieje — pasek nawigacji z trzema zakładkami zamiast pięciu. Ich podpisy opisywały pola, których na obrazie nie było. Oba wykonuje teraz ten sam skrypt co pozostałe, więc nie mogą znów zostać w tyle.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'A sign-in that was refused said "HTTP 401 Unauthorized" on Android and "Session expired. Please sign in again" on iPhone. The first said nothing at all; the second was untrue and asked you to do the very thing you had just done. Both now show the sentence the server wrote — wrong password, unknown address, a mail that was never confirmed. Behind the iPhone one sat a larger fault: the app looked for the server’s message in a field the backend never sends, so every rejected action came out as "Unknown error", not only at sign-in.',
          'Eine abgelehnte Anmeldung sagte auf Android „HTTP 401 Unauthorized“ und auf dem iPhone „Sitzung abgelaufen. Bitte erneut anmelden“. Das erste sagte gar nichts; das zweite stimmte nicht und verlangte genau das, was man gerade getan hatte. Beide zeigen jetzt den Satz, den der Server geschrieben hat — falsches Passwort, unbekannte Adresse, eine nie bestätigte Mail. Hinter dem iPhone-Fall lag ein größerer Fehler: die App suchte die Servermeldung in einem Feld, das das Backend nie sendet, also kam jede abgelehnte Handlung als „Unbekannter Fehler“ heraus, nicht nur beim Anmelden.',
          'Une connexion refusée affichait « HTTP 401 Unauthorized » sur Android et « Session expirée. Veuillez vous reconnecter » sur iPhone. La première ne disait rien ; la seconde était fausse et demandait précisément ce que l’on venait de faire. Les deux affichent désormais la phrase écrite par le serveur — mot de passe erroné, adresse inconnue, courriel jamais confirmé. Derrière le cas iPhone se cachait un défaut plus large : l’application cherchait le message du serveur dans un champ que le backend n’envoie jamais, et toute action refusée ressortait en « Erreur inconnue », pas seulement à la connexion.',
          'Un inicio de sesión rechazado decía «HTTP 401 Unauthorized» en Android y «Sesión caducada. Vuelve a iniciar sesión» en el iPhone. El primero no decía nada; el segundo no era cierto y pedía justo lo que acababas de hacer. Ambos muestran ahora la frase que escribió el servidor — contraseña incorrecta, dirección desconocida, un correo nunca confirmado. Detrás del caso del iPhone había un fallo mayor: la aplicación buscaba el mensaje del servidor en un campo que el backend nunca envía, así que toda acción rechazada salía como «Error desconocido», y no solo al iniciar sesión.',
          'Odrzucone logowanie pokazywało „HTTP 401 Unauthorized” na Androidzie i „Sesja wygasła. Zaloguj się ponownie” na iPhonie. Pierwsze nie mówiło nic; drugie było nieprawdą i żądało dokładnie tego, co właśnie zrobiłeś. Oba pokazują teraz zdanie napisane przez serwer — błędne hasło, nieznany adres, niepotwierdzona poczta. Za przypadkiem iPhone’a stał większy błąd: aplikacja szukała komunikatu serwera w polu, którego backend nigdy nie wysyła, więc każde odrzucone działanie wychodziło jako „Nieznany błąd”, nie tylko przy logowaniu.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'The iPhone app called itself 1.0.0 in Settings and in TestFlight, whichever build it was, while Android had reached 1.0.2. Only the build number ever moved; the version a person reads had not been raised since it was first written down. A tester reporting a problem with "1.0.0" was telling us nothing, so the two platforms are now pinned against each other and cannot drift again.',
          'Die iPhone-App nannte sich in den Einstellungen und in TestFlight 1.0.0, egal welcher Build es war, während Android bei 1.0.2 stand. Bewegt hat sich immer nur die Build-Nummer; die Version, die ein Mensch liest, war seit dem ersten Eintrag nie hochgezählt worden. Ein Tester, der ein Problem mit „1.0.0“ meldet, sagt uns damit nichts, also sind die beiden Plattformen jetzt aneinander festgemacht und können nicht wieder auseinanderlaufen.',
          'L’application iPhone s’appelait 1.0.0 dans les réglages et dans TestFlight, quelle que soit la version, alors qu’Android était à 1.0.2. Seul le numéro de build bougeait ; la version que lit une personne n’avait jamais été augmentée depuis sa première écriture. Un testeur signalant un problème avec « 1.0.0 » ne nous apprenait rien ; les deux plateformes sont désormais liées et ne peuvent plus diverger.',
          'La aplicación de iPhone se llamaba 1.0.0 en los ajustes y en TestFlight, fuera la compilación que fuera, mientras Android llegaba a 1.0.2. Solo se movía el número de compilación; la versión que lee una persona no se había subido desde que se escribió por primera vez. Un probador que informa de un problema con «1.0.0» no nos dice nada, así que ambas plataformas están ahora sujetas la una a la otra y no pueden volver a separarse.',
          'Aplikacja na iPhone’a nazywała się 1.0.0 w ustawieniach i w TestFlight, niezależnie od kompilacji, podczas gdy Android dotarł do 1.0.2. Zmieniał się tylko numer kompilacji; wersja, którą czyta człowiek, nie była podnoszona od pierwszego zapisu. Tester zgłaszający problem z „1.0.0” nie mówił nam nic, więc obie platformy są teraz związane ze sobą i nie mogą się znów rozejść.',
        ),
      },
    ],
  },
  {
    date: '2026-11-06',
    title: t(
      'Say whether the beekeeping year fits where you are',
      'Sag, ob das Imkerjahr bei dir passt',
      'Dites si l’année apicole correspond chez vous',
      'Di si el año apícola encaja donde estás',
      'Powiedz, czy rok pasieczny pasuje u Ciebie',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'A questionnaire about all 38 entries of the beekeeping year, open to anybody and without an account. Give a country and a postal code and you rate the dates you would actually see, not the ones written for central Germany: it fits, it happens later here, it happens earlier here, it is not done here at all — with a size in days and a note if you have one. Entries you leave alone are not sent.',
          'Ein Fragebogen zu allen 38 Einträgen des Imkerjahres, offen für alle und ohne Konto. Mit Land und Postleitzahl bewertest du die Daten, die du wirklich sehen würdest, nicht die für Mitteldeutschland geschriebenen: passt, bei mir später, bei mir früher, gilt hier nicht — mit einer Größe in Tagen und einer Anmerkung, wenn du eine hast. Einträge, die du auslässt, werden nicht gesendet.',
          'Un questionnaire sur les 38 entrées de l’année apicole, ouvert à tous et sans compte. Avec un pays et un code postal, vous évaluez les dates que vous verriez vraiment, et non celles écrites pour le centre de l’Allemagne : ça colle, plus tard ici, plus tôt ici, pas d’usage ici — avec une durée en jours et une remarque si vous en avez une. Les entrées que vous laissez ne sont pas envoyées.',
          'Un cuestionario sobre las 38 entradas del año apícola, abierto a cualquiera y sin cuenta. Con un país y un código postal valoras las fechas que verías de verdad, no las escritas para el centro de Alemania: encaja, más tarde aquí, más temprano aquí, aquí no se hace — con un tamaño en días y una nota si la tienes. Las entradas que dejes sin marcar no se envían.',
          'Ankieta o wszystkich 38 wpisach roku pasiecznego, otwarta dla każdego i bez konta. Po podaniu kraju i kodu pocztowego oceniasz daty, które naprawdę byś widział, a nie napisane dla środkowych Niemiec: pasuje, u mnie później, u mnie wcześniej, tu się tego nie robi — z wielkością w dniach i uwagą, jeśli ją masz. Pominięte wpisy nie są wysyłane.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Both apps ask the question where you are already looking at the dates: under the year, in the list and in the picture, "Do these dates fit where your bees are?" opens the questionnaire in the browser.',
          'Beide Apps stellen die Frage dort, wo du die Daten schon ansiehst: unter dem Jahr, in der Liste wie im Bild, öffnet „Passen diese Daten dort, wo deine Bienen stehen?" den Fragebogen im Browser.',
          'Les deux applications posent la question là où vous regardez déjà les dates : sous l’année, en liste comme en image, « Ces dates correspondent-elles à l’endroit où sont vos abeilles ? » ouvre le questionnaire dans le navigateur.',
          'Ambas aplicaciones hacen la pregunta donde ya estás mirando las fechas: bajo el año, en la lista y en la imagen, «¿Encajan estas fechas donde están tus abejas?» abre el cuestionario en el navegador.',
          'Obie aplikacje zadają pytanie tam, gdzie już patrzysz na daty: pod rokiem, na liście i na obrazie, „Czy te daty pasują tam, gdzie stoją Twoje pszczoły?" otwiera ankietę w przeglądarce.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Nothing you send moves a date on its own. Ratings within 150 km of each other are grouped, a group needs at least five beekeepers, and the median correction then waits for somebody who knows the region. Once approved, the timeline says how many beekeepers it rests on.',
          'Nichts, was du sendest, verschiebt allein ein Datum. Bewertungen im Umkreis von 150 km werden zusammengefasst, eine Gruppe braucht mindestens fünf Imker, und die mittlere Korrektur wartet dann auf jemanden, der die Region kennt. Ist sie freigegeben, nennt der Zeitstrahl, auf wie vielen Imkern sie beruht.',
          'Rien de ce que vous envoyez ne déplace une date à soi seul. Les avis à moins de 150 km les uns des autres sont regroupés, un groupe a besoin d’au moins cinq apiculteurs, et la correction médiane attend ensuite quelqu’un qui connaît la région. Une fois validée, la chronologie indique sur combien d’apiculteurs elle repose.',
          'Nada de lo que envíes mueve una fecha por sí solo. Las valoraciones a menos de 150 km entre sí se agrupan, un grupo necesita al menos cinco apicultores, y la corrección mediana espera después a alguien que conozca la región. Una vez aprobada, la cronología dice en cuántos apicultores se apoya.',
          'Nic, co wyślesz, samo nie przesuwa daty. Oceny w promieniu 150 km od siebie są grupowane, grupa potrzebuje co najmniej pięciu pszczelarzy, a mediana poprawki czeka potem na kogoś, kto zna region. Po zatwierdzeniu oś czasu podaje, na ilu pszczelarzach się opiera.',
        ),
      },
    ],
  },
  {
    date: '2026-11-05',
    title: t(
      'The year as a picture on the iPhone and on Android too',
      'Das Jahr als Bild auch auf dem iPhone und auf Android',
      'L’année en image sur iPhone et sur Android aussi',
      'El año como imagen también en el iPhone y en Android',
      'Rok jako obraz także na iPhonie i na Androidzie',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'The beekeeping year as a ribbon in both apps, under the same two names as on the website: List and Overview. On a phone the picture is drawn wider than the screen and the year is dragged sideways — a month gets 90 points instead of 30, which is the difference between readable and not.',
          'Das Imkerjahr als Band in beiden Apps, unter denselben zwei Namen wie auf der Webseite: Liste und Übersicht. Auf dem Handy wird das Bild breiter als der Bildschirm gezeichnet und das Jahr seitlich durchgezogen — ein Monat bekommt 90 statt 30 Punkte, und das ist der Unterschied zwischen lesbar und nicht.',
          'L’année apicole en ruban dans les deux applications, sous les mêmes deux noms que sur le site : Liste et Vue d’ensemble. Sur un téléphone, l’image est dessinée plus large que l’écran et l’année se fait glisser latéralement — un mois reçoit 90 points au lieu de 30, ce qui fait la différence entre lisible et non.',
          'El año apícola como banda en ambas aplicaciones, con los mismos dos nombres que en el sitio: Lista y Vista general. En el móvil la imagen se dibuja más ancha que la pantalla y el año se arrastra de lado: un mes recibe 90 puntos en vez de 30, que es la diferencia entre legible y no.',
          'Rok pasieczny jako wstęga w obu aplikacjach, pod tymi samymi dwiema nazwami co na stronie: Lista i Przegląd. Na telefonie obraz jest rysowany szerzej niż ekran, a rok przeciąga się na boki — miesiąc dostaje 90 punktów zamiast 30, a to różnica między czytelnym i nieczytelnym.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'The photographs are in both apps as well, in the list and in the picture: the plant in flower, a capped queen cell, the mite on a bee. They are carried inside the app rather than fetched, so they are there at the apiary where there is no signal.',
          'Die Fotos sind nun auch in beiden Apps, in der Liste und im Bild: die Pflanze in Blüte, eine verdeckelte Weiselzelle, die Milbe auf der Biene. Sie liegen in der App und werden nicht geladen — damit sie am Bienenstand da sind, wo kein Netz ist.',
          'Les photos sont aussi dans les deux applications, dans la liste et dans l’image : la plante en fleur, une cellule royale operculée, le varroa sur une abeille. Elles sont embarquées dans l’application et non téléchargées, pour être là au rucher où il n’y a pas de réseau.',
          'Las fotos están también en ambas aplicaciones, en la lista y en la imagen: la planta en flor, una celda real operculada, el ácaro sobre una abeja. Van dentro de la aplicación y no se descargan, para que estén en el colmenar donde no hay cobertura.',
          'Zdjęcia są też w obu aplikacjach, na liście i na obrazie: roślina w kwiecie, zasklepiony matecznik, roztocz na pszczole. Są w aplikacji, a nie pobierane — żeby były w pasiece, gdzie nie ma sieci.',
        ),
      },
    ],
  },
  {
    date: '2026-11-05',
    title: t(
      'The beekeeping year as a picture, and a way to tell us things',
      'Das Imkerjahr als Bild, und ein Weg, uns etwas zu sagen',
      'L’année apicole en image, et un moyen de nous dire les choses',
      'El año apícola como imagen, y una forma de decirnos cosas',
      'Rok pasieczny jako obraz i sposób, by nam coś powiedzieć',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Send feedback, in Settings right under Help, on the website and in both apps. On Android it opens the Play listing, on the iPhone and the website a mail with the version already in the subject.',
          'Rückmeldung geben, in den Einstellungen direkt unter Hilfe, auf der Webseite und in beiden Apps. Auf Android öffnet es den Play-Eintrag, auf dem iPhone und der Webseite eine Mail mit der Version schon im Betreff.',
          'Envoyer un retour, dans les réglages juste sous l’aide, sur le site et dans les deux applications. Sur Android cela ouvre la fiche Play, sur iPhone et sur le site un courriel avec la version déjà dans l’objet.',
          'Enviar comentarios, en los ajustes justo debajo de la ayuda, en el sitio y en ambas aplicaciones. En Android abre la ficha de Play; en el iPhone y en el sitio, un correo con la versión ya en el asunto.',
          'Prześlij opinię, w ustawieniach tuż pod pomocą, na stronie i w obu aplikacjach. Na Androidzie otwiera wpis w Play, na iPhonie i na stronie wiadomość z wersją już w temacie.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'The beekeeping year as a ribbon on the website: the whole year in one picture, a row per subject and a bar per job, with a photograph of the thing itself — the plant in flower, a capped queen cell, the mite on a bee. On a phone the year runs down the screen instead.',
          'Das Imkerjahr als Band auf der Webseite: das ganze Jahr in einem Bild, eine Zeile je Thema und ein Balken je Aufgabe, mit einem Foto der Sache selbst — die Pflanze in Blüte, eine verdeckelte Weiselzelle, die Milbe auf der Biene. Auf dem Handy läuft das Jahr stattdessen senkrecht.',
          'L’année apicole en ruban sur le site : toute l’année en une image, une ligne par sujet et une barre par travail, avec une photo de la chose même — la plante en fleur, une cellule royale operculée, le varroa sur une abeille. Sur téléphone, l’année défile verticalement.',
          'El año apícola como banda en el sitio: todo el año en una imagen, una fila por tema y una barra por tarea, con una foto de la cosa misma: la planta en flor, una celda real operculada, el ácaro sobre una abeja. En el móvil el año va en vertical.',
          'Rok pasieczny jako wstęga na stronie: cały rok na jednym obrazie, wiersz na temat i belka na zadanie, ze zdjęciem samej rzeczy — rośliny w kwiecie, zasklepionego matecznika, roztocza na pszczole. Na telefonie rok biegnie pionowo.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'The beekeeping year now says when to harvest chestnut, lavender and sunflower honey. Those three were moves with no harvest: the year said where to drive and never what to do with what came of it.',
          'Das Imkerjahr sagt jetzt, wann Kastanien-, Lavendel- und Sonnenblumenhonig zu ernten ist. Diese drei waren Wanderungen ohne Ernte: Das Jahr sagte, wohin zu fahren ist, und nie, was mit dem wird, was dabei herauskommt.',
          'L’année apicole dit désormais quand récolter les miels de châtaignier, de lavande et de tournesol. Ces trois-là étaient des transhumances sans récolte : l’année disait où aller et jamais quoi faire de ce qui en venait.',
          'El año apícola ya dice cuándo cosechar las mieles de castaño, lavanda y girasol. Esas tres eran traslados sin cosecha: el año decía adónde ir y nunca qué hacer con lo que salía de ello.',
          'Rok pasieczny mówi teraz, kiedy zbierać miód kasztanowy, lawendowy i słonecznikowy. Te trzy były wędrówkami bez zbioru: rok mówił, dokąd jechać, i nigdy, co zrobić z tym, co z tego wyszło.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          '"Last honey harvest of the season" was not the last: lavender, sunflower and heather are all harvested after it. It is called "Supers off: treatment and feeding start now", which is what it is for — it sits in late July because the varroa treatment and the feeding follow it, not because nothing else is harvested.',
          '„Letzte Honigernte der Saison" war nicht die letzte: Lavendel, Sonnenblume und Heide werden danach geerntet. Sie heißt jetzt „Honigräume ab: jetzt beginnen Behandlung und Fütterung", und das ist auch ihr Zweck — sie steht Ende Juli, weil Varroabehandlung und Fütterung folgen, nicht weil nichts mehr geerntet wird.',
          '« Dernière récolte de la saison » ne l’était pas : lavande, tournesol et bruyère se récoltent après. Elle s’appelle désormais « Hausses retirées : traitement et nourrissement commencent », ce qui est sa raison d’être — fin juillet parce que le traitement et le nourrissement suivent, non parce que plus rien ne se récolte.',
          '«Última cosecha de la temporada» no lo era: lavanda, girasol y brezo se cosechan después. Ahora se llama «Alzas fuera: empiezan el tratamiento y la alimentación», que es su razón de ser: está a finales de julio porque el tratamiento y la alimentación vienen después, no porque ya no se coseche nada.',
          '„Ostatnie miodobranie sezonu" nie było ostatnie: lawendę, słonecznik i wrzos zbiera się po nim. Nazywa się teraz „Nadstawki zdjęte: zaczynają się zabieg i karmienie" — i po to jest: stoi pod koniec lipca, bo po nim następują zabieg i karmienie, a nie dlatego, że nic się już nie zbiera.',
        ),
      },
    ],
  },
  {
    date: '2026-10-07',
    title: t(
      'Home screen, treatments, moving hives and working together',
      'Startseite, Behandlungen, Verlagern und Zusammenarbeiten',
      'Accueil, traitements, déplacements et travail à plusieurs',
      'Inicio, tratamientos, traslados y trabajo en equipo',
      'Ekran główny, zabiegi, przewożenie rodzin i wspólna praca',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Home screen at the top of the apiary list: the next inspection, the state of the hives and upcoming treatments, and now and then an announcement card. No advertising network, no tracking.',
          'Startseite oben in der Bienenstand-Liste: die nächste Kontrolle, der Zustand der Völker und anstehende Behandlungen, und ab und zu eine Mitteilung. Kein Werbenetzwerk, kein Tracking.',
          'Accueil en haut de la liste des ruchers : la prochaine visite, l’état des ruches et les traitements à venir, et de temps en temps une annonce. Pas de régie publicitaire, pas de suivi.',
          'Inicio al principio de la lista de colmenares: la próxima revisión, el estado de las colmenas y los tratamientos próximos, y de vez en cuando un anuncio. Sin red publicitaria y sin rastreo.',
          'Ekran główny na górze listy pasiek: następny przegląd, stan rodzin i nadchodzące zabiegi, a od czasu do czasu karta z ogłoszeniem. Bez sieci reklamowej, bez śledzenia.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Planned treatments for a hive or for all hives of an apiary, with product, day and note. Mark them done, reopen or delete them.',
          'Geplante Behandlungen für ein Volk oder alle Völker eines Bienenstands, mit Mittel, Tag und Notiz. Erledigen, wieder öffnen oder löschen.',
          'Traitements planifiés pour une ruche ou toutes les ruches d’un rucher, avec produit, jour et note. Les marquer comme faits, les rouvrir ou les supprimer.',
          'Tratamientos planificados para una colmena o todas las de un colmenar, con producto, día y nota. Marcarlos como hechos, reabrirlos o eliminarlos.',
          'Zaplanowane zabiegi dla rodziny lub dla wszystkich rodzin pasieki, z preparatem, dniem i notatką. Oznaczaj je jako zrobione, otwieraj ponownie lub usuwaj.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Moving hives between your apiaries, with day, forage and note. Each hive keeps the history of where it has stood, a map draws every journey, and a shortcut sends hives back to where they came from.',
          'Völker zwischen deinen Bienenständen verlagern, mit Tag, Tracht und Notiz. Jedes Volk behält die Geschichte seiner Standorte, eine Karte zeichnet jeden Weg, und eine Schnellwahl schickt Völker dorthin zurück, wo sie herkamen.',
          'Déplacer des ruches entre vos ruchers, avec jour, miellée et note. Chaque ruche garde l’historique de ses emplacements, une carte dessine chaque parcours et un raccourci les renvoie d’où elles venaient.',
          'Trasladar colmenas entre tus colmenares, con día, flora y nota. Cada colmena conserva el historial de dónde ha estado, un mapa dibuja cada recorrido y un atajo las devuelve a donde estaban.',
          'Przewożenie rodzin między twoimi pasiekami, z dniem, pożytkiem i notatką. Każda rodzina zachowuje historię miejsc, w których stała, mapa rysuje każdą podróż, a skrót odsyła rodziny tam, skąd przyjechały.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Working together: invite another beekeeper by e-mail to an apiary or to single hives. Invitations are accepted in the app, on the website or through the link in the e-mail.',
          'Zusammenarbeiten: Lade einen anderen Imker per E-Mail zu einem Bienenstand oder einzelnen Völkern ein. Einladungen nimmst du in der App, auf der Webseite oder über den Link in der E-Mail an.',
          'Travailler ensemble : invitez un autre apiculteur par e-mail sur un rucher ou sur quelques ruches. Les invitations s’acceptent dans l’application, sur le site ou par le lien de l’e-mail.',
          'Trabajar juntos: invita por correo a otro apicultor a un colmenar o a colmenas sueltas. Las invitaciones se aceptan en la app, en la web o con el enlace del correo.',
          'Wspólna praca: zaproś innego pszczelarza e-mailem do pasieki lub do pojedynczych rodzin. Zaproszenia przyjmuje się w aplikacji, w serwisie lub przez link z e-maila.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'A hive can now be made by hand in both apps: the amber New Hive button on the apiary page, no printed sticker needed. The sticker can still be used to open and set up a hive.',
          'Ein Volk lässt sich jetzt in beiden Apps von Hand anlegen: der bernsteinfarbene Knopf „Neues Volk“ auf der Seite des Bienenstands, ohne gedruckten Aufkleber. Der Aufkleber lässt sich weiter zum Öffnen und Einrichten nutzen.',
          'Une ruche peut maintenant être créée à la main dans les deux applications : le bouton ambre « Nouvelle ruche » sur la page du rucher, sans autocollant imprimé. L’autocollant reste utilisable pour ouvrir et configurer une ruche.',
          'Ahora se puede crear una colmena a mano en ambas apps: el botón ámbar «Nueva colmena» en la página del colmenar, sin pegatina impresa. La pegatina sigue sirviendo para abrir y configurar una colmena.',
          'Rodzinę można teraz założyć ręcznie w obu aplikacjach: bursztynowy przycisk „Nowa rodzina” na stronie pasieki, bez drukowanej naklejki. Naklejka nadal służy do otwarcia i założenia rodziny.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'The beekeeping year: an endless timeline of what to do when, month by month. Feeding with candy in February, the first inspections, swarm control at least every 9 days, drone frames against varroa, when to move for which honey and when to extract it, and the preparation for winter. Set your country and postal code and the dates move to your place.',
          'Das Imkerjahr: ein endloser Zeitstrahl dessen, was wann zu tun ist, Monat für Monat. Im Februar mit Futterteig füttern, die ersten Kontrollen, Schwarmkontrolle spätestens alle 9 Tage, Drohnenrahmen gegen Varroa, wann für welchen Honig zu verlagern und wann er zu schleudern ist, und die Vorbereitung auf den Winter. Lege Land und Postleitzahl fest, und die Termine verschieben sich auf deinen Ort.',
          'L’année apicole : une frise sans fin de ce qu’il y a à faire et quand, mois par mois. Nourrir au candi en février, les premières visites, le contrôle de l’essaimage au moins tous les 9 jours, les cadres à mâles contre le varroa, quand déplacer pour quel miel et quand l’extraire, et la préparation de l’hiver. Indiquez le pays et le code postal et les dates se décalent pour votre lieu.',
          'El año apícola: una línea del tiempo interminable de qué hacer y cuándo, mes a mes. Alimentar con candy en febrero, las primeras revisiones, el control de la enjambrazón como mínimo cada 9 días, los cuadros de zánganos contra la varroa, cuándo trasladar para qué miel y cuándo extraerla, y la preparación del invierno. Indica el país y el código postal y las fechas se adaptan a tu lugar.',
          'Rok pszczelarski: niekończąca się oś czasu tego, co robić i kiedy, miesiąc po miesiącu. Karmienie ciastem cukrowym w lutym, pierwsze przeglądy, kontrola rójki najpóźniej co 9 dni, ramki trutowe przeciw Varroa, kiedy przewozić na jaki miód i kiedy go odwirować, oraz przygotowanie do zimy. Ustaw kraj i kod pocztowy, a terminy przesuną się na twoje miejsce.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Polish: the website, both apps, the e-mails and the beekeeping year are now available in Polish, in addition to English, German, French and Spanish.',
          'Polnisch: Website, beide Apps, die E-Mails und das Imkerjahr gibt es jetzt auch auf Polnisch, zusätzlich zu Englisch, Deutsch, Französisch und Spanisch.',
          'Polonais : le site, les deux applications, les e-mails et l’année apicole existent désormais aussi en polonais, en plus de l’anglais, de l’allemand, du français et de l’espagnol.',
          'Polaco: el sitio web, las dos apps, los correos y el año apícola ya están también en polaco, además de inglés, alemán, francés y español.',
          'Polski: serwis, obie aplikacje, e-maile i rok pszczelarski są teraz dostępne także po polsku, obok angielskiego, niemieckiego, francuskiego i hiszpańskiego.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'Invitations are simpler: whoever signs in with Apple or Google finds an invitation sent to that address waiting in the apiary list, with no link to paste. The envelope icon is gone from the toolbar; a link from an e-mail is still redeemed at the end of the apiary list.',
          'Einladungen sind einfacher: Wer sich mit Apple oder Google anmeldet, findet eine an diese Adresse geschickte Einladung schon in der Liste der Bienenstände, ohne einen Link einzufügen. Das Umschlag-Symbol in der Symbolleiste ist weg; ein Link aus einer E-Mail wird weiter am Ende der Liste der Bienenstände eingelöst.',
          'Les invitations sont plus simples : qui se connecte avec Apple ou Google trouve l’invitation envoyée à cette adresse déjà dans la liste des ruchers, sans lien à coller. L’icône d’enveloppe a quitté la barre ; un lien reçu par e-mail s’utilise toujours à la fin de la liste des ruchers.',
          'Las invitaciones son más sencillas: quien inicia sesión con Apple o Google encuentra la invitación enviada a esa dirección ya en la lista de colmenares, sin pegar ningún enlace. El icono de sobre ya no está en la barra; un enlace de un correo se sigue usando al final de la lista de colmenares.',
          'Zaproszenia są prostsze: kto loguje się przez Apple lub Google, znajdzie zaproszenie wysłane na ten adres już na liście pasiek, bez wklejania linku. Ikona koperty zniknęła z paska narzędzi; link z e-maila nadal realizuje się na końcu listy pasiek.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Delete QR batches that no hive uses.',
          'QR-Batches löschen, die kein Volk benutzt.',
          'Supprimer les lots de QR codes qu’aucune ruche n’utilise.',
          'Eliminar los lotes de QR que ninguna colmena usa.',
          'Usuwanie partii kodów QR, których żadna rodzina nie używa.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Release notes with the full list of features, and help pages for working together, moving hives, the home screen and treatments.',
          'Release Notes mit der vollständigen Funktionsliste und Hilfeseiten zu Zusammenarbeiten, Verlagern, Startseite und Behandlungen.',
          'Notes de version avec la liste complète des fonctions, et des pages d’aide sur le travail à plusieurs, les déplacements, l’accueil et les traitements.',
          'Notas de versión con la lista completa de funciones, y páginas de ayuda sobre trabajo en equipo, traslados, inicio y tratamientos.',
          'Informacje o wersjach z pełną listą funkcji oraz strony pomocy o wspólnej pracy, przewożeniu rodzin, ekranie głównym i zabiegach.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The Android and iPhone apps now have the same layout: tabs Apiaries, Scan, Hornets, Members and Settings; the same toolbar icons in the same order; the amber create button at the bottom right on every screen; settings in the same order.',
          'Die Apps für Android und iPhone sind jetzt gleich aufgebaut: Reiter Bienenstände, Scannen, Hornissen, Mitglieder und Einstellungen; dieselben Symbole in derselben Reihenfolge; auf jedem Bildschirm der bernsteinfarbene Anlegen-Knopf unten rechts; die Einstellungen in derselben Reihenfolge.',
          'Les applications Android et iPhone sont maintenant construites de la même façon : onglets Ruchers, Scanner, Frelons, Membres et Paramètres ; les mêmes icônes dans le même ordre ; le bouton ambre de création en bas à droite sur chaque écran ; les paramètres dans le même ordre.',
          'Las apps de Android y iPhone ahora están organizadas igual: pestañas Colmenares, Escanear, Avispas, Miembros y Ajustes; los mismos iconos en el mismo orden; el botón ámbar de crear abajo a la derecha en cada pantalla; los ajustes en el mismo orden.',
          'Aplikacje na Androida i iPhone\'a mają teraz ten sam układ: karty Pasieki, Skanuj, Szerszenie, Członkowie i Ustawienia; te same ikony paska narzędzi w tej samej kolejności; bursztynowy przycisk tworzenia w prawym dolnym rogu na każdym ekranie; ustawienia w tej samej kolejności.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The same words on every surface: apiary, hive and inspection are called the same in the website, both apps and the e-mails, in every language.',
          'Dieselben Wörter überall: Bienenstand, Volk und Kontrolle heißen auf der Webseite, in beiden Apps und in den E-Mails gleich, in jeder Sprache.',
          'Les mêmes mots partout : rucher, ruche et visite s’appellent pareil sur le site, dans les deux applications et dans les e-mails, dans chaque langue.',
          'Las mismas palabras en todas partes: colmenar, colmena y revisión se llaman igual en la web, en ambas apps y en los correos, en cada idioma.',
          'Te same słowa wszędzie: pasieka, rodzina i przegląd nazywają się tak samo w serwisie, w obu aplikacjach i w e-mailach, w każdym języku.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The regional health map shows each area as a soft, round patch that fades out and blends into its neighbours, instead of hard rectangles. Same on the website, Android and iPhone.',
          'Die regionale Gesundheitskarte zeigt jedes Gebiet als weichen, runden Fleck, der ausläuft und in die Nachbarn übergeht, statt als harte Rechtecke. Auf der Webseite, Android und iPhone gleich.',
          'La carte régionale de santé montre chaque zone comme une tache ronde et douce qui s’estompe et se fond dans ses voisines, au lieu de rectangles durs. Pareil sur le site, Android et iPhone.',
          'El mapa regional de salud muestra cada zona como una mancha redonda y suave que se difumina y se mezcla con las vecinas, en lugar de rectángulos duros. Igual en la web, Android y iPhone.',
          'Regionalna mapa zdrowia pokazuje każdy obszar jako miękką, okrągłą plamę, która zanika i łączy się z sąsiednimi, zamiast ostrych prostokątów. Tak samo w serwisie, na Androidzie i iPhonie.',
        ),
      },
      {
        kind: 'fixed',
        text: t(
          'The language picker on Android now switches the language of the app at once.',
          'Die Sprachauswahl auf Android wechselt die Sprache der App jetzt sofort.',
          'Le sélecteur de langue sur Android change maintenant la langue de l’application aussitôt.',
          'El selector de idioma en Android ahora cambia el idioma de la app al instante.',
          'Wybór języka na Androidzie od razu przełącza język aplikacji.',
        ),
      },
    ],
  },
  {
    date: '2026-10-05',
    title: t(
      'Sign in with Apple or Google',
      'Mit Apple oder Google anmelden',
      'Se connecter avec Apple ou Google',
      'Iniciar sesión con Apple o Google',
      'Logowanie przez Apple lub Google',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'Sign in with your Apple or Google account instead of a password. With the same e-mail address you land in the account you already had. HivePulse only receives your name and address, never a password.',
          'Anmelden mit deinem Apple- oder Google-Konto statt mit Passwort. Mit derselben E-Mail-Adresse landest du in deinem bisherigen Konto. HivePulse erhält nur deinen Namen und deine Adresse, nie ein Passwort.',
          'Connexion avec votre compte Apple ou Google au lieu d’un mot de passe. Avec la même adresse e-mail, vous arrivez dans le compte que vous aviez. HivePulse ne reçoit que votre nom et votre adresse, jamais un mot de passe.',
          'Inicio de sesión con tu cuenta de Apple o Google en lugar de una contraseña. Con el mismo correo entras en la cuenta que tenías. HivePulse solo recibe tu nombre y tu dirección, nunca una contraseña.',
          'Zaloguj się kontem Apple lub Google zamiast hasłem. Z tym samym adresem e-mail trafisz na istniejące konto. HivePulse otrzymuje tylko twoje imię i adres, nigdy hasło.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'Deleting an account that was made with Apple also withdraws HivePulse’s access at Apple.',
          'Wer ein mit Apple angelegtes Konto löscht, entzieht HivePulse auch den Zugriff bei Apple.',
          'Supprimer un compte créé avec Apple retire aussi l’accès de HivePulse chez Apple.',
          'Al eliminar una cuenta creada con Apple también se retira el acceso de HivePulse en Apple.',
          'Usunięcie konta założonego przez Apple wycofuje też dostęp HivePulse w Apple.',
        ),
      },
    ],
  },
  {
    date: '2026-09-17',
    title: t(
      'September 2026: a lighter look, words and taps in the inspection form, crash reports',
      'September 2026: ein helleres Aussehen, Wörter und Tippen im Kontrollformular, Absturzberichte',
      'Septembre 2026 : un aspect plus clair, des mots et des touches dans le formulaire de visite, rapports de plantage',
      'Septiembre 2026: un aspecto más claro, palabras y toques en el formulario de revisión, informes de fallos',
      'Wrzesień 2026: jaśniejszy wygląd, słowa i dotknięcia w formularzu przeglądu, raporty o awariach',
    ),
    items: [
      {
        kind: 'added',
        text: t(
          'A guided tour for new users in both apps, shown after the first sign-in and available again from Settings.',
          'Eine geführte Tour für neue Nutzer in beiden Apps, nach der ersten Anmeldung und danach jederzeit in den Einstellungen.',
          'Une visite guidée pour les nouveaux utilisateurs dans les deux applications, après la première connexion et ensuite dans les paramètres.',
          'Un recorrido guiado para nuevos usuarios en ambas apps, tras el primer inicio de sesión y después en los ajustes.',
          'Przewodnik dla nowych użytkowników w obu aplikacjach, pokazywany po pierwszym logowaniu i dostępny ponownie w Ustawieniach.',
        ),
      },
      {
        kind: 'added',
        text: t(
          'Crash reports from the apps and the server (EU region), so faults are found before anyone runs into them. No advertising, no tracking of what you do.',
          'Absturzberichte aus den Apps und vom Server (EU-Region), damit Fehler gefunden werden, bevor jemand hineinläuft. Keine Werbung, kein Verfolgen dessen, was du tust.',
          'Rapports de plantage des applications et du serveur (région UE), pour trouver les défauts avant que quiconque les rencontre. Pas de publicité, pas de suivi de ce que vous faites.',
          'Informes de fallos de las apps y del servidor (región UE), para encontrar los fallos antes de que nadie se tope con ellos. Sin publicidad y sin rastrear lo que haces.',
          'Raporty o awariach z aplikacji i serwera (region UE), aby usterki były znajdowane, zanim ktokolwiek na nie trafi. Bez reklam, bez śledzenia tego, co robisz.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'The website has a lighter, calmer look; the Android app is amber again everywhere.',
          'Die Webseite wirkt heller und ruhiger; die Android-App ist überall wieder bernsteinfarben.',
          'Le site a un aspect plus clair et plus calme ; l’application Android retrouve son ambre partout.',
          'La web tiene un aspecto más claro y sereno; la app de Android vuelve a ser ámbar en todas partes.',
          'Serwis ma jaśniejszy, spokojniejszy wygląd; aplikacja na Androida znów jest wszędzie bursztynowa.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'Words instead of numbers in the inspection form (colony strength, temper), and frame counts with a tap on the number: made for gloves.',
          'Wörter statt Zahlen im Kontrollformular (Volksstärke, Stimmung) und Waben zählen mit einem Tipp auf die Zahl: gemacht für Handschuhe.',
          'Des mots plutôt que des chiffres dans le formulaire de visite (force de la colonie, humeur) et le comptage des cadres d’un toucher sur le chiffre : pensé pour les gants.',
          'Palabras en lugar de números en el formulario de revisión (fuerza de la colonia, ánimo) y contar cuadros con un toque en el número: pensado para guantes.',
          'Słowa zamiast liczb w formularzu przeglądu (siła rodziny, temperament) i liczba ramek jednym dotknięciem: stworzone do pracy w rękawicach.',
        ),
      },
      {
        kind: 'changed',
        text: t(
          'An apiary can be made public on the community map later, and the news appear in your language.',
          'Ein Bienenstand lässt sich nachträglich auf der Community-Karte öffentlich machen, und die News erscheinen in deiner Sprache.',
          'Un rucher peut être rendu public sur la carte de la communauté après coup, et les actualités s’affichent dans votre langue.',
          'Un colmenar se puede hacer público en el mapa de la comunidad más tarde, y las noticias aparecen en tu idioma.',
          'Pasiekę można później udostępnić na mapie społeczności, a aktualności pojawiają się w twoim języku.',
        ),
      },
    ],
  },
];

/** The full list of what HivePulse can do. */
export const FEATURES: FeatureGroup[] = [
  {
    id: 'apiaries',
    title: t('Apiaries and hives', 'Bienenstände und Völker', 'Ruchers et ruches', 'Colmenares y colmenas', 'Pasieki i rodziny'),
    items: [
      t(
        'Apiaries with name, address or GPS position, description and an optional place on the public community map.',
        'Bienenstände mit Name, Adresse oder GPS-Position, Beschreibung und auf Wunsch einem Platz auf der öffentlichen Community-Karte.',
        'Ruchers avec nom, adresse ou position GPS, description et, au choix, une place sur la carte publique de la communauté.',
        'Colmenares con nombre, dirección o posición GPS, descripción y, si quieres, un lugar en el mapa público de la comunidad.',
        'Pasieki z nazwą, adresem lub pozycją GPS, opisem i opcjonalnym miejscem na publicznej mapie społeczności.',
      ),
      t(
        'Hives with a type (Langstroth, Dadant, Top Bar, Warré, other), acquisition date and notes.',
        'Völker mit Beutentyp (Langstroth, Dadant, Top Bar, Warré, anderer), Anschaffungsdatum und Notizen.',
        'Ruches avec un type (Langstroth, Dadant, Top Bar, Warré, autre), date d’acquisition et notes.',
        'Colmenas con un tipo (Langstroth, Dadant, Top Bar, Warré, otro), fecha de adquisición y notas.',
        'Rodziny z typem ula (Langstroth, Dadant, Top Bar, Warré, inny), datą nabycia i notatkami.',
      ),
      t(
        'Custom fields for hives and inspections, for your whole account or for a single apiary.',
        'Eigene Felder für Völker und Kontrollen, für das ganze Konto oder für einen einzelnen Bienenstand.',
        'Champs personnalisés pour les ruches et les visites, pour tout le compte ou pour un seul rucher.',
        'Campos propios para colmenas y revisiones, para toda la cuenta o para un solo colmenar.',
        'Własne pola dla rodzin i przeglądów, dla całego konta lub pojedynczej pasieki.',
      ),
    ],
  },
  {
    id: 'qr',
    title: t('QR codes', 'QR-Codes', 'QR codes', 'Códigos QR', 'Kody QR'),
    items: [
      t(
        'Generate batches of QR codes in advance and print them as a PDF.',
        'QR-Codes als Batch vorab erzeugen und als PDF drucken.',
        'Générer des lots de QR codes à l’avance et les imprimer en PDF.',
        'Generar lotes de códigos QR por adelantado e imprimirlos en PDF.',
        'Generuj partie kodów QR z wyprzedzeniem i drukuj je jako PDF.',
      ),
      t(
        'Scan a sticker to open the hive at once; the first scan of a new code sets the hive up.',
        'Aufkleber scannen und das Volk sofort öffnen; der erste Scan eines neuen Codes richtet das Volk ein.',
        'Scanner un autocollant pour ouvrir la ruche aussitôt ; le premier scan d’un nouveau code crée la ruche.',
        'Escanear una pegatina para abrir la colmena al instante; el primer escaneo de un código nuevo crea la colmena.',
        'Zeskanuj naklejkę, aby od razu otworzyć rodzinę; pierwsze skanowanie nowego kodu zakłada rodzinę.',
      ),
      t(
        'Delete batches that no hive uses.',
        'Batches löschen, die kein Volk benutzt.',
        'Supprimer les lots qu’aucune ruche n’utilise.',
        'Eliminar los lotes que ninguna colmena usa.',
        'Usuwaj partie, których żadna rodzina nie używa.',
      ),
    ],
  },
  {
    id: 'inspections',
    title: t('Inspections', 'Kontrollen', 'Visites', 'Revisiones', 'Przeglądy'),
    items: [
      t(
        'Record varroa, temper, queen, brood and honey frames, weight, treatments applied and notes for every visit.',
        'Varroa, Stimmung, Königin, Brut- und Honigwaben, Gewicht, angewendete Behandlungen und Notizen bei jeder Kontrolle erfassen.',
        'Noter varroa, humeur, reine, cadres de couvain et de miel, poids, traitements appliqués et notes à chaque visite.',
        'Anotar varroa, ánimo, reina, cuadros de cría y de miel, peso, tratamientos aplicados y notas en cada revisión.',
        'Zapisuj przy każdej wizycie Varroa, temperament, matkę, ramki z czerwiem i miodem, wagę, zastosowane zabiegi i notatki.',
      ),
      t(
        'Last visit card on the hive page and an “Earlier visits” page next to the form: swipe or tap between recording and reading, in both apps.',
        'Karte „Letzte Kontrolle“ auf der Stockseite und eine Seite „Frühere Kontrollen“ neben dem Formular: zwischen Erfassen und Nachlesen wischen oder tippen, in beiden Apps.',
        'Carte « Dernière visite » sur la page de la ruche et page « Visites précédentes » à côté du formulaire : glisser ou toucher entre saisie et lecture, dans les deux applications.',
        'Tarjeta «Última revisión» en la página de la colmena y una página «Revisiones anteriores» junto al formulario: desliza o toca entre anotar y leer, en ambas apps.',
        'Karta „Ostatni przegląd” na stronie rodziny i strona „Poprzednie przeglądy” obok formularza: przesuwaj lub dotykaj między zapisem a czytaniem, w obu aplikacjach.',
      ),
      t(
        'Made for gloves: big buttons, words instead of numbers, frame counts with one tap.',
        'Gemacht für Handschuhe: große Knöpfe, Wörter statt Zahlen, Waben mit einem Tipp zählen.',
        'Pensé pour les gants : grands boutons, des mots plutôt que des chiffres, cadres comptés d’un toucher.',
        'Pensado para guantes: botones grandes, palabras en lugar de números, cuadros contados con un toque.',
        'Stworzone do pracy w rękawicach: duże przyciski, słowa zamiast liczb, liczba ramek jednym dotknięciem.',
      ),
      t(
        'Works without a connection in the apps: visits are kept on the phone and uploaded when the signal returns.',
        'Funktioniert in den Apps ohne Verbindung: Kontrollen bleiben auf dem Telefon und werden hochgeladen, sobald wieder Empfang ist.',
        'Fonctionne sans connexion dans les applications : les visites restent sur le téléphone et sont envoyées au retour du réseau.',
        'Funciona sin conexión en las apps: las revisiones se guardan en el teléfono y se suben cuando vuelve la señal.',
        'W aplikacjach działa bez połączenia: wizyty są zapisywane na telefonie i przesyłane, gdy wróci zasięg.',
      ),
      t(
        'Reading without a connection in the apps: apiaries, hives, inspections, treatments, move history and the home screen, from a copy on the phone.',
        'In den Apps ohne Verbindung lesen: Bienenstände, Völker, Kontrollen, Behandlungen, Umzugsverlauf und Startseite aus einer Kopie auf dem Telefon.',
        'Consulter sans connexion dans les applications : ruchers, ruches, visites, traitements, historique des déplacements et accueil, depuis une copie sur le téléphone.',
        'Leer sin conexión en las apps: colmenares, colmenas, revisiones, tratamientos, historial de traslados y pantalla de inicio, desde una copia en el teléfono.',
        'Odczyt bez połączenia w aplikacjach: pasieki, rodziny, przeglądy, zabiegi, historia przewozów i ekran główny z kopii w telefonie.',
      ),
    ],
  },
  {
    id: 'home',
    title: t('Home screen, treatments and reminders', 'Startseite, Behandlungen und Erinnerungen', 'Accueil, traitements et rappels', 'Inicio, tratamientos y recordatorios', 'Ekran główny, zabiegi i przypomnienia'),
    items: [
      t(
        'Home screen: the next inspection, the state of all hives (fine, to watch, alert, unknown, with the reason) and upcoming treatments.',
        'Startseite: die nächste Kontrolle, der Zustand aller Völker (in Ordnung, beobachten, Alarm, unbekannt, mit Grund) und anstehende Behandlungen.',
        'Accueil : la prochaine visite, l’état de toutes les ruches (en ordre, à surveiller, alerte, inconnu, avec la raison) et les traitements à venir.',
        'Inicio: la próxima revisión, el estado de todas las colmenas (bien, a vigilar, alerta, desconocido, con el motivo) y los tratamientos próximos.',
        'Ekran główny: następny przegląd, stan wszystkich rodzin (w porządku, do obserwacji, alarm, nieznany, z powodem) i nadchodzące zabiegi.',
      ),
      t(
        'Plan treatments for a hive or a whole apiary and tick them off.',
        'Behandlungen für ein Volk oder einen ganzen Bienenstand planen und abhaken.',
        'Planifier des traitements pour une ruche ou tout un rucher et les cocher.',
        'Planificar tratamientos para una colmena o un colmenar entero y marcarlos.',
        'Planuj zabiegi dla rodziny lub całej pasieki i odhaczaj je.',
      ),
      t(
        'Inspection reminders with your own interval and season.',
        'Kontrollerinnerungen mit eigenem Intervall und eigener Saison.',
        'Rappels de visites avec votre propre intervalle et votre propre saison.',
        'Recordatorios de revisión con tu propio intervalo y tu propia temporada.',
        'Przypomnienia o przeglądach z własnym odstępem i sezonem.',
      ),
    ],
  },
  {
    id: 'year',
    title: t('The beekeeping year', 'Das Imkerjahr', 'L’année apicole', 'El año apícola', 'Rok pszczelarski'),
    items: [
      t(
        'An endless timeline of what to do when: feeding, inspections, swarm control, drone frames, moving and extracting for each kind of honey, varroa treatment and preparing for winter.',
        'Ein endloser Zeitstrahl dessen, was wann zu tun ist: Füttern, Kontrollen, Schwarmkontrolle, Drohnenrahmen, Verlagern und Schleudern für jede Honigsorte, Varroabehandlung und Vorbereitung auf den Winter.',
        'Une frise sans fin de ce qu’il y a à faire et quand : nourrissement, visites, contrôle de l’essaimage, cadres à mâles, déplacements et extraction pour chaque miel, traitement contre le varroa et préparation de l’hiver.',
        'Una línea del tiempo interminable de qué hacer y cuándo: alimentación, revisiones, control de la enjambrazón, cuadros de zánganos, traslados y extracción para cada miel, tratamiento contra la varroa y preparación del invierno.',
        'Niekończąca się oś czasu tego, co robić i kiedy: karmienie, przeglądy, kontrola rójki, ramki trutowe, przewóz i miodobranie dla każdego rodzaju miodu, zabieg przeciw Varroa i przygotowanie do zimy.',
      ),
      t(
        'Moved to your place by country and postal code, adjustable by hand, in English, German, French, Spanish and Polish.',
        'Auf deinen Ort verschoben nach Land und Postleitzahl, von Hand anpassbar, auf Deutsch, Englisch, Französisch, Spanisch und Polnisch.',
        'Décalée pour votre lieu selon le pays et le code postal, ajustable à la main, en allemand, anglais, français, espagnol et polonais.',
        'Adaptada a tu lugar por país y código postal, ajustable a mano, en alemán, inglés, francés, español y polaco.',
        'Dopasowany do twojego miejsca przez kraj i kod pocztowy, z ręczną korektą, po angielsku, niemiecku, francusku, hiszpańsku i polsku.',
      ),
    ],
  },
  {
    id: 'moving',
    title: t('Moving hives', 'Völker verlagern', 'Déplacer des ruches', 'Trasladar colmenas', 'Przewożenie rodzin'),
    items: [
      t(
        'Move hives between your apiaries or to a new place, with day, forage (acacia, rapeseed, fir, heather and more) and note.',
        'Völker zwischen deinen Bienenständen oder an einen neuen Ort verlagern, mit Tag, Tracht (Akazie, Raps, Tanne, Heide und mehr) und Notiz.',
        'Déplacer des ruches entre vos ruchers ou vers un nouveau lieu, avec jour, miellée (acacia, colza, sapin, bruyère et plus) et note.',
        'Trasladar colmenas entre tus colmenares o a un lugar nuevo, con día, flora (acacia, colza, abeto, brezo y más) y nota.',
        'Przewoź rodziny między swoimi pasiekami lub w nowe miejsce, z dniem, pożytkiem (akacja, rzepak, jodła, wrzos i inne) i notatką.',
      ),
      t(
        'The history of where each hive has stood, and a map of every journey.',
        'Die Geschichte der Standorte jedes Volks und eine Wanderkarte mit jedem Weg.',
        'L’historique des emplacements de chaque ruche et une carte de chaque parcours.',
        'El historial de dónde ha estado cada colmena y un mapa de cada recorrido.',
        'Historia miejsc, w których stała każda rodzina, i mapa każdej podróży.',
      ),
      t(
        'A shortcut back to where the hives came from.',
        'Eine Schnellwahl zurück dorthin, wo die Völker herkamen.',
        'Un raccourci pour revenir d’où les ruches venaient.',
        'Un atajo para volver a donde estaban las colmenas.',
        'Skrót z powrotem tam, skąd rodziny przyjechały.',
      ),
    ],
  },
  {
    id: 'sharing',
    title: t('Working together', 'Zusammenarbeiten', 'Travailler ensemble', 'Trabajar juntos', 'Wspólna praca'),
    items: [
      t(
        'Invite another beekeeper by e-mail to an apiary or to single hives; both of you can look and change.',
        'Einen anderen Imker per E-Mail zu einem Bienenstand oder einzelnen Völkern einladen; ihr beide könnt ansehen und ändern.',
        'Inviter un autre apiculteur par e-mail sur un rucher ou sur quelques ruches ; vous pouvez tous deux consulter et modifier.',
        'Invitar por correo a otro apicultor a un colmenar o a colmenas sueltas; ambos podéis ver y cambiar.',
        'Zaproś innego pszczelarza e-mailem do pasieki lub do pojedynczych rodzin; oboje możecie przeglądać i zmieniać.',
      ),
      t(
        'Deleting, the public map, moving and inviting stay with the owner.',
        'Löschen, öffentliche Karte, Verlagern und Einladen bleiben beim Besitzer.',
        'Supprimer, la carte publique, déplacer et inviter restent au propriétaire.',
        'Eliminar, el mapa público, trasladar e invitar se quedan con el propietario.',
        'Usuwanie, mapa publiczna, przewożenie i zapraszanie zostają przy właścicielu.',
      ),
    ],
  },
  {
    id: 'stats',
    title: t('Statistics and data', 'Statistik und Daten', 'Statistiques et données', 'Estadísticas y datos', 'Statystyki i dane'),
    items: [
      t(
        'Charts per hive: varroa trend, temper, queen seen, brood frames and the time between inspections.',
        'Diagramme je Volk: Varroa-Verlauf, Stimmung, Königin gesehen, Brutwaben und der Abstand zwischen Kontrollen.',
        'Graphiques par ruche : évolution du varroa, humeur, reine vue, cadres de couvain et délai entre les visites.',
        'Gráficos por colmena: evolución de la varroa, ánimo, reina vista, cuadros de cría y el tiempo entre revisiones.',
        'Wykresy dla każdej rodziny: przebieg Varroa, temperament, widziana matka, ramki z czerwiem i odstęp między przeglądami.',
      ),
      t(
        'An overview of all your apiaries, and community statistics to compare yourself with.',
        'Eine Übersicht über alle deine Bienenstände und Community-Statistiken zum Vergleichen.',
        'Une vue d’ensemble de tous vos ruchers et des statistiques de la communauté pour vous comparer.',
        'Un resumen de todos tus colmenares y estadísticas de la comunidad para compararte.',
        'Przegląd wszystkich twoich pasiek i statystyki społeczności do porównania z własnymi.',
      ),
      t(
        'Export the inspections of an apiary as JSON or CSV.',
        'Die Kontrollen eines Bienenstands als JSON oder CSV exportieren.',
        'Exporter les visites d’un rucher en JSON ou CSV.',
        'Exportar las revisiones de un colmenar como JSON o CSV.',
        'Eksport przeglądów pasieki jako JSON lub CSV.',
      ),
    ],
  },
  {
    id: 'hornets',
    title: t('Hornet tracker', 'Hornissen-Tracker', 'Suivi des frelons', 'Rastreador de avispas', 'Tropiciel szerszeni'),
    items: [
      t(
        'Report Asian hornet catches and nests, with photos that the community votes on.',
        'Fänge und Nester der Asiatischen Hornisse melden, mit Fotos, über die die Community abstimmt.',
        'Signaler des captures et des nids de frelon asiatique, avec des photos soumises au vote de la communauté.',
        'Informar de capturas y nidos de avispón asiático, con fotos que vota la comunidad.',
        'Zgłaszaj odłowy i gniazda szerszenia azjatyckiego, ze zdjęciami, nad którymi głosuje społeczność.',
      ),
      t(
        'A live map of nests and traps, and named traps with an access code for daily catch counts.',
        'Eine Live-Karte von Nestern und Fallen und benannte Fallen mit Zugangscode für die täglichen Fangzahlen.',
        'Une carte en direct des nids et des pièges, et des pièges nommés avec un code d’accès pour les comptes quotidiens.',
        'Un mapa en vivo de nidos y trampas, y trampas con nombre y código de acceso para los recuentos diarios.',
        'Mapa gniazd i pułapek na żywo oraz nazwane pułapki z kodem dostępu do dziennych liczb odłowów.',
      ),
    ],
  },
  {
    id: 'account',
    title: t('Account and privacy', 'Konto und Datenschutz', 'Compte et confidentialité', 'Cuenta y privacidad', 'Konto i prywatność'),
    items: [
      t(
        'Sign in with e-mail, Apple or Google; five languages: English, German, French, Spanish and Polish.',
        'Anmelden mit E-Mail, Apple oder Google; fünf Sprachen: Englisch, Deutsch, Französisch, Spanisch und Polnisch.',
        'Connexion par e-mail, Apple ou Google ; cinq langues : anglais, allemand, français, espagnol et polonais.',
        'Inicio de sesión con correo, Apple o Google; cinco idiomas: inglés, alemán, francés, español y polaco.',
        'Logowanie e-mailem, przez Apple lub Google; pięć języków: angielski, niemiecki, francuski, hiszpański i polski.',
      ),
      t(
        'Delete your account and all your data yourself, at any time.',
        'Konto und alle Daten jederzeit selbst löschen.',
        'Supprimer vous-même votre compte et toutes vos données, à tout moment.',
        'Eliminar tú mismo tu cuenta y todos tus datos, en cualquier momento.',
        'Usuń konto i wszystkie swoje dane samodzielnie, w każdej chwili.',
      ),
      t(
        'Nine guided tours on all three clients that point at the real control and wait for the real tap, each restartable from Settings or from a “?” next to its own feature.',
        'Neun geführte Touren auf allen drei Clients, die auf das echte Bedienelement zeigen und auf den echten Klick warten — jede aus den Einstellungen oder über ein „?“ neben der eigenen Funktion wieder startbar.',
        'Neuf visites guidées sur les trois clients, qui pointent la vraie commande et attendent le vrai clic, chacune relançable depuis les Paramètres ou via un « ? » à côté de sa propre fonctionnalité.',
        'Nueve tours guiados en los tres clientes que señalan el control de verdad y esperan el clic de verdad, cada uno reiniciable desde Ajustes o con una «?» junto a su propia función.',
        'Dziewięć przewodników we wszystkich trzech klientach, które wskazują prawdziwy element i czekają na prawdziwe kliknięcie — każdy do uruchomienia ponownie z Ustawień albo przez „?” obok własnej funkcji.',
      ),
      t(
        'No advertising network and no tracking of what you do.',
        'Kein Werbenetzwerk und kein Verfolgen dessen, was du tust.',
        'Pas de régie publicitaire et pas de suivi de ce que vous faites.',
        'Sin red publicitaria y sin rastrear lo que haces.',
        'Bez sieci reklamowej i bez śledzenia tego, co robisz.',
      ),
    ],
  },
  {
    id: 'subscription',
    title: t('Subscription', 'Abo', 'Abonnement', 'Suscripción', 'Abonament'),
    items: [
      t(
        'Free for up to 10 colonies, with as many apiaries as you like.',
        'Kostenlos bis zu 10 Völkern, mit beliebig vielen Bienenständen.',
        'Gratuit jusqu’à 10 ruches, avec autant de ruchers que vous voulez.',
        'Gratuito hasta 10 colmenas, con todos los colmenares que quieras.',
        'Bezpłatnie do 10 rodzin pszczelich, przy dowolnej liczbie pasiek.',
      ),
      t(
        'A supporter subscription of €19.99 a year: unlimited colonies, inviting somebody onto an apiary, your own fields, the whole statistics history and the regional health map.',
        'Ein Supporter-Abo für 19,99 € im Jahr: unbegrenzt Völker, jemanden auf einen Bienenstand einladen, eigene Felder, die ganze Statistik-Historie und die regionale Gesundheitskarte.',
        'Un abonnement Supporter à 19,99 € par an : ruches illimitées, inviter quelqu’un sur un rucher, vos propres champs, tout l’historique des statistiques et la carte sanitaire régionale.',
        'Una suscripción Supporter de 19,99 € al año: colmenas ilimitadas, invitar a alguien a un colmenar, tus propios campos, todo el historial de estadísticas y el mapa sanitario regional.',
        'Abonament Supporter za 19,99 € rocznie: nieograniczona liczba rodzin, zaproszenie kogoś do pasieki, własne pola, cała historia statystyk i regionalna mapa zdrowia.',
      ),
      t(
        'Reaching the limit never closes what already exists — nothing is hidden, nothing becomes read-only, nothing is deleted.',
        'Eine erreichte Grenze schließt nie, was schon da ist — nichts wird versteckt, nichts nur lesbar, nichts gelöscht.',
        'Atteindre la limite ne ferme jamais ce qui existe déjà — rien n’est caché, rien ne passe en lecture seule, rien n’est supprimé.',
        'Alcanzar el límite nunca cierra lo que ya existe: nada se oculta, nada pasa a solo lectura, nada se borra.',
        'Osiągnięcie limitu nigdy nie zamyka tego, co już jest — nic nie znika, nic nie staje się tylko do odczytu, nic nie jest usuwane.',
      ),
      // This line was narrowed to "bought on the website" in #533, because neither app had a
      // purchase route and the apps show this list in Settings — it was telling people to look
      // for a button that was not there. Both apps sell it now (#17), so it says all three
      // again. If a purchase route is ever removed from one of them, narrow this line with it.
      t(
        'Bought on the website, on the iPhone or on Android, whichever you have to hand. It belongs to the account and not to a device, so it works on all three at once — and "Restore purchase" in the apps brings back a store purchase after a new phone.',
        'Gekauft auf der Webseite, auf dem iPhone oder auf Android, was gerade zur Hand ist. Es hängt am Konto und nicht am Gerät, gilt also auf allen dreien gleichzeitig — und „Kauf wiederherstellen" in den Apps holt einen Store-Kauf nach einem Gerätewechsel zurück.',
        'Acheté sur le site, sur iPhone ou sur Android, au choix. Il appartient au compte et non à un appareil : il vaut donc sur les trois à la fois, et « Restaurer l’achat » dans les applications récupère un achat en magasin après un changement de téléphone.',
        'Comprada en la web, en el iPhone o en Android, como prefieras. Pertenece a la cuenta y no a un dispositivo, así que vale en las tres a la vez, y «Restaurar la compra» en las apps recupera una compra de tienda tras cambiar de móvil.',
        'Kupiony w serwisie, na iPhonie albo na Androidzie — jak wygodniej. Należy do konta, a nie do urządzenia, więc działa na wszystkich trzech jednocześnie, a „Przywróć zakup" w aplikacjach odzyskuje zakup ze sklepu po zmianie telefonu.',
      ),
    ],
  },
  {
    id: 'invoices',
    title: t('Invoices (website, France)', 'Rechnungen (Webseite, Frankreich)', 'Factures (site, France)', 'Facturas (web, Francia)', 'Faktury (serwis, Francja)'),
    items: [
      t(
        'Invoices and credit notes with your company details, customers and products, a live preview and a download as Factur-X (PDF with the electronic invoice inside).',
        'Rechnungen und Gutschriften mit deinen Firmendaten, Kunden und Produkten, einer Live-Vorschau und dem Download als Factur-X (PDF mit der elektronischen Rechnung darin).',
        'Des factures et des avoirs avec vos coordonnées, vos clients et vos produits, un aperçu en direct et un téléchargement au format Factur-X (PDF contenant la facture électronique).',
        'Facturas y abonos con los datos de tu empresa, clientes y productos, una vista previa en directo y la descarga como Factur-X (PDF con la factura electrónica dentro).',
        'Faktury i faktury korygujące z danymi firmy, klientami i produktami, podglądem na żywo i pobraniem jako Factur-X (PDF z elektroniczną fakturą w środku).',
      ),
      t(
        'Invoices are never changed or deleted, a mistake is a credit note; one number sequence, per year or running on; a ZIP backup you can import again. HivePulse does not send e-invoices, you upload the file to your own platform.',
        'Rechnungen werden nie geändert oder gelöscht, ein Fehler ist eine Gutschrift; eine Nummernfolge, pro Jahr oder durchlaufend; eine ZIP-Sicherung, die du wieder einspielen kannst. HivePulse versendet keine E-Rechnungen, du lädst die Datei auf deiner eigenen Plattform hoch.',
        'Les factures ne sont jamais modifiées ni supprimées, une erreur est un avoir ; une seule suite de numéros, par an ou continue ; une sauvegarde ZIP réimportable. HivePulse n’envoie pas les factures électroniques, vous déposez le fichier sur votre propre plateforme.',
        'Las facturas nunca se modifican ni se borran, un error es un abono; una sola numeración, anual o correlativa; una copia de seguridad en ZIP que puedes volver a importar. HivePulse no envía facturas electrónicas, subes el archivo a tu propia plataforma.',
        'Faktur nigdy się nie zmienia ani nie usuwa, błąd to faktura korygująca; jedna numeracja, roczna lub ciągła; kopia zapasowa w ZIP, którą można wczytać z powrotem. HivePulse nie wysyła faktur elektronicznych, plik wgrywasz na własną platformę.',
      ),
    ],
  },
  {
    id: 'platforms',
    title: t('Website and apps', 'Webseite und Apps', 'Site et applications', 'Web y apps', 'Serwis i aplikacje'),
    items: [
      t(
        'The iPhone app installs on an iPad as well, with the same screens and the same places.',
        'Die iPhone-App lässt sich auch auf einem iPad installieren, mit denselben Bildschirmen an denselben Stellen.',
        'L’application iPhone s’installe aussi sur un iPad, avec les mêmes écrans aux mêmes endroits.',
        'La app de iPhone también se instala en un iPad, con las mismas pantallas en los mismos sitios.',
        'Aplikacja na iPhone’a instaluje się też na iPadzie, z tymi samymi ekranami w tych samych miejscach.',
      ),
      t(
        'Website, iPhone app and Android app, with the same layout in both apps.',
        'Webseite, iPhone-App und Android-App, in beiden Apps gleich aufgebaut.',
        'Site, application iPhone et application Android, construites de la même façon dans les deux applications.',
        'Web, app de iPhone y app de Android, organizadas igual en ambas apps.',
        'Serwis, aplikacja na iPhone\'a i aplikacja na Androida, z tym samym układem w obu aplikacjach.',
      ),
      t(
        'A guided tour, help pages in five languages, news and these release notes.',
        'Eine geführte Tour, Hilfeseiten in fünf Sprachen, News und diese Release Notes.',
        'Une visite guidée, des pages d’aide en cinq langues, des actualités et ces notes de version.',
        'Un recorrido guiado, páginas de ayuda en cinco idiomas, noticias y estas notas de versión.',
        'Przewodnik, strony pomocy w pięciu językach, aktualności i te informacje o wersjach.',
      ),
    ],
  },
];
