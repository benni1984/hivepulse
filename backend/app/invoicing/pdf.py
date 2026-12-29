"""Erzeugt eine französische Rechnung (Facture) als PDF mit allen Pflichtangaben."""
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (BaseDocTemplate, Frame, Image, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)
from xml.sax.saxutils import escape

import os
import re

import reportlab
from reportlab.lib.fonts import addMapping
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Schrift wird ins PDF eingebettet (Voraussetzung für PDF/A-3 / Factur-X)
_FD = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
for _n, _f in (("Vera", "Vera.ttf"), ("VeraBd", "VeraBd.ttf"), ("VeraIt", "VeraIt.ttf"), ("VeraBI", "VeraBI.ttf")):
    pdfmetrics.registerFont(TTFont(_n, os.path.join(_FD, _f)))
addMapping("Vera", 0, 0, "Vera"); addMapping("Vera", 1, 0, "VeraBd")
addMapping("Vera", 0, 1, "VeraIt"); addMapping("Vera", 1, 1, "VeraBI")

DEFAULT_COLOR = "#14532d"   # Hauptfarbe: Titel, Tabellenkopf, Summe
DEFAULT_ACCENT = "#f59e0b"  # Akzentfarbe: Linien, Kundenfeld
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def hex_or(v, default):
    return v if isinstance(v, str) and HEX_RE.match(v) else default


def _lin(c):
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(col):
    return 0.2126 * _lin(col.red) + 0.7152 * _lin(col.green) + 0.0722 * _lin(col.blue)


def on_color(col):
    """Schriftfarbe (weiß oder fast schwarz) mit dem besseren Kontrast auf der Fläche `col`."""
    dark = colors.HexColor("#1c1917")
    lc = luminance(col)
    c_white = 1.05 / (lc + 0.05)
    c_dark = (lc + 0.05) / (luminance(dark) + 0.05)
    return colors.white if c_white >= c_dark else dark


def readable_on_white(col, min_ratio=3.0):
    """Dunkelt `col` so weit ab, dass Text in dieser Farbe auf Weiß lesbar ist (für den Titel)."""
    for step in range(11):
        c = colors.Color(col.red * (1 - step / 10), col.green * (1 - step / 10), col.blue * (1 - step / 10))
        if 1.05 / (luminance(c) + 0.05) >= min_ratio:
            return c
    return colors.black


def mix_white(col, w):
    """Mischt `col` mit Weiß (w = Weißanteil 0..1): für zarte Hintergründe."""
    return colors.Color(col.red * (1 - w) + w, col.green * (1 - w) + w, col.blue * (1 - w) + w)
GREY = colors.HexColor("#555555")
LIGHT = colors.HexColor("#fffaf0")


def D(v):
    return Decimal(str(v or 0))


def money(x):
    s = f"{D(x):,.2f}".replace(",", " ").replace(".", ",")
    return s + " €"


def money_unit(x):
    """Einzelpreis: 2 Nachkommastellen, bei Bedarf bis 4 (z. B. 7,109 €)."""
    d = D(x)
    s = f"{d.quantize(Decimal('0.0001')):f}".rstrip("0")
    digits = max(2, len(s.split(".")[1]) if "." in s else 0)
    return f"{d:,.{digits}f}".replace(",", " ").replace(".", ",") + " €"


def num(x):
    s = f"{D(x).normalize():f}"
    return s.replace(".", ",")


def fdate(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:
        return s or ""


def P(text, style):
    return Paragraph(escape(text or "").replace("\n", "<br/>"), style)


def build_pdf(inv, logo=None, sample=False):
    s, c = inv["seller"], inv["customer"]
    MAIN = colors.HexColor(hex_or(s.get("color"), DEFAULT_COLOR))
    ACC = colors.HexColor(hex_or(s.get("accent"), DEFAULT_ACCENT))
    ON_MAIN = on_color(MAIN)
    TITLE = readable_on_white(MAIN)
    STRIPE = mix_white(MAIN, 0.94)
    BOX_BG = mix_white(ACC, 0.90)
    BOX_BORDER = mix_white(ACC, 0.45)
    exempt = bool(s.get("tva_exempt"))
    credit = inv.get("kind") == "credit"
    buf = BytesIO()

    base = ParagraphStyle("b", fontName="Vera", fontSize=9, leading=12)
    small = ParagraphStyle("s", parent=base, fontSize=7.5, leading=10, textColor=GREY)
    bold = ParagraphStyle("bold", parent=base, fontName="VeraBd")
    right = ParagraphStyle("r", parent=base, alignment=2)
    rightb = ParagraphStyle("rb", parent=bold, alignment=2)
    title = ParagraphStyle("t", parent=base, fontName="VeraBd", fontSize=22, leading=26,
                           textColor=TITLE, alignment=2)
    head = ParagraphStyle("h", parent=bold, textColor=ON_MAIN)
    headr = ParagraphStyle("hr", parent=head, alignment=2)

    def footer(canv, doc):
        canv.saveState()
        if sample:
            canv.setFont("VeraBd", 90)
            canv.setFillColor(colors.Color(0.5, 0.5, 0.5, alpha=0.12))
            canv.translate(A4[0] / 2, A4[1] / 2)
            canv.rotate(40)
            canv.drawCentredString(0, 0, "EXEMPLE")
            canv.rotate(-40)
            canv.translate(-A4[0] / 2, -A4[1] / 2)
        parts = [s.get("name") or ""]
        if s.get("legal_form"):
            parts[0] += f" – {s['legal_form']}"
            if s.get("capital"):
                parts[0] += f" au capital de {s['capital']} €"
        if s.get("siret"):
            parts.append(f"SIRET {s['siret']}")
        if s.get("rcs"):
            parts.append(s["rcs"])
        if s.get("tva_number"):
            parts.append(f"TVA intracom. {s['tva_number']}")
        canv.setFont("Vera", 7)
        canv.setFillColor(GREY)
        canv.drawCentredString(A4[0] / 2, 12 * mm, " · ".join(p for p in parts if p))
        if s.get("footer"):
            canv.drawCentredString(A4[0] / 2, 8.5 * mm, s["footer"][:160])
        canv.drawRightString(A4[0] - 18 * mm, 5 * mm, f"Page {doc.page}")
        canv.restoreState()

    doc = BaseDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                          topMargin=15 * mm, bottomMargin=22 * mm,
                          title=f"{'Avoir' if credit else 'Facture'} {inv['number']}", author=s.get("name") or "",
                          initialFontName="Vera")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=footer)])
    W = doc.width
    story = []

    # --- Briefkopf: Logo + Verkäufer | FACTURE ---
    left = []
    if logo:
        iw, ih = ImageReader(BytesIO(logo)).getSize()
        h = min(24 * mm, 60 * mm * ih / iw)
        left.append(Image(BytesIO(logo), width=h * iw / ih, height=h, hAlign="LEFT"))
        left.append(Spacer(1, 3 * mm))
    addr = [f"<b>{escape(s.get('name') or '')}</b>", escape(s.get("address") or ""),
            escape(f"{s.get('zip') or ''} {s.get('city') or ''}".strip())]
    if s.get("country") and s["country"].lower() not in ("france", "fr"):
        addr.append(escape(s["country"]))
    if s.get("phone"):
        addr.append("Tél. " + escape(s["phone"]))
    if s.get("email"):
        addr.append(escape(s["email"]))
    left.append(Paragraph("<br/>".join(a for a in addr if a), base))
    ident = []
    if s.get("siret"):
        ident.append(f"SIRET : {escape(s['siret'])}")
    if s.get("tva_number") and not exempt:
        ident.append(f"N° TVA intracommunautaire : {escape(s['tva_number'])}")
    if ident:
        left.append(Spacer(1, 1.5 * mm))
        left.append(Paragraph("<br/>".join(ident), small))

    if credit:
        meta = [[P("Avoir n°", base), P(inv["number"], rightb)],
                [P("Date d'émission", base), P(fdate(inv["issue_date"]), right)],
                [P("Sur facture n°", base), P(inv.get("ref_number") or "", right)],
                [P("Date de la facture", base), P(fdate(inv.get("ref_date")), right)]]
    else:
        meta = [[P("Facture n°", base), P(inv["number"], rightb)],
                [P("Date d'émission", base), P(fdate(inv["issue_date"]), right)],
                [P("Date de livraison / prestation", base), P(fdate(inv["delivery_date"]), right)],
                [P("Date d'échéance", base), P(fdate(inv["due_date"]), right)]]
    mt = Table(meta, colWidths=[52 * mm, 35 * mm])
    mt.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Vera"), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 1), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    right_col = [Paragraph("AVOIR" if credit else "FACTURE", title), Spacer(1, 3 * mm), mt]
    top = Table([[left, right_col]], colWidths=[W * 0.5, W * 0.5])
    top.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Vera"), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story += [top, Spacer(1, 8 * mm)]

    # --- Kunde ---
    cl = [f"<b>{escape(c.get('name') or '')}</b>", escape(c.get("address") or ""),
          escape(f"{c.get('zip') or ''} {c.get('city') or ''}".strip())]
    if c.get("country") and c["country"].lower() not in ("france", "fr"):
        cl.append(escape(c["country"]))
    if c.get("siret"):
        cl.append(f"SIREN/SIRET : {escape(c['siret'])}")
    if c.get("tva_number"):
        cl.append(f"N° TVA : {escape(c['tva_number'])}")
    cust = Table([[Paragraph("FACTURÉ À", small)],
                  [Paragraph("<br/>".join(x for x in cl if x), base)]], colWidths=[85 * mm])
    cust.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Vera"), ("BOX", (0, 0), (-1, -1), 0.6, BOX_BORDER), ("BACKGROUND", (0, 0), (-1, -1), BOX_BG),
                              ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    cust.hAlign = "RIGHT"
    story += [cust, Spacer(1, 4 * mm)]
    if credit:
        story += [Paragraph(f"<b>Motif de l'avoir :</b> {escape(inv.get('reason') or '')}", base), Spacer(1, 3 * mm)]
    if inv.get("operation") and not credit:
        story += [Paragraph(f"<b>Catégorie d'opération :</b> {escape(inv['operation'])}", base),
                  Spacer(1, 3 * mm)]

    # --- Positionen ---
    rows = [[Paragraph("Désignation", head), Paragraph("Qté", headr), Paragraph("Unité", head),
             Paragraph("PU HT", headr), Paragraph("TVA", headr), Paragraph("Total HT", headr)]]
    by_rate = {}
    for l in inv["lines"]:
        d = f"<b>{escape(l['name'])}</b>"
        if l.get("desc"):
            d += "<br/><font size=7.5 color='#555555'>" + escape(l["desc"]).replace("\n", "<br/>") + "</font>"
        rows.append([Paragraph(d, base), Paragraph(num(l["qty"]), right), Paragraph(escape(l.get("unit") or ""), base),
                     Paragraph(money_unit(l["price"]), right),
                     Paragraph("—" if exempt else num(l["vat"]) + " %", right),
                     Paragraph(money(l["total"]), right)])
        by_rate[l["vat"]] = by_rate.get(l["vat"], Decimal(0)) + D(l["total"])
    t = Table(rows, colWidths=[W - 118 * mm, 14 * mm, 18 * mm, 28 * mm, 18 * mm, 40 * mm], repeatRows=1)
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Vera"), 
        ("BACKGROUND", (0, 0), (-1, 0), MAIN), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, STRIPE]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#dddddd")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story += [t, Spacer(1, 4 * mm)]

    # --- Summen ---
    tot = []
    if not exempt:
        for r, base_ht in sorted(by_rate.items(), key=lambda x: D(x[0])):
            v = (base_ht * D(r) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
            tot.append([P(f"Base HT {num(r)} %", base), P(money(base_ht), right)])
            tot.append([P(f"TVA {num(r)} %", base), P(money(v), right)])
    tot.insert(0, [P("Total HT", bold), P(money(inv["total_ht"]), rightb)])
    if exempt:
        tot.append([P("TVA", base), P(money(0), right)])
    else:
        tot.insert(1, [P("Total TVA", bold), P(money(inv["total_tva"]), rightb)])
    tot.append([P("AVOIR TTC (EUR)" if credit else "TOTAL TTC (EUR)", ParagraphStyle("x", parent=bold, fontSize=11, textColor=ON_MAIN)),
                P(money(inv["total_ttc"]), ParagraphStyle("y", parent=rightb, fontSize=11, textColor=ON_MAIN))])
    tt = Table(tot, colWidths=[45 * mm, 35 * mm])
    tt.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Vera"), ("BACKGROUND", (0, -1), (-1, -1), MAIN), ("TOPPADDING", (0, 0), (-1, -1), 2),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("LINEABOVE", (0, 0), (-1, 0), 1, ACC)]))
    tt.hAlign = "RIGHT"
    story += [tt, Spacer(1, 6 * mm)]

    if exempt:
        story += [Paragraph("<b>TVA non applicable, art. 293 B du CGI.</b>", base), Spacer(1, 3 * mm)]
    else:
        for reason in dict.fromkeys(l["exemption"] for l in inv["lines"] if l.get("exemption")):
            story += [Paragraph(f"<b>Exonération de TVA : {escape(reason)}</b>", base), Spacer(1, 3 * mm)]

    if credit:
        txt = (f"Cet avoir annule ou corrige en tout ou partie la facture n° {escape(inv.get('ref_number') or '')} "
               f"du {fdate(inv.get('ref_date'))}. Il est à déduire du montant dû ou remboursé au client.")
        story += [Paragraph(txt, small)]
        if inv.get("notes"):
            story += [Spacer(1, 3 * mm), Paragraph(escape(inv["notes"]), small)]
        doc.build(story)
        return buf.getvalue()

    # --- Zahlungsbedingungen / Pflichtangaben ---
    is_b2b = bool(c.get("is_business"))
    pay = [f"<b>Conditions de paiement :</b> paiement à échéance du {fdate(inv['due_date'])}"
           + (f" par {escape(inv['payment_method'])}" if inv.get("payment_method") else "") + "."]
    if s.get("iban"):
        pay.append(f"IBAN : {escape(s['iban'])}" + (f" · BIC : {escape(s['bic'])}" if s.get("bic") else ""))
    pay.append("Escompte pour paiement anticipé : néant.")
    late = s.get("late_rate") or "3 x le taux d'intérêt légal"
    pay.append(f"En cas de retard de paiement, une pénalité de retard au taux de {escape(late)} sera appliquée"
               + (", ainsi qu'une indemnité forfaitaire pour frais de recouvrement de 40 € (art. L441-10 et D441-5 du Code de commerce)."
                  if is_b2b else "."))
    story += [Paragraph("<br/>".join(pay), small)]
    if inv.get("notes"):
        story += [Spacer(1, 3 * mm), Paragraph("<b>Remarques :</b> " + escape(inv["notes"]).replace("\n", "<br/>"), small)]

    doc.build(story)
    return buf.getvalue()
