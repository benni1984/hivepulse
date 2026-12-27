"""A backup of everything a seller has in the invoicing module, as one ZIP, and the way back.

The ZIP holds, for people: every invoice and credit note as its Factur-X PDF and its XML. And for
the way back: one JSON file with everything the module stores (company, logos, customers,
products, invoices and credit notes). Reading a backup **adds what is missing and changes
nothing that exists**: an invoice number that is already there is skipped, the company details are
only taken when there are none yet (or when the caller says so).

The file is untrusted input, even though HivePulse made it: it may come from another account, from
an old version or from somebody's hands. So nothing in it is believed:

* ids are never taken over (they could be another user's); every row gets a new one,
* the user is always the caller,
* every field is checked for type and length, dates must be dates, lines must be lines,
* the totals are worked out again from the lines and must match, so a file cannot carry an
  invoice that does not add up,
* logos are decoded and re-drawn as images, never stored as they came,
* only the JSON file of the ZIP is read, and only up to a size limit.
"""
import base64
import hashlib
import json
import uuid
import zipfile
from datetime import date
from decimal import Decimal, InvalidOperation
from io import BytesIO
from typing import Any, Optional

from PIL import Image
from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy.exc import IntegrityError

from app.clock import now_utc, today_utc
from app.invoicing import calc
from app.invoicing.facturx_xml import build_facturx, build_xml
from app.invoicing.pdf import build_pdf
from app.invoicing.schemas import CompanyIn, CustomerIn
from app.models import Invoice, InvoiceCompany, InvoiceCustomer, InvoiceLogo, InvoiceProduct, User

FORMAT = "hivepulse-invoices"
VERSION = 1
JSON_NAME = "hivepulse-invoices.json"

MAX_UPLOAD = 50 * 1024 * 1024        # the ZIP as uploaded
MAX_JSON = 40 * 1024 * 1024          # the JSON once unpacked
MAX_INVOICES = 20000
MAX_LOGOS = 50
MAX_LOGO_BYTES = 2 * 1024 * 1024
LOGO_BOX = (800, 400)
MAX_CUSTOMERS = 2000
MAX_PRODUCTS = 500

COMPANY_FIELDS = (
    "name", "legal_form", "capital", "address", "zip", "city", "country", "siret", "tva_number", "rcs",
    "email", "phone", "iban", "bic", "tva_exempt", "payment_days", "late_rate", "prefix", "footer",
    "color", "accent", "number_reset", "number_digits", "number_start",
)


class BackupError(Exception):
    """The file is not a backup this version can read."""


# ---------------------------------------------------------------------------
# Making a backup
# ---------------------------------------------------------------------------

def invoice_dict(row: Invoice) -> dict:
    """An invoice the way the PDF and the XML builders want it."""
    return {
        "kind": row.kind, "number": row.number, "issue_date": row.issue_date, "delivery_date": row.delivery_date,
        "due_date": row.due_date, "operation": row.operation, "payment_method": row.payment_method,
        "notes": row.notes, "seller": row.seller, "customer": row.customer, "lines": row.lines,
        "total_ht": row.total_ht, "total_tva": row.total_tva, "total_ttc": row.total_ttc,
        "ref_number": row.ref_number, "ref_date": row.ref_date, "reason": row.reason,
    }


def _logo_bytes(db, user_id: str, name: Optional[str]) -> Optional[bytes]:
    if not name:
        return None
    row = db.get(InvoiceLogo, (user_id, name))
    return row.data if row else None


def build_backup(db, user: User, year: Optional[int] = None) -> bytes:
    """The ZIP. `year` limits the invoices (and their files); company, customers and products are
    always complete, they are small and a restored invoice needs them."""
    query = db.query(Invoice).filter(Invoice.user_id == user.id)
    if year is not None:
        query = query.filter(Invoice.year == year)
    invoices = query.order_by(Invoice.year, Invoice.seq).all()

    company = db.get(InvoiceCompany, user.id)
    customers = db.query(InvoiceCustomer).filter(InvoiceCustomer.user_id == user.id).order_by(InvoiceCustomer.name).all()
    products = db.query(InvoiceProduct).filter(InvoiceProduct.user_id == user.id).order_by(InvoiceProduct.name).all()

    logo_names = {(i.seller or {}).get("logo") for i in invoices} | {company.logo if company else None}
    logos = {}
    for name in sorted(n for n in logo_names if n):
        data = _logo_bytes(db, user.id, name)
        if data:
            logos[name] = base64.b64encode(data).decode()

    payload: dict[str, Any] = {
        "format": FORMAT, "version": VERSION, "created": now_utc().isoformat(),
        "company": {f: getattr(company, f) for f in COMPANY_FIELDS} | {"logo": company.logo} if company else None,
        "logos": logos,
        "customers": [{k: getattr(c, k) for k in ("name", "address", "zip", "city", "country", "siret",
                                                   "tva_number", "email", "is_business")} for c in customers],
        "products": [{k: getattr(p, k) for k in ("name", "description", "unit", "price_ht", "vat_rate")}
                     for p in products],
        "invoices": [{
            "id": i.id, "year": i.year, "seq": i.seq, "number": i.number, "kind": i.kind,
            "issue_date": i.issue_date, "delivery_date": i.delivery_date, "due_date": i.due_date,
            "operation": i.operation, "payment_method": i.payment_method, "notes": i.notes,
            "seller": i.seller, "customer": i.customer, "lines": i.lines,
            "total_ht": i.total_ht, "total_tva": i.total_tva, "total_ttc": i.total_ttc,
            "ref_id": i.ref_id, "ref_number": i.ref_number, "ref_date": i.ref_date, "reason": i.reason,
            "created_at": i.created_at.isoformat() if i.created_at else None,
        } for i in invoices],
    }

    out = BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(JSON_NAME, json.dumps(payload, ensure_ascii=False, indent=1))
        for row in invoices:
            inv = invoice_dict(row)
            try:
                pdf = build_facturx(build_pdf(inv, _logo_bytes(db, user.id, (row.seller or {}).get("logo"))), inv)
                z.writestr(f"invoices/{row.number}.pdf", pdf)
                z.writestr(f"invoices/{row.number}_facturx.xml", build_xml(inv))
            except Exception:
                # One file that cannot be drawn must not stop the whole backup: the data is in the
                # JSON, and the invoice can still be opened and downloaded from the page.
                continue
    return out.getvalue()


# ---------------------------------------------------------------------------
# Reading one
# ---------------------------------------------------------------------------

def _flat(v: Any) -> dict[str, Any]:
    """A seller or customer copy: a small dict of text, flags and nothing nested."""
    if not isinstance(v, dict) or len(v) > 40:
        raise ValueError("not a small dict")
    out = {}
    for key, val in v.items():
        if not isinstance(key, str) or len(key) > 40:
            raise ValueError("bad key")
        if val is not None and not isinstance(val, (str, bool, int)):
            raise ValueError("nested value")
        if isinstance(val, str) and len(val) > 500:
            raise ValueError("value too long")
        out[key] = val
    return out


def _num(v: Any) -> Decimal:
    """A number written as text, strictly. `calc.D` is forgiving (text that is not a number becomes
    0), which is right for a form and wrong for a file: a quantity of "lots" must be refused, not
    turned into an empty line."""
    if not isinstance(v, str) or len(v) > 30:
        raise ValueError("number")
    n = Decimal(v.replace(",", ".").strip())
    if not n.is_finite() or abs(n) >= Decimal("1e12"):
        raise ValueError("number out of range")
    return n


def _day(v: Optional[str]) -> Optional[str]:
    if v in (None, ""):
        return None
    date.fromisoformat(v)
    return v


class _InvoiceIn(BaseModel):
    id: Optional[str] = Field(default=None, max_length=64)
    year: int = Field(ge=2000, le=2100)
    seq: int = Field(ge=1, le=999999)
    number: str = Field(min_length=1, max_length=40)
    kind: str
    issue_date: str
    delivery_date: Optional[str] = None
    due_date: Optional[str] = None
    operation: Optional[str] = Field(default=None, max_length=100)
    payment_method: Optional[str] = Field(default=None, max_length=60)
    notes: Optional[str] = Field(default=None, max_length=5000)
    seller: dict
    customer: dict
    lines: list[dict] = Field(min_length=1, max_length=100)
    total_ht: str = Field(max_length=20)
    total_tva: str = Field(max_length=20)
    total_ttc: str = Field(max_length=20)
    ref_id: Optional[str] = Field(default=None, max_length=64)
    ref_number: Optional[str] = Field(default=None, max_length=40)
    ref_date: Optional[str] = None
    reason: Optional[str] = Field(default=None, max_length=5000)

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        if v not in ("invoice", "credit"):
            raise ValueError("kind")
        return v

    @field_validator("issue_date")
    @classmethod
    def _issue(cls, v: str) -> str:
        date.fromisoformat(v)
        return v

    @field_validator("delivery_date", "due_date", "ref_date")
    @classmethod
    def _opt_day(cls, v):
        return _day(v)

    @field_validator("seller", "customer")
    @classmethod
    def _copy(cls, v):
        return _flat(v)

    @field_validator("lines")
    @classmethod
    def _lines(cls, v: list[dict]) -> list[dict]:
        clean = []
        for line in v:
            row = {}
            for key in ("name", "desc", "qty", "unit", "price", "vat", "total"):
                val = line.get(key, "")
                if not isinstance(val, str) or len(val) > 500:
                    raise ValueError("line")
                row[key] = val
            why = line.get("exemption")
            if why is not None:
                if not isinstance(why, str) or len(why) > 200:
                    raise ValueError("line")
                row["exemption"] = why
            idx = line.get("ref_idx")
            if idx is not None:
                if not isinstance(idx, int) or isinstance(idx, bool) or not 0 <= idx < 100:
                    raise ValueError("line")
                row["ref_idx"] = idx
            for key in ("qty", "price", "vat", "total"):
                _num(row[key])
            if calc.vat_rate(row["vat"]) is None:
                raise ValueError("unknown VAT rate")
            clean.append(row)
        return clean


class _Backup(BaseModel):
    format: str
    version: int
    company: Optional[dict] = None
    logos: dict[str, str] = Field(default_factory=dict)
    customers: list[dict] = Field(default_factory=list, max_length=MAX_CUSTOMERS)
    products: list[dict] = Field(default_factory=list, max_length=MAX_PRODUCTS)
    invoices: list[dict] = Field(default_factory=list, max_length=MAX_INVOICES)


def read_backup(raw: bytes) -> dict:
    """The parsed JSON of a backup ZIP, or `BackupError`. Nothing is stored yet."""
    if len(raw) > MAX_UPLOAD:
        raise BackupError("too big")
    try:
        with zipfile.ZipFile(BytesIO(raw)) as z:
            info = z.getinfo(JSON_NAME)
            if info.file_size > MAX_JSON:
                raise BackupError("unpacked JSON too big")
            with z.open(info) as f:
                data = f.read(MAX_JSON + 1)
        if len(data) > MAX_JSON:
            raise BackupError("unpacked JSON too big")
        parsed = json.loads(data.decode("utf-8"))
        backup = _Backup.model_validate(parsed)
    except BackupError:
        raise
    except (zipfile.BadZipFile, KeyError, ValueError, UnicodeDecodeError, ValidationError, RuntimeError, OSError):
        raise BackupError("not a backup")
    if backup.format != FORMAT or backup.version != VERSION:
        raise BackupError("unknown format")
    return backup.model_dump()


def _png(data_b64: str) -> bytes:
    raw = base64.b64decode(data_b64, validate=True)
    if len(raw) > MAX_LOGO_BYTES:
        raise ValueError("logo too big")
    image = Image.open(BytesIO(raw))
    image.load()
    image.thumbnail(LOGO_BOX)
    out = BytesIO()
    image.convert("RGBA").save(out, "PNG")
    return out.getvalue()


def restore_backup(db, user: User, backup: dict, overwrite_company: bool = False) -> dict:
    """Adds what the backup has and the account does not. Returns what happened, as counts."""
    try:
        return _restore(db, user, backup, overwrite_company)
    except BackupError:
        db.rollback()
        raise
    except (ValidationError, ValueError, InvalidOperation, TypeError, OSError, Image.DecompressionBombError,
            IntegrityError):
        db.rollback()
        raise BackupError("invalid content")


def _restore(db, user: User, backup: dict, overwrite_company: bool) -> dict:
    invoices = [_InvoiceIn.model_validate(i) for i in backup["invoices"]]
    for inv in invoices:
        ht, tva, ttc = calc.totals(inv.lines)
        if (ht, tva, ttc) != (_num(inv.total_ht), _num(inv.total_tva), _num(inv.total_ttc)):
            raise BackupError("totals do not match the lines")

    if len(backup["logos"]) > MAX_LOGOS:
        raise BackupError("too many logos")
    # Old logo name -> the name it is stored under here (a hash of the re-drawn image).
    logo_map: dict[str, str] = {}
    for old, b64 in backup["logos"].items():
        png = _png(b64)
        name = hashlib.sha256(png).hexdigest()[:20]
        if db.get(InvoiceLogo, (user.id, name)) is None:
            db.add(InvoiceLogo(user_id=user.id, name=name, data=png))
        logo_map[old] = name

    result = {"invoices": 0, "skipped": 0, "customers": 0, "products": 0, "company": False}

    # Company: only when there is none, or when asked.
    existing_company = db.get(InvoiceCompany, user.id)
    if backup["company"] is not None and (existing_company is None or overwrite_company):
        data = CompanyIn.model_validate({k: v for k, v in backup["company"].items() if k in COMPANY_FIELDS}).model_dump()
        logo = logo_map.get(backup["company"].get("logo") or "")
        if existing_company is None:
            existing_company = InvoiceCompany(user_id=user.id)
            db.add(existing_company)
        this_year = db.query(Invoice.id).filter(Invoice.user_id == user.id, Invoice.year == today_utc().year)
        if this_year.first() is not None:
            # The year has started: the number format stays as it is.
            for key in ("prefix", "number_reset", "number_digits", "number_start"):
                data.pop(key)
        for key, value in data.items():
            setattr(existing_company, key, value)
        existing_company.logo = logo
        result["company"] = True

    have_customers = {(c.name, c.zip or "", c.address or "") for c in
                      db.query(InvoiceCustomer).filter(InvoiceCustomer.user_id == user.id)}
    count = len(have_customers)
    for raw in backup["customers"]:
        c = CustomerIn.model_validate(raw)
        key = (c.name, c.zip or "", c.address or "")
        if key in have_customers:
            continue
        if count >= MAX_CUSTOMERS:
            raise BackupError("too many customers")
        db.add(InvoiceCustomer(user_id=user.id, **c.model_dump()))
        have_customers.add(key)
        count += 1
        result["customers"] += 1

    have_products = {(p.name, p.price_ht) for p in db.query(InvoiceProduct).filter(InvoiceProduct.user_id == user.id)}
    count = len(have_products)
    for raw in backup["products"]:
        name = str(raw.get("name", "")).strip()[:200]
        price = calc.price_str(calc.q4(calc.D(str(raw.get("price_ht", "")))))
        rate = calc.vat_rate(raw.get("vat_rate", "5.5"))
        if not name or rate is None:
            raise BackupError("bad product")
        if (name, price) in have_products:
            continue
        if count >= MAX_PRODUCTS:
            raise BackupError("too many products")
        db.add(InvoiceProduct(user_id=user.id, name=name, description=str(raw.get("description") or "")[:500],
                              unit=(str(raw.get("unit") or "pièce"))[:30], price_ht=price, vat_rate=rate))
        have_products.add((name, price))
        count += 1
        result["products"] += 1

    taken = {(y, s): i for i, y, s in db.query(Invoice.id, Invoice.year, Invoice.seq).filter(Invoice.user_id == user.id)}
    id_map: dict[str, str] = {}
    # Invoices before credit notes, so that a credit note finds what it corrects.
    for inv in sorted(invoices, key=lambda i: (i.kind == "credit", i.year, i.seq)):
        seller = dict(inv.seller)
        if seller.get("logo"):
            seller["logo"] = logo_map.get(seller["logo"])
        if (inv.year, inv.seq) in taken:
            if inv.id:
                id_map[inv.id] = taken[(inv.year, inv.seq)]
            result["skipped"] += 1
            continue
        new_id = str(uuid.uuid4())
        db.add(Invoice(
            id=new_id, user_id=user.id, year=inv.year, seq=inv.seq, number=inv.number, kind=inv.kind,
            issue_date=inv.issue_date, delivery_date=inv.delivery_date, due_date=inv.due_date,
            operation=inv.operation, payment_method=inv.payment_method, notes=inv.notes,
            seller=seller, customer=inv.customer, lines=inv.lines,
            total_ht=inv.total_ht, total_tva=inv.total_tva, total_ttc=inv.total_ttc,
            ref_id=id_map.get(inv.ref_id or "") if inv.kind == "credit" else None,
            ref_number=inv.ref_number, ref_date=inv.ref_date, reason=inv.reason,
        ))
        taken[(inv.year, inv.seq)] = new_id
        if inv.id:
            id_map[inv.id] = new_id
        result["invoices"] += 1

    db.commit()
    return result
