"""Invoices and credit notes as Factur-X PDFs (French law, German and French interface).

**Behind `settings.invoices_enabled`.** While it is off, only an admin gets through; anybody
else is told the page does not exist. See `get_invoice_user`.

The rules that matter, each with a test:

* **Invoices are never changed or deleted.** There is no PUT or DELETE for them. A mistake is
  corrected by a credit note.
* **One number sequence per user**, shared by invoices and credit notes, starting again each year
  or running on as the seller chose. The database enforces it; a collision is retried with the next
  number. The format is fixed once the year has an invoice.
* **Everything is filtered by the user.** An id that belongs to somebody else is a 404, the same
  as one that does not exist.
* **A copy, not a link.** An invoice keeps the seller and the customer as they were on the day.
"""
import base64
import hashlib
from datetime import date, timedelta
from io import BytesIO
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Response, UploadFile
from PIL import Image
from sqlalchemy.exc import IntegrityError

from app.clock import now_utc, today_utc
from app.config import settings
from app.deps import DB, CurrentUser
from app.i18n import error
from app.invoicing import calc
from app.invoicing.backup import (
    MAX_UPLOAD, BackupError, build_backup, invoice_dict, read_backup, restore_backup,
)
from app.invoicing.facturx_xml import build_facturx, build_xml
from app.invoicing.pdf import DEFAULT_ACCENT, DEFAULT_COLOR, build_pdf
from app.invoicing.schemas import (
    CompanyIn, CompanyOut, CreditIn, CustomerIn, CustomerOut, InvoiceIn, InvoiceOut,
    InvoiceSummary, ProductIn, ProductOut,
)
from app.models import Invoice, InvoiceCompany, InvoiceCustomer, InvoiceLogo, InvoiceProduct, User

#: Caps for a free service: nobody needs more, and nobody can fill the database with it.
MAX_CUSTOMERS = 2000
MAX_PRODUCTS = 500
MAX_LOGO_BYTES = 2 * 1024 * 1024
LOGO_BOX = (800, 400)
NUMBER_ATTEMPTS = 5


def get_invoice_user(current_user: CurrentUser, accept_language: Annotated[Optional[str], Header()] = None) -> User:
    if settings.invoices_enabled or current_user.is_admin:
        return current_user
    raise HTTPException(404, detail=error("INVOICING_NOT_AVAILABLE", accept_language))


InvoiceUser = Annotated[User, Depends(get_invoice_user)]

router = APIRouter(prefix="/invoicing", tags=["invoicing"])


@router.get("/status")
def status(current_user: CurrentUser) -> dict:
    """Whether this user may use invoicing. Never a 404: the website asks it to decide whether to
    show the menu entry at all."""
    return {"enabled": bool(settings.invoices_enabled or current_user.is_admin)}


# ---------------------------------------------------------------------------
# Company profile and logo
# ---------------------------------------------------------------------------

COMPANY_FIELDS = (
    "name", "legal_form", "capital", "address", "zip", "city", "country", "siret", "tva_number", "rcs",
    "email", "phone", "iban", "bic", "tva_exempt", "payment_days", "late_rate", "prefix", "footer",
    "color", "accent", "number_reset", "number_digits", "number_start",
)
#: What may not change once the year has an invoice.
NUMBERING_FIELDS = ("prefix", "number_reset", "number_digits", "number_start")


def _numbering_locked(db: DB, user: User) -> bool:
    return db.query(Invoice.id).filter(Invoice.user_id == user.id, Invoice.year == today_utc().year).first() is not None


def _company(db: DB, user: User) -> Optional[InvoiceCompany]:
    return db.get(InvoiceCompany, user.id)


def _logo_bytes(db: DB, user_id: str, name: Optional[str]) -> Optional[bytes]:
    if not name:
        return None
    row = db.get(InvoiceLogo, (user_id, name))
    return row.data if row else None


def _company_out(db: DB, user: User, company: Optional[InvoiceCompany]) -> CompanyOut:
    if company is None:
        return CompanyOut(numbering_locked=_numbering_locked(db, user), last_issue_date=_last_issue_date(db, user))
    values = {f: getattr(company, f) for f in COMPANY_FIELDS}
    data = _logo_bytes(db, user.id, company.logo)
    return CompanyOut(
        **{k: v for k, v in values.items() if v is not None},
        has_logo=data is not None,
        logo_data_url=("data:image/png;base64," + base64.b64encode(data).decode()) if data else None,
        complete=bool(company.name and company.siret and company.address),
        numbering_locked=_numbering_locked(db, user),
        last_issue_date=_last_issue_date(db, user),
    )


@router.get("/company", response_model=CompanyOut)
def get_company(user: InvoiceUser, db: DB):
    return _company_out(db, user, _company(db, user))


@router.put("/company", response_model=CompanyOut)
def put_company(body: CompanyIn, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    company = _company(db, user)
    if _numbering_locked(db, user):
        # No stored row can happen after an import of invoices without company details.
        current = company or CompanyIn()
        if any(getattr(body, f) != getattr(current, f) for f in NUMBERING_FIELDS):
            raise HTTPException(409, detail=error("INVOICE_NUMBERING_LOCKED", accept_language))
    if company is None:
        company = InvoiceCompany(user_id=user.id)
        db.add(company)
    for field, value in body.model_dump().items():
        setattr(company, field, value)
    db.commit()
    return _company_out(db, user, company)


@router.put("/company/logo", response_model=CompanyOut)
async def put_logo(
    user: InvoiceUser, db: DB, file: UploadFile = File(...),
    accept_language: Optional[str] = Header(default=None),
):
    raw = await file.read(MAX_LOGO_BYTES + 1)
    if len(raw) > MAX_LOGO_BYTES:
        raise HTTPException(413, detail=error("INVOICE_LOGO_INVALID", accept_language))
    try:
        image = Image.open(BytesIO(raw))
        image.load()
        image.thumbnail(LOGO_BOX)
        image = image.convert("RGBA")
        out = BytesIO()
        image.save(out, "PNG")
    except Exception:
        raise HTTPException(422, detail=error("INVOICE_LOGO_INVALID", accept_language))
    png = out.getvalue()
    name = hashlib.sha256(png).hexdigest()[:20]
    if db.get(InvoiceLogo, (user.id, name)) is None:
        db.add(InvoiceLogo(user_id=user.id, name=name, data=png))
    company = _company(db, user)
    if company is None:
        company = InvoiceCompany(user_id=user.id)
        db.add(company)
    company.logo = name
    db.commit()
    return _company_out(db, user, company)


@router.delete("/company/logo", response_model=CompanyOut)
def delete_logo(user: InvoiceUser, db: DB):
    company = _company(db, user)
    if company is not None:
        # The file stays: an invoice that was issued with it still draws it.
        company.logo = None
        db.commit()
    return _company_out(db, user, company)


@router.get("/company/preview.pdf")
def company_preview(user: InvoiceUser, db: DB, color: Optional[str] = None, accent: Optional[str] = None):
    """A sample invoice in the seller's own colours and logo. Nothing is saved."""
    company = _company(db, user) or InvoiceCompany(user_id=user.id, prefix="FA", payment_days=30,
                                                   number_reset="yearly", number_digits=4, number_start=1)
    return _sample_pdf(db, user, _seller_snapshot(company), company, color, accent)


@router.post("/company/preview.pdf")
def company_preview_live(body: CompanyIn, user: InvoiceUser, db: DB):
    """The same sample, drawn from the form as it is being typed, before anything is stored: the
    page shows it next to the fields. The logo is the one already uploaded."""
    stored = _company(db, user)
    draft = InvoiceCompany(user_id=user.id, logo=stored.logo if stored else None, **body.model_dump())
    return _sample_pdf(db, user, _seller_snapshot(draft), draft, body.color, body.accent)


def _sample_pdf(db: DB, user: User, seller: dict, company: InvoiceCompany,
                color: Optional[str], accent: Optional[str]) -> Response:
    from app.invoicing.pdf import hex_or
    seller["color"] = hex_or(color or "", seller.get("color"))
    seller["accent"] = hex_or(accent or "", seller.get("accent"))
    today = today_utc()
    due = today + timedelta(days=company.payment_days or 30)
    exempt = bool(company.tva_exempt)
    lines = [calc.make_line("Miel de fleurs 500 g", "Lot 2026-01", "10", "pot", calc.D("7.11"), "0" if exempt else "5.5"),
             calc.make_line("Bougie en cire d'abeille", "", "3", "pièce", calc.D("10"), "0" if exempt else "20")]
    ht, tva, ttc = calc.totals(lines)
    inv = {"kind": "invoice", "number": calc.invoice_number(company.prefix or "FA", today.year, company.number_start or 1,
                                                          company.number_reset, company.number_digits or 4), "issue_date": today.isoformat(),
           "delivery_date": today.isoformat(), "due_date": due.isoformat(), "operation": "Livraison de biens",
           "payment_method": "virement bancaire", "notes": "", "seller": seller,
           "customer": {"name": "Client Exemple SARL", "address": "12 rue de la Paix", "zip": "75002",
                        "city": "Paris", "country": "France", "siret": "98765432100011", "tva_number": "",
                        "is_business": True},
           "lines": lines, "total_ht": str(ht), "total_tva": str(tva), "total_ttc": str(ttc)}
    pdf = build_pdf(inv, _logo_bytes(db, user.id, company.logo), sample=True)
    return Response(pdf, media_type="application/pdf")


def _seller_snapshot(company: InvoiceCompany) -> dict:
    seller = {f: getattr(company, f) for f in COMPANY_FIELDS}
    seller["color"] = seller["color"] or DEFAULT_COLOR
    seller["accent"] = seller["accent"] or DEFAULT_ACCENT
    seller["logo"] = company.logo
    return seller


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

def _customer_or_404(db: DB, user: User, customer_id: str, lang: Optional[str]) -> InvoiceCustomer:
    row = db.get(InvoiceCustomer, customer_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(404, detail=error("INVOICE_CUSTOMER_NOT_FOUND", lang))
    return row


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(user: InvoiceUser, db: DB):
    return db.query(InvoiceCustomer).filter(InvoiceCustomer.user_id == user.id).order_by(InvoiceCustomer.name).all()


@router.post("/customers", response_model=CustomerOut, status_code=201)
def create_customer(body: CustomerIn, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    if db.query(InvoiceCustomer).filter(InvoiceCustomer.user_id == user.id).count() >= MAX_CUSTOMERS:
        raise HTTPException(422, detail=error("INVOICE_LIMIT_REACHED", accept_language))
    row = InvoiceCustomer(user_id=user.id, **body.model_dump())
    db.add(row)
    db.commit()
    return row


@router.put("/customers/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: str, body: CustomerIn, user: InvoiceUser, db: DB,
                    accept_language: Optional[str] = Header(default=None)):
    row = _customer_or_404(db, user, customer_id, accept_language)
    for field, value in body.model_dump().items():
        setattr(row, field, value)
    db.commit()
    return row


@router.delete("/customers/{customer_id}", status_code=204)
def delete_customer(customer_id: str, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    # Invoices keep their own copy of the customer, so deleting the address-book entry is safe.
    db.delete(_customer_or_404(db, user, customer_id, accept_language))
    db.commit()


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

def _price(body_basis: str, ht: Optional[str], ttc: Optional[str], rate: str):
    """The net price, from whichever of the two was typed last."""
    if body_basis == "ttc":
        return calc.ht_from_ttc(ttc, rate)
    return calc.q4(calc.D(ht))


def _product_out(row: InvoiceProduct, exempt: bool) -> ProductOut:
    rate = "0" if exempt else row.vat_rate
    return ProductOut(id=row.id, name=row.name, description=row.description or "", unit=row.unit,
                      vat_rate=row.vat_rate, price_ht=row.price_ht,
                      price_ttc=str(calc.ttc_from_ht(row.price_ht, rate)))


def _exempt(db: DB, user: User) -> bool:
    company = _company(db, user)
    return bool(company and company.tva_exempt)


def _product_or_404(db: DB, user: User, product_id: str, lang: Optional[str]) -> InvoiceProduct:
    row = db.get(InvoiceProduct, product_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(404, detail=error("INVOICE_PRODUCT_NOT_FOUND", lang))
    return row


@router.get("/products", response_model=list[ProductOut])
def list_products(user: InvoiceUser, db: DB):
    exempt = _exempt(db, user)
    rows = db.query(InvoiceProduct).filter(InvoiceProduct.user_id == user.id).order_by(InvoiceProduct.name).all()
    return [_product_out(r, exempt) for r in rows]


def _apply_product(row: InvoiceProduct, body: ProductIn, exempt: bool) -> None:
    rate = "0" if exempt else body.vat_rate
    row.name = body.name
    row.description = body.description
    row.unit = body.unit or "pièce"
    row.vat_rate = rate
    # A seller without VAT has no gross price to type: the net one counts.
    basis = "ht" if exempt else body.price_basis
    row.price_ht = calc.price_str(_price(basis, body.price_ht, body.price_ttc, rate))


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(body: ProductIn, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    if db.query(InvoiceProduct).filter(InvoiceProduct.user_id == user.id).count() >= MAX_PRODUCTS:
        raise HTTPException(422, detail=error("INVOICE_LIMIT_REACHED", accept_language))
    exempt = _exempt(db, user)
    row = InvoiceProduct(user_id=user.id)
    _apply_product(row, body, exempt)
    db.add(row)
    db.commit()
    return _product_out(row, exempt)


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: str, body: ProductIn, user: InvoiceUser, db: DB,
                   accept_language: Optional[str] = Header(default=None)):
    row = _product_or_404(db, user, product_id, accept_language)
    exempt = _exempt(db, user)
    _apply_product(row, body, exempt)
    db.commit()
    return _product_out(row, exempt)


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: str, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    db.delete(_product_or_404(db, user, product_id, accept_language))
    db.commit()


# ---------------------------------------------------------------------------
# Invoices and credit notes
# ---------------------------------------------------------------------------

def _invoice_or_404(db: DB, user: User, invoice_id: str, lang: Optional[str]) -> Invoice:
    row = db.get(Invoice, invoice_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(404, detail=error("INVOICE_NOT_FOUND", lang))
    return row


def _summary(row: Invoice) -> InvoiceSummary:
    return InvoiceSummary(id=row.id, number=row.number, kind=row.kind, year=row.year, issue_date=row.issue_date,
                          customer_name=(row.customer or {}).get("name", ""), total_ttc=row.total_ttc,
                          ref_number=row.ref_number)


def _credits_of(db: DB, user: User, invoice: Invoice) -> list[Invoice]:
    return (db.query(Invoice).filter(Invoice.user_id == user.id, Invoice.ref_id == invoice.id)
            .order_by(Invoice.seq).all())


def _out(db: DB, user: User, row: Invoice) -> InvoiceOut:
    credits = _credits_of(db, user, row) if row.kind != "credit" else []
    left = calc.remaining(row.lines, [c.lines for c in credits]) if row.kind != "credit" else {}
    return InvoiceOut(
        id=row.id, number=row.number, kind=row.kind, year=row.year, seq=row.seq, issue_date=row.issue_date,
        delivery_date=row.delivery_date, due_date=row.due_date, operation=row.operation,
        payment_method=row.payment_method, notes=row.notes,
        seller={k: v for k, v in (row.seller or {}).items()}, customer=row.customer, lines=row.lines,
        total_ht=row.total_ht, total_tva=row.total_tva, total_ttc=row.total_ttc, ref_id=row.ref_id,
        ref_number=row.ref_number, ref_date=row.ref_date, reason=row.reason,
        creditable={str(i): str(q) for i, q in left.items()},
        credits=[_summary(c) for c in credits],
    )


def _last_issue_date(db: DB, user: User, year: Optional[int] = None) -> Optional[str]:
    query = db.query(Invoice.issue_date).filter(Invoice.user_id == user.id)
    if year is not None:
        query = query.filter(Invoice.year == year)
    return query.order_by(Invoice.issue_date.desc()).limit(1).scalar()


def _check_issue_date(db: DB, user: User, day: date, lang: Optional[str]) -> None:
    """Numbers follow the dates: nothing is dated before the last document of the same count, and
    nothing in the future -- one mistyped year would otherwise block every invoice after it."""
    if day > today_utc() + timedelta(days=1):
        raise HTTPException(422, detail=error("INVOICE_DATE_IN_FUTURE", lang))
    company = _company(db, user)
    year = None if company and company.number_reset == "continuous" else day.year
    last = _last_issue_date(db, user, year)
    if last and day.isoformat() < last:
        raise HTTPException(422, detail=error("INVOICE_DATE_TOO_EARLY", lang))


def _next_seq(db: DB, user: User, year: int, company: Optional[InvoiceCompany]) -> int:
    seqs = db.query(Invoice.seq).filter(Invoice.user_id == user.id).order_by(Invoice.seq.desc()).limit(1)
    if seqs.scalar() is None:
        # The very first invoice of the account takes the chosen start number.
        return (company.number_start if company else None) or 1
    if not (company and company.number_reset == "continuous"):
        seqs = db.query(Invoice.seq).filter(Invoice.user_id == user.id, Invoice.year == year)\
            .order_by(Invoice.seq.desc()).limit(1)
    return (seqs.scalar() or 0) + 1


def _insert_numbered(db: DB, user: User, year: int, prefix: str, make: callable) -> Invoice:
    """Gives the new row the next number. Two requests at the same moment may both compute the same
    one; the database lets only the first through and the second tries again."""
    for _ in range(NUMBER_ATTEMPTS):
        company = _company(db, user)
        seq = _next_seq(db, user, year, company)
        row = make(seq, calc.invoice_number(
            prefix, year, seq, company.number_reset if company else "yearly",
            (company.number_digits if company else None) or 4))
        db.add(row)
        try:
            db.commit()
            return row
        except IntegrityError:
            db.rollback()
    raise HTTPException(409, detail={"code": "INVOICE_NUMBER_CONFLICT", "message": "Please try again."})


@router.get("/invoices", response_model=list[InvoiceSummary])
def list_invoices(user: InvoiceUser, db: DB, year: Optional[int] = None):
    query = db.query(Invoice).filter(Invoice.user_id == user.id)
    if year is not None:
        query = query.filter(Invoice.year == year)
    return [_summary(r) for r in query.order_by(Invoice.year.desc(), Invoice.seq.desc()).all()]


@router.post("/invoices", response_model=InvoiceOut, status_code=201)
def create_invoice(body: InvoiceIn, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    company = _company(db, user)
    if company is None or not (company.name and company.siret and company.address):
        raise HTTPException(422, detail=error("INVOICE_COMPANY_INCOMPLETE", accept_language))
    exempt = bool(company.tva_exempt)
    _check_issue_date(db, user, body.issue_date, accept_language)

    lines = []
    for line in body.lines:
        rate = "0" if exempt else line.vat
        basis = "ht" if exempt else line.price_basis
        price = _price(basis, line.price_ht, line.price_ttc, rate)
        row = calc.make_line(line.name, line.desc, line.qty, line.unit, price, rate)
        if not exempt and rate == "0":
            if not body.vat_exemption.strip():
                raise HTTPException(422, detail=error("INVOICE_VAT_EXEMPTION_REQUIRED", accept_language))
            # Kept on the line, so that a credit note and a backup carry it along.
            row["exemption"] = body.vat_exemption.strip()
        lines.append(row)
    ht, tva, ttc = calc.totals(lines)

    customer = body.customer.model_dump()
    if body.save_customer:
        if db.query(InvoiceCustomer).filter(InvoiceCustomer.user_id == user.id).count() < MAX_CUSTOMERS:
            db.add(InvoiceCustomer(user_id=user.id, **customer))

    seller = _seller_snapshot(company)
    issue = body.issue_date
    due = body.due_date or (issue + timedelta(days=company.payment_days or 30))

    def make(seq: int, number: str) -> Invoice:
        return Invoice(
            user_id=user.id, year=issue.year, seq=seq, number=number, kind="invoice",
            issue_date=issue.isoformat(), delivery_date=(body.delivery_date or issue).isoformat(),
            due_date=due.isoformat(), operation=body.operation, payment_method=body.payment_method,
            notes=body.notes, seller=seller, customer=customer, lines=lines,
            total_ht=str(ht), total_tva=str(tva), total_ttc=str(ttc), created_at=now_utc())

    row = _insert_numbered(db, user, issue.year, company.prefix or "FA", make)
    return _out(db, user, row)


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: str, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    return _out(db, user, _invoice_or_404(db, user, invoice_id, accept_language))


_as_inv = invoice_dict


@router.get("/invoices/{invoice_id}/pdf")
def invoice_pdf(invoice_id: str, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    """The Factur-X PDF, made from the stored data when it is asked for -- nothing is stored."""
    row = _invoice_or_404(db, user, invoice_id, accept_language)
    inv = _as_inv(row)
    pdf = build_facturx(build_pdf(inv, _logo_bytes(db, user.id, (row.seller or {}).get("logo"))), inv)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{row.number}.pdf"'})


@router.get("/invoices/{invoice_id}/xml")
def invoice_xml(invoice_id: str, user: InvoiceUser, db: DB, accept_language: Optional[str] = Header(default=None)):
    row = _invoice_or_404(db, user, invoice_id, accept_language)
    return Response(build_xml(_as_inv(row)), media_type="application/xml",
                    headers={"Content-Disposition": f'attachment; filename="facturx_{row.number}.xml"'})


@router.post("/invoices/{invoice_id}/credit", response_model=InvoiceOut, status_code=201)
def create_credit(invoice_id: str, body: CreditIn, user: InvoiceUser, db: DB,
                  accept_language: Optional[str] = Header(default=None)):
    original = _invoice_or_404(db, user, invoice_id, accept_language)
    if original.kind == "credit":
        raise HTTPException(422, detail=error("INVOICE_CREDIT_INVALID", accept_language))
    left = calc.remaining(original.lines, [c.lines for c in _credits_of(db, user, original)])
    picks = {line.index: calc.D(line.qty) for line in body.lines}
    try:
        lines = calc.credit_lines(original.lines, left, picks)
    except calc.CreditError:
        raise HTTPException(422, detail=error("INVOICE_CREDIT_INVALID", accept_language))
    ht, tva, ttc = calc.totals(lines)
    # Without a date of its own, a credit note is never earlier than the document before it.
    day = body.issue_date or max(today_utc(), date.fromisoformat(_last_issue_date(db, user) or "1900-01-01"), date.fromisoformat(original.issue_date))
    _check_issue_date(db, user, day, accept_language)
    # Each year counts on its own, so the check above does not see an invoice of next year.
    if day.isoformat() < original.issue_date:
        raise HTTPException(422, detail=error("INVOICE_DATE_TOO_EARLY", accept_language))

    def make(seq: int, number: str) -> Invoice:
        return Invoice(
            user_id=user.id, year=day.year, seq=seq, number=number, kind="credit",
            issue_date=day.isoformat(), delivery_date=original.delivery_date, due_date=day.isoformat(),
            operation=original.operation, payment_method="", notes="", seller=original.seller,
            customer=original.customer, lines=lines, total_ht=str(ht), total_tva=str(tva), total_ttc=str(ttc),
            ref_id=original.id, ref_number=original.number, ref_date=original.issue_date,
            reason=body.reason, created_at=now_utc())

    row = _insert_numbered(db, user, day.year, "AV", make)
    return _out(db, user, row)


# ---------------------------------------------------------------------------
# Backup: everything as one ZIP, and the way back
# ---------------------------------------------------------------------------

@router.get("/backup.zip")
def backup_zip(user: InvoiceUser, db: DB, year: Optional[int] = None):
    """Every invoice and credit note as a Factur-X PDF and an XML, plus one file the import reads.
    `year` limits the invoices to one year."""
    data = build_backup(db, user, year)
    name = f"hivepulse-invoices-{year if year is not None else 'all'}.zip"
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.post("/backup/import")
async def backup_import(
    user: InvoiceUser, db: DB, file: UploadFile = File(...), overwrite_company: bool = Form(False),
    accept_language: Optional[str] = Header(default=None),
):
    """Adds what the backup has and the account does not; nothing that exists is changed. An
    invoice number that is already taken is skipped. Returns what was added and what was skipped."""
    raw = await file.read(MAX_UPLOAD + 1)
    try:
        backup = read_backup(raw)
        return restore_backup(db, user, backup, overwrite_company)
    except BackupError:
        raise HTTPException(422, detail=error("INVOICE_BACKUP_INVALID", accept_language))
