from typing import Optional

MESSAGES = {
    "FREE_HIVE_LIMIT_REACHED": {
        "en": "Up to 10 colonies are free. A supporter subscription lifts the limit \u2014 nothing you already keep is affected.",
        "fr": "Jusqu\u2019\u00e0 10 ruches sont gratuites. L\u2019abonnement Supporter l\u00e8ve la limite \u2014 rien de ce que vous avez d\u00e9j\u00e0 n\u2019est touch\u00e9.",
        "de": "Bis zu 10 V\u00f6lker sind kostenlos. Mit einem Supporter-Abo entf\u00e4llt die Grenze \u2014 an dem, was du schon f\u00fchrst, \u00e4ndert sich nichts.",
        "es": "Hasta 10 colmenas son gratuitas. La suscripci\u00f3n Supporter quita el l\u00edmite; nada de lo que ya tienes se ve afectado.",
        "pl": "Do 10 rodzin pszczelich jest za darmo. Abonament Supporter znosi limit \u2014 to, co ju\u017c prowadzisz, pozostaje bez zmian.",
    },
    "SUPPORTER_REQUIRED_TO_INVITE": {
        "en": "To invite someone you need the supporter subscription, and this account does not have it. You find it in the app under Settings → Supporter, on the website under “Subscription”.",
        "fr": "Pour inviter quelqu’un, il faut l’abonnement Supporter, et ce compte ne l’a pas. Vous le trouverez dans l’application sous Paramètres → Soutien, sur le site sous « Abonnement ».",
        "de": "Zum Einladen brauchst du das Supporter-Abo, und dieses Konto hat es nicht. Du findest es in der App unter Einstellungen → Unterstützer, auf der Website unter „Abo“.",
        "es": "Para invitar a alguien necesitas la suscripción Supporter, y esta cuenta no la tiene. La encuentras en la app en Ajustes → Colaborador, y en la web en «Suscripción».",
        "pl": "Aby kogoś zaprosić, potrzebny jest abonament Supporter, a to konto go nie ma. Znajdziesz go w aplikacji w Ustawienia → Wspierający, a w serwisie pod „Abonament”.",
    },
    "SUPPORTER_REQUIRED": {
        "en": "This is part of the supporter subscription.",
        "fr": "Cela fait partie de l\u2019abonnement Supporter.",
        "de": "Das geh\u00f6rt zum Supporter-Abo.",
        "es": "Esto forma parte de la suscripci\u00f3n Supporter.",
        "pl": "To cz\u0119\u015b\u0107 abonamentu Supporter.",
    },
    # Deliberately does not name the mailbox: it is a setting (`beta_signup_email`) and the page
    # that shows this message shows the address beside it, so one place to change is enough.
    "BETA_SIGNUP_FAILED": {
        "en": "Your message could not be sent. Please write to us directly instead — the address is below.",
        "fr": "Votre message n’a pas pu être envoyé. Écrivez-nous directement — l’adresse est ci-dessous.",
        "de": "Deine Nachricht konnte nicht gesendet werden. Schreib uns bitte direkt — die Adresse steht darunter.",
        "es": "No se ha podido enviar tu mensaje. Escríbenos directamente: la dirección está debajo.",
        "pl": "Nie udało się wysłać Twojej wiadomości. Napisz do nas bezpośrednio — adres znajdziesz poniżej.",
    },
    "INVALID_CREDENTIALS": {
        "en": "Invalid email or password.",
        "fr": "Email ou mot de passe invalide.",
        "de": "Ungültige E-Mail oder Passwort.",
        "es": "Correo electrónico o contraseña no válidos.",
        "pl": "Nieprawidłowy adres e-mail lub hasło.",
    },
    "INVALID_IDENTITY_TOKEN": {
        "en": "That sign-in could not be verified. Please try again.",
        "fr": "Cette connexion n'a pas pu être vérifiée. Veuillez réessayer.",
        "de": "Diese Anmeldung konnte nicht bestätigt werden. Bitte versuche es erneut.",
        "es": "No se ha podido verificar este inicio de sesión. Inténtalo de nuevo.",
        "pl": "Nie udało się zweryfikować tego logowania. Spróbuj ponownie.",
    },
    "EMAIL_NOT_VERIFIED": {
        "en": "Your provider has not confirmed this email address.",
        "fr": "Votre fournisseur n'a pas confirmé cette adresse e-mail.",
        "de": "Dein Anbieter hat diese E-Mail-Adresse nicht bestätigt.",
        "es": "Tu proveedor no ha confirmado esta dirección de correo.",
        "pl": "Twój dostawca nie potwierdził tego adresu e-mail.",
    },
    "SOCIAL_SIGN_IN_UNCONFIGURED": {
        "en": "Signing in this way is not available yet.",
        "fr": "Cette méthode de connexion n'est pas encore disponible.",
        "de": "Diese Anmeldeart steht noch nicht zur Verfügung.",
        "es": "Este modo de inicio de sesión aún no está disponible.",
        "pl": "Ten sposób logowania nie jest jeszcze dostępny.",
    },
    "NO_PASSWORD_SET": {
        "en": "This account signs in with Apple or Google and has no password. Use \"Forgot password\" to set one.",
        "fr": "Ce compte se connecte avec Apple ou Google et n'a pas de mot de passe. Utilisez \"Mot de passe oublié\" pour en définir un.",
        "de": "Dieses Konto meldet sich mit Apple oder Google an und hat kein Passwort. Über \"Passwort vergessen\" lässt sich eines festlegen.",
        "es": "Esta cuenta inicia sesión con Apple o Google y no tiene contraseña. Usa \"Olvidé mi contraseña\" para crear una.",
        "pl": "To konto loguje się przez Apple lub Google i nie ma hasła. Użyj opcji „Nie pamiętam hasła”, aby je ustawić.",
    },
    "TOKEN_EXPIRED": {
        "en": "Access token has expired.",
        "fr": "Le jeton d'accès a expiré.",
        "de": "Das Zugriffstoken ist abgelaufen.",
        "es": "El token de acceso ha caducado.",
        "pl": "Token dostępu wygasł.",
    },
    "TOKEN_INVALID": {
        "en": "Could not validate credentials.",
        "fr": "Impossible de valider les informations d'identification.",
        "de": "Anmeldeinformationen konnten nicht überprüft werden.",
        "es": "No se han podido validar las credenciales.",
        "pl": "Nie udało się zweryfikować danych logowania.",
    },
    "FORBIDDEN": {
        "en": "You do not have permission to access this resource.",
        "fr": "Vous n'avez pas la permission d'accéder à cette ressource.",
        "de": "Sie haben keine Berechtigung, auf diese Ressource zuzugreifen.",
        "es": "No tienes permiso para acceder a este recurso.",
        "pl": "Nie masz uprawnień do tego zasobu.",
    },
    "POSTAL_CODE_NOT_FOUND": {
        "en": "That postal code could not be found in that country. A rating without a place cannot be used.",
        "fr": "Ce code postal est introuvable dans ce pays. Un avis sans lieu est inutilisable.",
        "de": "Diese Postleitzahl wurde in diesem Land nicht gefunden. Eine Bewertung ohne Ort ist nicht verwertbar.",
        "es": "No se ha encontrado ese código postal en ese país. Una valoración sin lugar no se puede usar.",
        "pl": "Nie znaleziono tego kodu pocztowego w tym kraju. Ocena bez miejsca jest nieprzydatna.",
    },
    "UNKNOWN_CALENDAR_ENTRY": {
        "en": "The timeline has no entry with that key.",
        "fr": "La chronologie ne contient aucune entrée avec cette clé.",
        "de": "Der Zeitstrahl hat keinen Eintrag mit diesem Schlüssel.",
        "es": "La cronología no tiene ninguna entrada con esa clave.",
        "pl": "Na osi czasu nie ma wpisu o tym kluczu.",
    },
    "NEWS_NOT_FOUND": {
        "en": "That news entry does not exist.",
        "fr": "Cette actualité n'existe pas.",
        "de": "Diese Meldung existiert nicht.",
        "es": "Esa noticia no existe.",
        "pl": "Ta wiadomość nie istnieje.",
    },
    "NEWS_INCOMPLETE": {
        "en": "To publish, every language needs a title and a text.",
        "fr": "Pour publier, chaque langue a besoin d'un titre et d'un texte.",
        "de": "Zum Veröffentlichen braucht jede Sprache einen Titel und einen Text.",
        "es": "Para publicar, cada idioma necesita un título y un texto.",
        "pl": "Aby opublikować, każdy język musi mieć tytuł i treść.",
    },
    "YEAR_PROPOSAL_NOT_FOUND": {
        "en": "That proposal does not exist.",
        "fr": "Cette proposition n'existe pas.",
        "de": "Dieser Vorschlag existiert nicht.",
        "es": "Esa propuesta no existe.",
        "pl": "Ta propozycja nie istnieje.",
    },
    "USER_NOT_FOUND": {
        "en": "User not found.",
        "fr": "Utilisateur introuvable.",
        "de": "Benutzer nicht gefunden.",
        "es": "Usuario no encontrado.",
        "pl": "Nie znaleziono użytkownika.",
    },
    "APIARY_NOT_FOUND": {
        "en": "Apiary not found.",
        "fr": "Rucher introuvable.",
        "de": "Bienenstand nicht gefunden.",
        "es": "Colmenar no encontrado.",
        "pl": "Nie znaleziono pasieki.",
    },
    "HIVE_NOT_FOUND": {
        "en": "Hive not found.",
        "fr": "Ruche introuvable.",
        "de": "Volk nicht gefunden.",
        "es": "Colmena no encontrada.",
        "pl": "Nie znaleziono rodziny pszczelej.",
    },
    "INSPECTION_NOT_FOUND": {
        "en": "Inspection not found.",
        "fr": "Inspection introuvable.",
        "de": "Kontrolle nicht gefunden.",
        "es": "Inspección no encontrada.",
        "pl": "Nie znaleziono przeglądu.",
    },
    # Invoicing (behind settings.invoices_enabled)
    "INVOICING_NOT_AVAILABLE": {
        "en": "Invoicing is not available yet.",
        "fr": "La facturation n’est pas encore disponible.",
        "de": "Rechnungen sind noch nicht verfügbar.",
        "es": "La facturación aún no está disponible.",
        "pl": "Faktury nie są jeszcze dostępne.",
    },
    "INVOICE_NOT_FOUND": {
        "en": "Invoice not found.",
        "fr": "Facture introuvable.",
        "de": "Rechnung nicht gefunden.",
        "es": "Factura no encontrada.",
        "pl": "Nie znaleziono faktury.",
    },
    "INVOICE_CUSTOMER_NOT_FOUND": {
        "en": "Customer not found.",
        "fr": "Client introuvable.",
        "de": "Kunde nicht gefunden.",
        "es": "Cliente no encontrado.",
        "pl": "Nie znaleziono klienta.",
    },
    "INVOICE_PRODUCT_NOT_FOUND": {
        "en": "Product not found.",
        "fr": "Produit introuvable.",
        "de": "Produkt nicht gefunden.",
        "es": "Producto no encontrado.",
        "pl": "Nie znaleziono produktu.",
    },
    "INVOICE_COMPANY_INCOMPLETE": {
        "en": "Please fill in your company details first (name, address and SIRET).",
        "fr": "Veuillez d’abord renseigner votre entreprise (nom, adresse et SIRET).",
        "de": "Bitte zuerst die Firmendaten ausfüllen (Name, Adresse und SIRET).",
        "es": "Primero completa los datos de tu empresa (nombre, dirección y SIRET).",
        "pl": "Najpierw uzupełnij dane firmy (nazwa, adres i SIRET).",
    },
    "INVOICE_LOGO_INVALID": {
        "en": "The logo could not be read. Please use a PNG or JPG image under 2 MB.",
        "fr": "Le logo n’a pas pu être lu. Utilisez une image PNG ou JPG de moins de 2 Mo.",
        "de": "Das Logo konnte nicht gelesen werden. Bitte ein PNG- oder JPG-Bild unter 2 MB verwenden.",
        "es": "No se ha podido leer el logotipo. Usa una imagen PNG o JPG de menos de 2 MB.",
        "pl": "Nie udało się odczytać logo. Użyj obrazu PNG lub JPG poniżej 2 MB.",
    },
    "INVOICE_CREDIT_INVALID": {
        "en": "This credit note is not possible: a credit note cannot be credited again, a reason is needed, and no line may be credited more than what is left of it.",
        "fr": "Cet avoir n’est pas possible : un avoir ne peut pas être de nouveau crédité, un motif est requis et aucune ligne ne peut être créditée au-delà du reste.",
        "de": "Diese Gutschrift ist nicht möglich: Eine Gutschrift lässt sich nicht erneut gutschreiben, ein Grund ist nötig, und keine Position darf mehr als den Rest gutgeschrieben bekommen.",
        "es": "Este abono no es posible: un abono no puede abonarse de nuevo, hace falta un motivo y ninguna línea puede abonarse por más de lo que queda.",
        "pl": "Ta korekta nie jest możliwa: korekty nie można skorygować ponownie, potrzebny jest powód, a żadnej pozycji nie można skorygować ponad pozostałą ilość.",
    },
    "INVOICE_BACKUP_INVALID": {
        "en": "This backup could not be read. Please use a ZIP file that HivePulse made.",
        "fr": "Cette sauvegarde n’a pas pu être lue. Utilisez un fichier ZIP créé par HivePulse.",
        "de": "Diese Sicherung konnte nicht gelesen werden. Bitte eine ZIP-Datei verwenden, die HivePulse erstellt hat.",
        "es": "No se ha podido leer esta copia de seguridad. Usa un archivo ZIP creado por HivePulse.",
        "pl": "Nie udało się odczytać tej kopii. Użyj pliku ZIP utworzonego przez HivePulse.",
    },
    "INVOICE_VAT_EXEMPTION_REQUIRED": {
        "en": "A line has 0 % VAT: please give the reason why no VAT is charged.",
        "fr": "Une ligne est à 0 % de TVA : indiquez le motif de l’exonération.",
        "de": "Eine Position hat 0 % MwSt.: Bitte den Grund für die Befreiung angeben.",
        "es": "Una línea tiene un 0 % de IVA: indica el motivo de la exención.",
        "pl": "Pozycja ma 0 % VAT: podaj podstawę zwolnienia.",
    },
    "INVOICE_NUMBERING_LOCKED": {
        "en": "The number format cannot change once an invoice exists for this year.",
        "fr": "Le format de numérotation ne peut plus changer dès qu’une facture existe pour cette année.",
        "de": "Das Nummernformat kann nicht mehr geändert werden, sobald es für dieses Jahr eine Rechnung gibt.",
        "es": "El formato de numeración no se puede cambiar cuando ya hay una factura de este año.",
        "pl": "Formatu numeracji nie można zmienić, gdy istnieje już faktura z tego roku.",
    },
    "INVOICE_DATE_TOO_EARLY": {
        "en": "The date is earlier than your last invoice. Numbers must follow the dates.",
        "fr": "La date est antérieure à votre dernière facture. Les numéros doivent suivre les dates.",
        "de": "Das Datum liegt vor deiner letzten Rechnung. Die Nummern müssen den Daten folgen.",
        "es": "La fecha es anterior a tu última factura. Los números deben seguir las fechas.",
        "pl": "Data jest wcześniejsza niż na ostatniej fakturze. Numery muszą iść zgodnie z datami.",
    },
    "INVOICE_DATE_IN_FUTURE": {
        "en": "An invoice cannot be dated in the future.",
        "fr": "Une facture ne peut pas être datée dans le futur.",
        "de": "Eine Rechnung kann nicht in der Zukunft datiert werden.",
        "es": "Una factura no puede tener fecha futura.",
        "pl": "Faktura nie może mieć daty z przyszłości.",
    },
    "INVOICE_LIMIT_REACHED": {
        "en": "You have reached the limit for this list.",
        "fr": "Vous avez atteint la limite de cette liste.",
        "de": "Du hast die Grenze für diese Liste erreicht.",
        "es": "Has alcanzado el límite de esta lista.",
        "pl": "Osiągnięto limit tej listy.",
    },
    "FIELD_DEFINITION_NOT_FOUND": {
        "en": "Field definition not found.",
        "fr": "Définition de champ introuvable.",
        "de": "Felddefinition nicht gefunden.",
        "es": "Definición de campo no encontrada.",
        "pl": "Nie znaleziono definicji pola.",
    },
    "QR_BATCH_NOT_FOUND": {
        "en": "QR batch not found.",
        "fr": "Lot QR introuvable.",
        "de": "QR-Charge nicht gefunden.",
        "es": "Lote de QR no encontrado.",
        "pl": "Nie znaleziono partii kodów QR.",
    },
    "QR_TOKEN_NOT_FOUND": {
        "en": "QR token does not exist.",
        "fr": "Le jeton QR n'existe pas.",
        "de": "QR-Token existiert nicht.",
        "es": "El código QR no existe.",
        "pl": "Ten kod QR nie istnieje.",
    },
    "QR_TOKEN_ALREADY_LINKED": {
        "en": "This QR code is already linked to a hive.",
        "fr": "Ce code QR est déjà lié à une ruche.",
        "de": "Dieser QR-Code ist bereits mit einem Volk verknüpft.",
        "es": "Este código QR ya está vinculado a una colmena.",
        "pl": "Ten kod QR jest już przypisany do rodziny pszczelej.",
    },
    "VERSION_CONFLICT": {
        "en": "Somebody else changed this in the meantime.",
        "fr": "Quelqu'un d'autre l'a modifié entre-temps.",
        "de": "Jemand anderes hat das inzwischen geändert.",
        "es": "Otra persona lo ha cambiado mientras tanto.",
        "pl": "W międzyczasie ktoś inny to zmienił.",
    },
    "ID_ALREADY_USED": {
        "en": "This id is already in use.",
        "fr": "Cet identifiant est déjà utilisé.",
        "de": "Diese Kennung ist schon vergeben.",
        "es": "Este identificador ya está en uso.",
        "pl": "Ten identyfikator jest już używany.",
    },
    "INVALID_CURSOR": {
        "en": "The synchronisation has to start again.",
        "fr": "La synchronisation doit recommencer.",
        "de": "Der Abgleich muss neu beginnen.",
        "es": "La sincronización tiene que empezar de nuevo.",
        "pl": "Synchronizacja musi zacząć się od nowa.",
    },
    "APIARY_HAS_HIVES": {
        "en": "Cannot delete an apiary that still contains hives.",
        "fr": "Impossible de supprimer un rucher qui contient encore des ruches.",
        "de": "Ein Bienenstand mit Völkern kann nicht gelöscht werden.",
        "es": "No se puede eliminar un colmenar que aún contiene colmenas.",
        "pl": "Nie można usunąć pasieki, w której nadal są rodziny pszczele.",
    },
    "QR_BATCH_IN_USE": {
        "en": "This batch contains codes that are attached to hives and cannot be deleted.",
        "fr": "Ce lot contient des codes associés à des ruches et ne peut pas être supprimé.",
        "de": "Diese Charge enthält Codes, die Völkern zugeordnet sind, und kann nicht gelöscht werden.",
        "es": "Este lote contiene códigos asociados a colmenas y no se puede eliminar.",
        "pl": "Ta partia zawiera kody przypisane do rodzin pszczelich i nie można jej usunąć.",
    },
    "TREATMENT_NOT_FOUND": {
        "en": "This treatment does not exist.",
        "fr": "Ce traitement n'existe pas.",
        "de": "Diese Behandlung gibt es nicht.",
        "es": "Este tratamiento no existe.",
        "pl": "Ten zabieg nie istnieje.",
    },
    "NOTHING_TO_MOVE": {
        "en": "These hives already stand there.",
        "fr": "Ces ruches sont déjà à cet endroit.",
        "de": "Diese Völker stehen schon dort.",
        "es": "Estas colmenas ya están ahí.",
        "pl": "Te rodziny pszczele już tam stoją.",
    },
    "OWNER_ONLY": {
        "en": "Only the owner can do this.",
        "fr": "Seul le propriétaire peut faire cela.",
        "de": "Das kann nur der Besitzer.",
        "es": "Solo el propietario puede hacer esto.",
        "pl": "Może to zrobić tylko właściciel.",
    },
    "SHARE_NOT_FOUND": {
        "en": "This invitation does not exist.",
        "fr": "Cette invitation n'existe pas.",
        "de": "Diese Einladung gibt es nicht.",
        "es": "Esta invitación no existe.",
        "pl": "To zaproszenie nie istnieje.",
    },
    "SHARE_TOKEN_INVALID": {
        "en": "This invitation link is no longer valid.",
        "fr": "Ce lien d'invitation n'est plus valide.",
        "de": "Dieser Einladungslink ist nicht mehr gültig.",
        "es": "Este enlace de invitación ya no es válido.",
        "pl": "Ten link z zaproszeniem już nie jest ważny.",
    },
    "SHARE_ALREADY_EXISTS": {
        "en": "This address has already been invited or already has access.",
        "fr": "Cette adresse a déjà été invitée ou a déjà accès.",
        "de": "Diese Adresse wurde bereits eingeladen oder hat schon Zugriff.",
        "es": "Esta dirección ya ha sido invitada o ya tiene acceso.",
        "pl": "Ten adres został już zaproszony lub ma już dostęp.",
    },
    "SHARE_WITH_SELF": {
        "en": "You cannot invite yourself.",
        "fr": "Vous ne pouvez pas vous inviter vous-même.",
        "de": "Du kannst dich nicht selbst einladen.",
        "es": "No puedes invitarte a ti mismo.",
        "pl": "Nie możesz zaprosić samego siebie.",
    },
    "EMAIL_ALREADY_REGISTERED": {
        "en": "This email address is already registered.",
        "fr": "Cette adresse email est déjà enregistrée.",
        "de": "Diese E-Mail-Adresse ist bereits registriert.",
        "es": "Esta dirección de correo ya está registrada.",
        "pl": "Ten adres e-mail jest już zarejestrowany.",
    },
    "QR_BATCH_LIMIT_EXCEEDED": {
        "en": "Count must be between 1 and 50.",
        "fr": "Le nombre doit être compris entre 1 et 50.",
        "de": "Die Anzahl muss zwischen 1 und 50 liegen.",
        "es": "La cantidad debe estar entre 1 y 50.",
        "pl": "Liczba musi mieścić się między 1 a 50.",
    },
    "RESET_TOKEN_INVALID": {
        "en": "This password reset link is invalid or has expired.",
        "fr": "Ce lien de réinitialisation est invalide ou a expiré.",
        "de": "Dieser Passwort-Reset-Link ist ungültig oder abgelaufen.",
        "es": "Este enlace para restablecer la contraseña no es válido o ha caducado.",
        "pl": "Ten link do resetowania hasła jest nieprawidłowy lub wygasł.",
    },
    # -- Validation (422) -------------------------------------------------------
    #
    # A rejected field used to leave the server in pydantic's own English -- "Input should be
    # less than or equal to 10" -- and lib/api.ts joins those straight into what the beekeeper
    # reads. So the one place a user is most likely to end up was the one place five languages
    # did not reach (#446). app/validation.py turns a pydantic error into one of these.
    #
    # {field} is filled from the FIELD_* entries below, {limit} from pydantic's own ctx.
    "VALIDATION_TOO_LARGE": {
        "en": "{field}: at most {limit}.",
        "de": "{field}: höchstens {limit}.",
        "fr": "{field} : au maximum {limit}.",
        "es": "{field}: como máximo {limit}.",
        "pl": "{field}: najwyżej {limit}.",
    },
    "VALIDATION_TOO_SMALL": {
        "en": "{field}: at least {limit}.",
        "de": "{field}: mindestens {limit}.",
        "fr": "{field} : au minimum {limit}.",
        "es": "{field}: al menos {limit}.",
        "pl": "{field}: co najmniej {limit}.",
    },
    "VALIDATION_TOO_LONG": {
        "en": "{field}: at most {limit} characters.",
        "de": "{field}: höchstens {limit} Zeichen.",
        "fr": "{field} : au maximum {limit} caractères.",
        "es": "{field}: como máximo {limit} caracteres.",
        "pl": "{field}: najwyżej {limit} znaków.",
    },
    "VALIDATION_TOO_SHORT": {
        "en": "{field}: at least {limit} characters.",
        "de": "{field}: mindestens {limit} Zeichen.",
        "fr": "{field} : au minimum {limit} caractères.",
        "es": "{field}: al menos {limit} caracteres.",
        "pl": "{field}: co najmniej {limit} znaków.",
    },
    "VALIDATION_DATE_IN_FUTURE": {
        "en": "{field} cannot be in the future.",
        "de": "{field} kann nicht in der Zukunft liegen.",
        "fr": "{field} ne peut pas être dans le futur.",
        "es": "{field} no puede estar en el futuro.",
        "pl": "{field} nie może być w przyszłości.",
    },
    # For a day that is *meant* to be in the future -- a planned treatment -- where the
    # ceiling is far rather than today.
    "VALIDATION_DATE_TOO_LATE": {
        "en": "{field} cannot be after {limit}.",
        "de": "{field} kann nicht nach {limit} liegen.",
        "fr": "{field} ne peut pas être postérieur à {limit}.",
        "es": "{field} no puede ser posterior a {limit}.",
        "pl": "{field} nie może być późniejsza niż {limit}.",
    },
    "VALIDATION_DATE_TOO_EARLY": {
        "en": "{field} cannot be before {limit}.",
        "de": "{field} kann nicht vor {limit} liegen.",
        "fr": "{field} ne peut pas être antérieur à {limit}.",
        "es": "{field} no puede ser anterior a {limit}.",
        "pl": "{field} nie może być wcześniejsza niż {limit}.",
    },
    "VALIDATION_REQUIRED": {
        "en": "{field} is required.",
        "de": "{field} ist erforderlich.",
        "fr": "{field} est obligatoire.",
        "es": "{field} es obligatorio.",
        "pl": "{field} jest wymagane.",
    },
    "VALIDATION_NOT_A_NUMBER": {
        "en": "{field} must be a number.",
        "de": "{field} muss eine Zahl sein.",
        "fr": "{field} doit être un nombre.",
        "es": "{field} debe ser un número.",
        "pl": "{field} musi być liczbą.",
    },
    # Phrased as a label and not a sentence, because the field this fires on most is itself
    # called Date: "Date must be a date in the form ..." says it twice.
    "VALIDATION_NOT_AN_EMAIL": {
        "en": "{field}: this is not a valid e-mail address.",
        "de": "{field}: das ist keine gültige E-Mail-Adresse.",
        "fr": "{field} : ce n'est pas une adresse e-mail valide.",
        "es": "{field}: esta no es una dirección de correo válida.",
        "pl": "{field}: to nie jest prawidłowy adres e-mail.",
    },
    "VALIDATION_NOT_A_DATE": {
        "en": "{field}: a date in the form YYYY-MM-DD.",
        "de": "{field}: ein Datum in der Form JJJJ-MM-TT.",
        "fr": "{field} : une date au format AAAA-MM-JJ.",
        "es": "{field}: una fecha con el formato AAAA-MM-DD.",
        "pl": "{field}: data w formacie RRRR-MM-DD.",
    },
    "VALIDATION_NOT_ALLOWED": {
        "en": "{field} has a value that is not allowed.",
        "de": "{field} hat einen Wert, der nicht zulässig ist.",
        "fr": "{field} a une valeur non autorisée.",
        "es": "{field} tiene un valor no permitido.",
        "pl": "{field} ma niedozwoloną wartość.",
    },
    "VALIDATION_INVALID": {
        "en": "{field} is not valid.",
        "de": "{field} ist ungültig.",
        "fr": "{field} n'est pas valide.",
        "es": "{field} no es válido.",
        "pl": "{field} jest nieprawidłowe.",
    },

    # -- Field names, as the screens say them -----------------------------------
    #
    # The server has to translate these, because it is the one naming the field in a validation
    # message. The vocabulary per language is fixed in CLAUDE.md: Bienenstand / Volk / Kontrolle,
    # rucher / ruche / visite, colmenar / colmena / revisión, pasieka / rodzina pszczela / przegląd.
    #
    # A field with no entry here falls back to its own name with the underscores taken out, which
    # is readable English and better than nothing -- see app/validation.py.
    "FIELD_ACQUISITION_DATE": {
        "en": "Acquisition date", "de": "Anschaffungsdatum",
        "fr": "Date d'acquisition", "es": "Fecha de adquisición",
        "pl": "Data nabycia",
    },
    "FIELD_DATE": {
        "en": "Date", "de": "Datum", "fr": "Date", "es": "Fecha", "pl": "Data",
    },
    # The web said "Bruträhmchen", both apps said "Brutwaben", and one Android chart said
    # "Bruträhmchen-Verlauf" next to a field saying "Brutwaben". Settled as Brutrahmen (#447) and
    # renamed everywhere a reader sees it. The historical entries in lib/news.ts and
    # lib/releaseNotes.ts keep the old word on purpose: they record what was on the screen then.
    #
    # Honey frames went the same way and only afterwards: this comment named brood and the
    # rename followed the comment, so "Honigwaben" survived one field over, with Android's
    # chart still saying "Honigrähmchen-Verlauf" beside it. Both are "…rahmen" now, and the
    # section header over them is "Rahmen" on both phones (it was "Rähmchen"/"Waben").
    "FIELD_BROOD_FRAMES": {
        "en": "Brood frames", "de": "Brutrahmen", "fr": "Cadres de couvain",
        "es": "Cuadros de cría", "pl": "Ramki z czerwiem",
    },
    "FIELD_HONEY_FRAMES": {
        "en": "Honey frames", "de": "Honigrahmen", "fr": "Cadres de miel",
        "es": "Cuadros de miel", "pl": "Ramki z miodem",
    },
    "FIELD_POPULATION_STRENGTH": {
        "en": "Colony strength", "de": "Volksstärke", "fr": "Force de la colonie",
        "es": "Fuerza de la colonia", "pl": "Siła rodziny",
    },
    # Android spells this out (field_varroa_level) where the web label is the bare word "Varroa".
    # In a sentence the bare word says too little, so Android's wording is used.
    "FIELD_VARROA_LEVEL": {
        "en": "Varroa infestation", "de": "Varroa-Befall", "fr": "Infestation varroa",
        "es": "Infestación de varroa", "pl": "Zarażenie Varroa",
    },
    "FIELD_VARROA_COUNT": {
        "en": "Varroa count", "de": "Varroa-Zahl", "fr": "Nombre de varroas",
        "es": "Recuento de varroa", "pl": "Liczba warrozy",
    },
    "FIELD_WEIGHT_KG": {
        "en": "Weight", "de": "Gewicht", "fr": "Poids", "es": "Peso", "pl": "Waga",
    },
    "FIELD_NOTES": {
        "en": "Notes", "de": "Notizen", "fr": "Notes", "es": "Notas", "pl": "Notatki",
    },
    "FIELD_NOTE": {
        "en": "Note", "de": "Notiz", "fr": "Note", "es": "Nota", "pl": "Notatka",
    },
    "FIELD_TREATMENT_APPLIED": {
        "en": "Treatment applied", "de": "Behandlung", "fr": "Traitement appliqué",
        "es": "Tratamiento aplicado", "pl": "Zastosowane leczenie",
    },
    "FIELD_FEEDING_TYPE": {
        "en": "Feed", "de": "Futter", "fr": "Nourrissement", "es": "Alimento", "pl": "Pokarm",
    },
    "FIELD_QUEEN_COLOR": {
        "en": "Queen colour", "de": "Königinnenfarbe", "fr": "Couleur de la reine",
        "es": "Color de la reina", "pl": "Kolor matki",
    },
    # Read off the screens, not invented: messages/<locale>.json dash.hive.mood and Android's
    # field_mood agree in English, German, French and Polish. The Spanish disagreed — web
    # "Comportamiento", Android "Estado de ánimo", and the web's own members page a third
    # "Buen humor" — and is settled on "comportamiento" everywhere this field or its charts
    # are named. "ánimo" stays nowhere; "en calma"/"tranquila" remain the VALUES.
    #
    # check_app_wording could not see any of it: it compares identical English of 12
    # characters or more, and this field's English is "Mood".
    "FIELD_MOOD": {
        "en": "Mood", "de": "Stimmung", "fr": "Humeur",
        "es": "Comportamiento", "pl": "Temperament",
    },
    "FIELD_LATITUDE": {
        "en": "Latitude", "de": "Breitengrad", "fr": "Latitude",
        "es": "Latitud", "pl": "Szerokość geograficzna",
    },
    "FIELD_LONGITUDE": {
        "en": "Longitude", "de": "Längengrad", "fr": "Longitude",
        "es": "Longitud", "pl": "Długość geograficzna",
    },
    "FIELD_NAME": {
        "en": "Name", "de": "Name", "fr": "Nom", "es": "Nombre", "pl": "Nazwa",
    },
    "FIELD_DESCRIPTION": {
        "en": "Description", "de": "Beschreibung", "fr": "Description",
        "es": "Descripción", "pl": "Opis",
    },
    "FIELD_ADDRESS": {
        "en": "Address", "de": "Adresse", "fr": "Adresse", "es": "Dirección", "pl": "Adres",
    },
    "FIELD_COUNT": {
        "en": "Count", "de": "Anzahl", "fr": "Nombre", "es": "Cantidad", "pl": "Liczba",
    },
    "FIELD_CAUGHT_ON": {
        "en": "Catch date", "de": "Fangdatum", "fr": "Date de capture",
        "es": "Fecha de captura", "pl": "Data odłowu",
    },
    "FIELD_DONE_ON": {
        "en": "Completion date", "de": "Erledigt am", "fr": "Date de réalisation",
        "es": "Fecha de realización", "pl": "Data wykonania",
    },
    "FIELD_MOVED_ON": {
        "en": "Move date", "de": "Umzugsdatum", "fr": "Date du déplacement",
        "es": "Fecha del traslado", "pl": "Data przeniesienia",
    },
    "FIELD_DUE_ON": {
        "en": "Due date", "de": "Fällig am", "fr": "Échéance",
        "es": "Fecha prevista", "pl": "Termin",
    },
    "FIELD_PRODUCT": {
        "en": "Product", "de": "Mittel", "fr": "Produit", "es": "Producto", "pl": "Preparat",
    },
    "FIELD_PASSWORD": {
        "en": "Password", "de": "Passwort", "fr": "Mot de passe",
        "es": "Contraseña", "pl": "Hasło",
    },
    "FIELD_NEW_PASSWORD": {
        "en": "New password", "de": "Neues Passwort", "fr": "Nouveau mot de passe",
        "es": "Nueva contraseña", "pl": "Nowe hasło",
    },
    "FIELD_EMAIL": {
        "en": "Email address", "de": "E-Mail-Adresse", "fr": "Adresse e-mail",
        "es": "Correo electrónico", "pl": "Adres e-mail",
    },
    "FIELD_REPORTER_NAME": {
        "en": "Your name", "de": "Dein Name", "fr": "Votre nom",
        "es": "Tu nombre", "pl": "Twoje imię",
    },
    "FIELD_POSTAL_CODE": {
        "en": "Postal code", "de": "Postleitzahl", "fr": "Code postal",
        "es": "Código postal", "pl": "Kod pocztowy",
    },
    "FIELD_YEARS_KEEPING": {
        "en": "Years of beekeeping", "de": "Jahre Imkererfahrung", "fr": "Années d'apiculture",
        "es": "Años de apicultura", "pl": "Lata pszczelarstwa",
    },
    "FIELD_REMINDER_INTERVAL_DAYS": {
        "en": "Reminder interval", "de": "Erinnerungsabstand", "fr": "Intervalle de rappel",
        "es": "Intervalo de recordatorio", "pl": "Odstęp przypomnień",
    },
}


SUPPORTED_LANGUAGES = ("en", "de", "fr", "es", "pl")


def pick_language(accept_language: Optional[str] = None) -> str:
    """The language to answer in, or English.

    Lifted out of get_message() unchanged, because error messages are no longer the only thing
    that has to be in the reader's language: the treatment record is a legal document, and a
    German authority expects German column headings (#477).
    """
    if accept_language:
        for part in accept_language.split(","):
            tag = part.strip().split(";")[0].strip()[:2].lower()
            # "es" used to be missing here, so Spanish clients got English even for
            # the messages that did have a Spanish translation.
            if tag in SUPPORTED_LANGUAGES:
                return tag
    return "en"


def get_message(code: str, accept_language: Optional[str] = None) -> str:
    lang = pick_language(accept_language)
    messages = MESSAGES.get(code, {})
    return messages.get(lang, messages.get("en", code))


def error(code: str, accept_language: Optional[str] = None) -> dict:
    return {"code": code, "message": get_message(code, accept_language)}
