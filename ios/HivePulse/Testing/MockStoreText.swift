#if DEBUG
import Foundation

/// The store pictures in the reader's language: the sample data is written in English, and a
/// German listing showing "Hive Alpha" in "Meadow" looks unfinished. Only for `-mockStoreData`.
enum MockStoreText {
    /// Whole JSON values only, so a word inside another one is never touched.
    static func localize(_ body: String, language: String) -> String {
        guard let column = ["de": 0, "fr": 1, "es": 2, "pl": 3][String(language.prefix(2))] else { return body }
        return table.reduce(body) { text, row in
            text.replacingOccurrences(of: "\"\(row.0)\"", with: "\"\(row.1[column])\"")
        }
    }

    static func localize(_ entries: [(String, Int, String)], language: String) -> [(String, Int, String)] {
        entries.map { ($0.0, $0.1, localize($0.2, language: language)) }
    }

    /// English, then German, French, Spanish, Polish.
    static let table: [(String, [String])] = [
        ("Meadow", ["Wiese", "Prairie", "Prado", "Łąka"]),
        ("Orchard", ["Obstgarten", "Verger", "Huerto", "Sad"]),
        ("Forest edge", ["Waldrand", "Lisière", "Linde del bosque", "Skraj lasu"]),
        ("Heath", ["Heide", "Lande", "Brezal", "Wrzosowisko"]),
        ("Hive Alpha", ["Volk 1", "Ruche 1", "Colmena 1", "Rodzina 1"]),
        ("Hive Beta", ["Volk 2", "Ruche 2", "Colmena 2", "Rodzina 2"]),
        ("Hive Gamma", ["Volk 3", "Ruche 3", "Colmena 3", "Rodzina 3"]),
        ("Oxalic acid", ["Oxalsäure", "Acide oxalique", "Ácido oxálico", "Kwas szczawiowy"]),
        ("Oxalic acid trickling", ["Oxalsäure träufeln", "Dégouttement d'acide oxalique",
                                   "Goteo de ácido oxálico", "Polewanie kwasem szczawiowym"]),
        ("Formic acid", ["Ameisensäure", "Acide formique", "Ácido fórmico", "Kwas mrówkowy"]),
        ("Queen seen, solid brood pattern. Honey supers filling well.",
         ["Königin gesehen, geschlossenes Brutnest. Die Honigräume füllen sich gut.",
          "Reine vue, couvain compact. Les hausses se remplissent bien.",
          "Reina vista, cría compacta. Las alzas se van llenando bien.",
          "Matka widziana, zwarty czerw. Nadstawki dobrze się zapełniają."]),
        ("Colony in good shape.", ["Volk in guter Verfassung.", "Colonie en bon état.",
                                   "Colonia en buen estado.", "Rodzina w dobrej kondycji."]),
        ("Feed for the winter", ["Für den Winter füttern", "Nourrir pour l'hiver",
                                 "Alimentar para el invierno", "Karmienie na zimę"]),
        ("Feed sugar syrup in a few large rations while it is still warm.",
         ["Zuckersirup in wenigen großen Portionen geben, solange es noch warm ist.",
          "Donnez le sirop en quelques grosses rations tant qu'il fait encore doux.",
          "Dar jarabe en pocas raciones grandes mientras aún hace calor.",
          "Podawaj syrop w kilku dużych porcjach, póki jest jeszcze ciepło."]),
        ("Make the hives winter-proof", ["Die Beuten winterfest machen", "Préparer les ruches pour l'hiver",
                                         "Preparar las colmenas para el invierno", "Zabezpiecz ule na zimę"]),
        ("Fit the mouse guard and a reduced entrance, and leave the colonies in peace.",
         ["Mäusegitter und verengtes Flugloch anbringen und die Völker in Ruhe lassen.",
          "Posez la grille anti-souris, réduisez l'entrée et laissez les colonies tranquilles.",
          "Colocar la rejilla contra ratones, reducir la piquera y dejar tranquilas las colonias.",
          "Załóż osłonę przeciw myszom, zwęź wylotek i zostaw rodziny w spokoju."]),
        ("Winter treatment in the brood-free time",
         ["Winterbehandlung in der brutfreien Zeit", "Traitement d'hiver hors couvain",
          "Tratamiento de invierno sin cría", "Zabieg zimowy w okresie bez czerwiu"]),
        ("After some days of hard frost, once, as approved.",
         ["Einmal, nach einigen Tagen mit strengem Frost, wie zugelassen.",
          "Une seule fois, après quelques jours de forte gelée, selon l'autorisation.",
          "Una vez, tras varios días de helada fuerte, según lo autorizado.",
          "Raz, po kilku dniach silnego mrozu, zgodnie z rejestracją."]),
        ("Feed candy if the stores run low", ["Futterteig geben, wenn das Futter knapp wird",
                                              "Donner du candi si les réserves baissent",
                                              "Dar candy si escasean las reservas",
                                              "Podaj ciasto, gdy zapasy się kończą"]),
        ("Lift the hive at the back: a light colony needs help now.",
         ["Die Beute hinten anheben: Ein leichtes Volk braucht jetzt Hilfe.",
          "Soupesez la ruche par l'arrière : une colonie légère a besoin d'aide maintenant.",
          "Levantar la colmena por detrás: una colonia ligera necesita ayuda ya.",
          "Unieś ul od tyłu: lekka rodzina potrzebuje teraz pomocy."]),
        ("Swarm control: look for queen cells",
         ["Schwarmkontrolle: nach Weiselzellen sehen", "Essaimage : chercher les cellules royales",
          "Control de enjambrazón: buscar realeras", "Kontrola rojowa: szukaj mateczników"]),
        ("Check every colony weekly, at the latest every 9 days.",
         ["Jedes Volk wöchentlich kontrollieren, spätestens alle 9 Tage.",
          "Visitez chaque colonie chaque semaine, au plus tard tous les 9 jours.",
          "Revisar cada colonia cada semana, como tarde cada 9 días.",
          "Sprawdzaj każdą rodzinę co tydzień, najpóźniej co 9 dni."]),
        ("Rapeseed honey: extract at once", ["Rapshonig: sofort schleudern",
                                             "Miel de colza : extraire sans attendre",
                                             "Miel de colza: extraer enseguida",
                                             "Miód rzepakowy: wiruj od razu"]),
        ("Rapeseed honey sets hard within days.",
         ["Rapshonig wird innerhalb weniger Tage fest.", "Le miel de colza durcit en quelques jours.",
          "La miel de colza se endurece en pocos días.", "Miód rzepakowy twardnieje w ciągu kilku dni."]),
    ]
}
#endif
