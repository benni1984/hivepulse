"""Factur-X / ZUGFeRD (Profil EN 16931) aus einer gespeicherten Rechnung.

build_xml(inv)        -> CII-XML (bytes)
build_facturx(pdf, inv) -> PDF mit eingebettetem XML (Factur-X), inkl. PDF/A-3-Metadaten und Output-Intent
"""
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO

from lxml import etree

NS = {
    "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
    "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
    "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
    "qdt": "urn:un:unece:uncefact:data:standard:QualifiedDataType:100",
}
GUIDELINE = "urn:cen.eu:en16931:2017"

COUNTRIES = {"france": "FR", "fr": "FR", "belgique": "BE", "belgium": "BE", "belgien": "BE", "suisse": "CH",
             "schweiz": "CH", "switzerland": "CH", "deutschland": "DE", "allemagne": "DE", "germany": "DE",
             "luxembourg": "LU", "luxemburg": "LU", "espagne": "ES", "italie": "IT", "monaco": "MC"}
UNITS = {"kg": "KGM", "g": "GRM", "l": "LTR", "litre": "LTR", "litres": "LTR", "m": "MTR", "h": "HUR",
         "heure": "HUR", "jour": "DAY"}
PAYMENT_CODES = {"virement bancaire": "30", "espèces": "10", "chèque": "20", "carte bancaire": "48"}


def D(v):
    return Decimal(str(v if v not in (None, "") else 0))


def amt(x):
    return f"{D(x).quantize(Decimal('0.01'), ROUND_HALF_UP):f}"


def qty(x):
    s = f"{abs(D(x)).normalize():f}"
    return s


def ymd(s):
    return datetime.strptime(s, "%Y-%m-%d").strftime("%Y%m%d")


def country(c):
    c = (c or "").strip()
    if len(c) == 2:
        return c.upper()
    return COUNTRIES.get(c.lower(), "FR")


def siren(s):
    digits = "".join(ch for ch in (s or "") if ch.isdigit())
    return digits[:9] if len(digits) >= 9 else ""


def _el(parent, tag, text=None, **attrs):
    prefix, name = tag.split(":")
    e = etree.SubElement(parent, f"{{{NS[prefix]}}}{name}", **attrs)
    if text is not None:
        e.text = str(text)
    return e


def _party(parent, tag, p, email=None, fiscal_fallback=False):
    t = _el(parent, tag)
    _el(t, "ram:Name", p.get("name") or "")
    sid = siren(p.get("siret"))
    if sid:
        _el(_el(t, "ram:SpecifiedLegalOrganization"), "ram:ID", sid, schemeID="0002")
    a = _el(t, "ram:PostalTradeAddress")
    if p.get("zip"):
        _el(a, "ram:PostcodeCode", p["zip"])
    if p.get("address"):
        _el(a, "ram:LineOne", p["address"])
    if p.get("city"):
        _el(a, "ram:CityName", p["city"])
    _el(a, "ram:CountryID", country(p.get("country")))
    if sid:  # elektronische Adresse im französischen Plattformnetz: SIREN, Schema 0225
        _el(_el(t, "ram:URIUniversalCommunication"), "ram:URIID", sid, schemeID="0225")
    elif email:
        _el(_el(t, "ram:URIUniversalCommunication"), "ram:URIID", email, schemeID="EM")
    if p.get("tva_number"):
        _el(_el(t, "ram:SpecifiedTaxRegistration"), "ram:ID", p["tva_number"].replace(" ", ""), schemeID="VA")
    elif fiscal_fallback and sid:  # z. B. Franchise en base: keine TVA-Nr., stattdessen Steuernummer (BT-32)
        _el(_el(t, "ram:SpecifiedTaxRegistration"), "ram:ID", sid, schemeID="FC")


def build_xml(inv):
    s, c = inv["seller"], inv["customer"]
    credit = inv.get("kind") == "credit"
    exempt = bool(s.get("tva_exempt"))
    root = etree.Element(f"{{{NS['rsm']}}}CrossIndustryInvoice", nsmap=NS)

    ctx = _el(root, "rsm:ExchangedDocumentContext")
    # BT-23 Rechnungsmodus (cadre de facturation): B1 Waren, S1 Dienstleistung, M1 gemischt
    op = (inv.get("operation") or "").lower()
    mode = "M1" if "biens et" in op else ("S1" if "service" in op else "B1")
    _el(_el(ctx, "ram:BusinessProcessSpecifiedDocumentContextParameter"), "ram:ID", mode)
    _el(_el(ctx, "ram:GuidelineSpecifiedDocumentContextParameter"), "ram:ID", GUIDELINE)

    doc = _el(root, "rsm:ExchangedDocument")
    _el(doc, "ram:ID", inv["number"])
    _el(doc, "ram:TypeCode", "381" if credit else "380")
    _el(_el(doc, "ram:IssueDateTime"), "udt:DateTimeString", ymd(inv["issue_date"]), format="102")

    def note(text, code):
        n = _el(doc, "ram:IncludedNote")
        _el(n, "ram:Content", text)
        _el(n, "ram:SubjectCode", code)

    legal = s.get("name") or ""
    if s.get("legal_form"):
        legal += f" – {s['legal_form']}"
        if s.get("capital"):
            legal += f" au capital de {s['capital']} €"
    if s.get("siret"):
        legal += f" – SIRET {s['siret']}"
    if s.get("rcs"):
        legal += f" – {s['rcs']}"
    note(legal, "ABL")
    if credit and inv.get("reason"):
        note(f"Motif de l'avoir : {inv['reason']}", "AAI")
    late = s.get("late_rate") or "3 x le taux d'intérêt légal"
    note(f"En cas de retard de paiement, pénalité de retard au taux de {late}.", "PMD")
    if c.get("is_business"):
        note("Indemnité forfaitaire pour frais de recouvrement en cas de retard de paiement : 40 €.", "PMT")
    else:
        note("Indemnité forfaitaire de 40 € pour frais de recouvrement : applicable aux clients professionnels uniquement.", "PMT")
    note("Escompte pour paiement anticipé : néant.", "AAB")
    if exempt:
        note("TVA non applicable, art. 293 B du CGI.", "TXD")
    if inv.get("operation"):
        note(f"Catégorie d'opération : {inv['operation']}", "AAI")

    tx = _el(root, "rsm:SupplyChainTradeTransaction")

    # Steuerkategorie je Satz
    reasons = list(dict.fromkeys(l["exemption"] for l in inv["lines"] if l.get("exemption")))
    reason = "TVA non applicable, art. 293 B du CGI" if exempt else " ; ".join(reasons)

    def cat(rate):
        if exempt:
            return "E"
        if D(rate) != 0:
            return "S"
        # Invoices issued before a reason was asked for keep "zero rated".
        return "E" if reason else "Z"

    by_rate = {}
    for i, l in enumerate(inv["lines"], 1):
        li = _el(tx, "ram:IncludedSupplyChainTradeLineItem")
        _el(_el(li, "ram:AssociatedDocumentLineDocument"), "ram:LineID", i)
        prod = _el(li, "ram:SpecifiedTradeProduct")
        _el(prod, "ram:Name", l["name"])
        if l.get("desc"):
            _el(prod, "ram:Description", l["desc"])
        _el(_el(_el(li, "ram:SpecifiedLineTradeAgreement"), "ram:NetPriceProductTradePrice"),
            "ram:ChargeAmount", f"{D(l['price']):f}")
        unit = UNITS.get((l.get("unit") or "").strip().lower(), "C62")
        _el(_el(li, "ram:SpecifiedLineTradeDelivery"), "ram:BilledQuantity", qty(l["qty"]), unitCode=unit)
        st = _el(li, "ram:SpecifiedLineTradeSettlement")
        tax = _el(st, "ram:ApplicableTradeTax")
        _el(tax, "ram:TypeCode", "VAT")
        _el(tax, "ram:CategoryCode", cat(l["vat"]))
        _el(tax, "ram:RateApplicablePercent", f"{D(l['vat']).normalize():f}" if not exempt else "0")
        _el(_el(st, "ram:SpecifiedTradeSettlementLineMonetarySummation"), "ram:LineTotalAmount", amt(abs(D(l["total"]))))
        key = "0" if exempt else str(D(l["vat"]).normalize())
        by_rate[key] = by_rate.get(key, Decimal(0)) + abs(D(l["total"]))

    ag = _el(tx, "ram:ApplicableHeaderTradeAgreement")
    _party(ag, "ram:SellerTradeParty", s, s.get("email") or None, fiscal_fallback=True)
    _party(ag, "ram:BuyerTradeParty", c)

    dl = _el(tx, "ram:ApplicableHeaderTradeDelivery")
    _el(_el(_el(dl, "ram:ActualDeliverySupplyChainEvent"), "ram:OccurrenceDateTime"),
        "udt:DateTimeString", ymd(inv["delivery_date"] or inv["issue_date"]), format="102")

    se = _el(tx, "ram:ApplicableHeaderTradeSettlement")
    _el(se, "ram:InvoiceCurrencyCode", "EUR")
    if not credit:
        pm = _el(se, "ram:SpecifiedTradeSettlementPaymentMeans")
        code = PAYMENT_CODES.get((inv.get("payment_method") or "").lower(), "ZZZ")
        if code == "30" and not s.get("iban"):
            code = "1"  # Überweisung ohne IBAN: Zahlungsart «nicht näher bestimmt» (EN 16931 verlangt sonst eine IBAN)
        _el(pm, "ram:TypeCode", code)
        if s.get("iban") and (inv.get("payment_method") or "").lower() == "virement bancaire":
            _el(_el(pm, "ram:PayeePartyCreditorFinancialAccount"), "ram:IBANID", s["iban"].replace(" ", ""))
            if s.get("bic"):
                _el(_el(pm, "ram:PayeeSpecifiedCreditorFinancialInstitution"), "ram:BICID", s["bic"].replace(" ", ""))

    total_ht = Decimal(0)
    total_tax = Decimal(0)
    for rate in sorted(by_rate, key=lambda r: D(r)):
        base = by_rate[rate]
        tax_amt = Decimal(0) if exempt else (base * D(rate) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
        total_ht += base
        total_tax += tax_amt
        t = _el(se, "ram:ApplicableTradeTax")
        _el(t, "ram:CalculatedAmount", amt(tax_amt))
        _el(t, "ram:TypeCode", "VAT")
        if cat(rate) == "E":
            _el(t, "ram:ExemptionReason", reason)
        _el(t, "ram:BasisAmount", amt(base))
        _el(t, "ram:CategoryCode", cat(rate))
        _el(t, "ram:RateApplicablePercent", f"{D(rate).normalize():f}")

    if not credit:
        terms = _el(se, "ram:SpecifiedTradePaymentTerms")
        _el(terms, "ram:Description", f"Paiement à échéance du {datetime.strptime(inv['due_date'], '%Y-%m-%d').strftime('%d/%m/%Y')}")
        _el(_el(terms, "ram:DueDateDateTime"), "udt:DateTimeString", ymd(inv["due_date"]), format="102")

    ms = _el(se, "ram:SpecifiedTradeSettlementHeaderMonetarySummation")
    grand = total_ht + total_tax
    _el(ms, "ram:LineTotalAmount", amt(total_ht))
    _el(ms, "ram:TaxBasisTotalAmount", amt(total_ht))
    _el(ms, "ram:TaxTotalAmount", amt(total_tax), currencyID="EUR")
    _el(ms, "ram:GrandTotalAmount", amt(grand))
    _el(ms, "ram:DuePayableAmount", amt(grand))

    if credit and inv.get("ref_number"):
        ref = _el(se, "ram:InvoiceReferencedDocument")
        _el(ref, "ram:IssuerAssignedID", inv["ref_number"])
        if inv.get("ref_date"):
            _el(_el(ref, "ram:FormattedIssueDateTime"), "qdt:DateTimeString", ymd(inv["ref_date"]), format="102")

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def _add_output_intent(pdf_bytes):
    """Fügt ein sRGB-Output-Intent hinzu (Voraussetzung für PDF/A bei RGB-Farben)."""
    from PIL import ImageCms
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import (DictionaryObject, NameObject, NumberObject, StreamObject,
                               TextStringObject, ArrayObject)
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    w = PdfWriter(clone_from=PdfReader(BytesIO(pdf_bytes)))
    st = StreamObject()
    st._data = icc
    st[NameObject("/N")] = NumberObject(3)
    st[NameObject("/Alternate")] = NameObject("/DeviceRGB")
    st_ref = w._add_object(st)
    oi = DictionaryObject({
        NameObject("/Type"): NameObject("/OutputIntent"),
        NameObject("/S"): NameObject("/GTS_PDFA1"),
        NameObject("/OutputConditionIdentifier"): TextStringObject("sRGB IEC61966-2.1"),
        NameObject("/Info"): TextStringObject("sRGB IEC61966-2.1"),
        NameObject("/DestOutputProfile"): st_ref,
    })
    w._root_object[NameObject("/OutputIntents")] = ArrayObject([w._add_object(oi)])
    out = BytesIO()
    w.write(out)
    return out.getvalue()


def build_facturx(pdf_bytes, inv):
    from facturx import generate_from_binary
    xml = build_xml(inv)
    credit = inv.get("kind") == "credit"
    meta = {"author": inv["seller"].get("name") or "", "keywords": "Factur-X, EN 16931",
            "title": f"{'Avoir' if credit else 'Facture'} {inv['number']}",
            "subject": f"{'Avoir' if credit else 'Facture'} {inv['number']} de {inv['seller'].get('name') or ''}"}
    pdf = generate_from_binary(pdf_bytes, xml, flavor="factur-x", level="en16931", check_xsd=True,
                               pdf_metadata=meta, lang="fr-FR")
    return _add_output_intent(pdf)


_SCH = None
_EXEC = {}


def validate_xml(xml_bytes):
    """Prüft das XML gegen die offiziellen Schematron-Regeln (EN 16931 + französische Reform BR-FR).

    Gibt eine Liste (Regelwerk, Schweregrad, Text) zurück; None, wenn saxonche nicht installiert ist.
    """
    global _SCH
    try:
        from saxonche import PySaxonProcessor
    except ImportError:
        return None
    import os
    import tempfile
    import facturx
    base = os.path.join(os.path.dirname(facturx.__file__), "xsd_and_schematron")
    rules = {"EN 16931": os.path.join(base, "facturx-en16931", "FACTUR-X_EN16931.xslt"),
             "FR": os.path.join(base, "cii-schematron-fr-ctc", "BR-FR-Flux2-Schematron-CII.xslt")}
    if _SCH is None:
        _SCH = PySaxonProcessor(license=False)
    proc = _SCH
    problems = []
    with tempfile.NamedTemporaryFile(suffix=".xml", delete=False) as f:
        f.write(xml_bytes)
        path = f.name
    try:
        for name, xsl in rules.items():
            if name not in _EXEC:
                _EXEC[name] = proc.new_xslt30_processor().compile_stylesheet(stylesheet_file=xsl)
            svrl = _EXEC[name].transform_to_string(source_file=path)
            node = proc.parse_xml(xml_text=svrl)
            xp = proc.new_xpath_processor()
            xp.declare_namespace("svrl", "http://purl.oclc.org/dsdl/svrl")
            xp.set_context(xdm_item=node)
            for item in (xp.evaluate("//svrl:failed-assert") or []):
                xp.set_context(xdm_item=item)
                flag = xp.evaluate_single("string(@flag)")
                text = xp.evaluate_single("normalize-space(string(svrl:text))")
                problems.append((name, flag.string_value if flag else "", text.string_value if text else ""))
    finally:
        os.unlink(path)
    return problems
