"""Request and response bodies of the invoicing endpoints."""
import re
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.invoicing import calc

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _text(max_length: int, default: Optional[str] = ""):
    return Field(default=default, max_length=max_length)


class CompanyIn(BaseModel):
    name: str = _text(200)
    legal_form: str = _text(100)
    capital: str = _text(50)
    address: str = _text(300)
    zip: str = _text(20)
    city: str = _text(100)
    country: str = _text(100, "France")
    siret: str = _text(20)
    tva_number: str = _text(30)
    rcs: str = _text(100)
    email: str = _text(200)
    phone: str = _text(50)
    iban: str = _text(40)
    bic: str = _text(20)
    tva_exempt: bool = False
    payment_days: int = Field(default=30, ge=0, le=365)
    late_rate: str = _text(200, "3 x le taux d'intérêt légal")
    prefix: str = _text(10, "FA")
    footer: str = _text(500)
    # The number format: count from 1 again each year or run on, how many digits, and the number of
    # the very first invoice (for somebody who has already issued some elsewhere).
    number_reset: Literal["yearly", "continuous"] = "yearly"
    number_digits: int = Field(default=4, ge=3, le=8)
    number_start: int = Field(default=1, ge=1, le=900000)
    color: Optional[str] = None
    accent: Optional[str] = None

    @field_validator("prefix")
    @classmethod
    def _prefix(cls, v: str) -> str:
        # Part of the invoice number: letters, digits, - and _ only.
        return "".join(c for c in v if c.isalnum() or c in "-_")[:10] or "FA"

    @field_validator("color", "accent")
    @classmethod
    def _hex(cls, v: Optional[str]) -> Optional[str]:
        return v if v and HEX.match(v) else None

    @field_validator("*", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class CompanyOut(CompanyIn):
    has_logo: bool = False
    logo_data_url: Optional[str] = None
    #: Name, address and SIRET are what an invoice cannot be issued without.
    complete: bool = False
    #: An invoice exists for this year, so the number format cannot change until the next one.
    numbering_locked: bool = False
    #: The latest date on an invoice or credit note; the next one cannot be earlier.
    last_issue_date: Optional[str] = None


class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    address: str = _text(300)
    zip: str = _text(20)
    city: str = _text(100)
    country: str = _text(100, "France")
    siret: str = _text(20)
    tva_number: str = _text(30)
    email: str = _text(200)
    is_business: bool = False

    @field_validator("*", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class CustomerOut(CustomerIn):
    id: str


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = _text(500)
    unit: str = _text(30, "pièce")
    vat_rate: str = "5.5"
    # The one that was typed last counts; the other is worked out.
    price_basis: Literal["ht", "ttc"] = "ht"
    price_ht: Optional[str] = Field(default=None, max_length=20)
    price_ttc: Optional[str] = Field(default=None, max_length=20)

    @field_validator("vat_rate")
    @classmethod
    def _rate(cls, v: str) -> str:
        rate = calc.vat_rate(v)
        if rate is None:
            raise ValueError("not a VAT rate the French e-invoicing rules accept")
        return rate

    @model_validator(mode="after")
    def _price(self):
        typed = self.price_ttc if self.price_basis == "ttc" else self.price_ht
        if not (typed or "").strip() or calc.D(typed, "-1") < 0:
            raise ValueError("a price is needed")
        return self


class ProductOut(BaseModel):
    id: str
    name: str
    description: str
    unit: str
    vat_rate: str
    price_ht: str
    price_ttc: str


class LineIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    desc: str = _text(500)
    qty: str = Field(default="1", max_length=12)
    unit: str = _text(30)
    vat: str = "5.5"
    price_basis: Literal["ht", "ttc"] = "ht"
    price_ht: Optional[str] = Field(default=None, max_length=20)
    price_ttc: Optional[str] = Field(default=None, max_length=20)

    @field_validator("vat")
    @classmethod
    def _rate(cls, v: str) -> str:
        rate = calc.vat_rate(v)
        if rate is None:
            raise ValueError("not a VAT rate the French e-invoicing rules accept")
        return rate

    @model_validator(mode="after")
    def _check(self):
        if calc.D(self.qty, "0") <= 0 or calc.D(self.qty) > 1_000_000:
            raise ValueError("the quantity must be positive")
        typed = self.price_ttc if self.price_basis == "ttc" else self.price_ht
        if not (typed or "").strip() or calc.D(typed, "-1") < 0:
            raise ValueError("a price is needed")
        return self


class InvoiceIn(BaseModel):
    customer: CustomerIn
    save_customer: bool = False
    issue_date: date
    delivery_date: Optional[date] = None
    due_date: Optional[date] = None
    operation: str = _text(100, "Livraison de biens")
    payment_method: str = _text(60)
    notes: str = _text(2000)
    # Why no VAT is charged on the 0 % lines. Required when there is one and the seller is not
    # exempt altogether (that case has its own legal sentence).
    vat_exemption: str = _text(200)
    lines: list[LineIn] = Field(min_length=1, max_length=100)


class CreditLineIn(BaseModel):
    index: int = Field(ge=0)
    qty: str = Field(max_length=12)


class CreditIn(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)
    issue_date: Optional[date] = None
    lines: list[CreditLineIn] = Field(min_length=1, max_length=100)


class InvoiceSummary(BaseModel):
    id: str
    number: str
    kind: str
    year: int
    issue_date: str
    customer_name: str
    total_ttc: str
    ref_number: Optional[str] = None


class InvoiceOut(BaseModel):
    id: str
    number: str
    kind: str
    year: int
    seq: int
    issue_date: str
    delivery_date: Optional[str]
    due_date: Optional[str]
    operation: Optional[str]
    payment_method: Optional[str]
    notes: Optional[str]
    seller: dict
    customer: dict
    lines: list[dict]
    total_ht: str
    total_tva: str
    total_ttc: str
    ref_id: Optional[str] = None
    ref_number: Optional[str] = None
    ref_date: Optional[str] = None
    reason: Optional[str] = None
    #: Per line of an invoice: what may still be credited (index as text -> quantity).
    creditable: dict[str, str] = {}
    #: Credit notes made for this invoice.
    credits: list[InvoiceSummary] = []
