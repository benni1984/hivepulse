"""The arithmetic of an invoice, as small functions that can be tested one by one.

Rules, from the standalone tool and kept exactly:

* A unit price is stored net (HT) with up to four decimals; the gross price (TTC) is derived.
* A line total is rounded to two decimals; VAT is worked out **per rate on the sum** of the
  lines at that rate, then rounded -- not per line, which would drift by a cent here and there.
* Money is `Decimal` everywhere and text in the database. Never a float.
* A credit note repeats lines of the invoice with a negative quantity and may never take back
  more than what is left of it.
"""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

#: Every rate the French e-invoicing rules accept (BR-FR-16: mainland, Corsica, overseas and the
#: earlier ones a credit or a late invoice may still need). A file with any other rate is rejected by
#: the platform, and an issued invoice cannot be changed, so it is refused before it is issued.
VAT_RATES = ("20", "10", "5.5", "2.1", "0", "8.5", "13", "19.6", "7", "20.6", "1.05", "0.9", "1.75",
             "9.2", "9.6")


def vat_rate(v) -> str | None:
    """A VAT rate as the seller typed it, in one spelling ("5,50" -> "5.5"); `None` for anything
    that is not one of `VAT_RATES`."""
    try:
        d = Decimal(str(v).replace(",", ".").strip())
    except (InvalidOperation, ValueError):
        return None
    if not d.is_finite():
        return None
    return next((r for r in VAT_RATES if Decimal(r) == d), None)


def invoice_number(prefix: str, year: int, seq: int, reset: str, digits: int) -> str:
    """`FA-2026-0001` when the count starts again each year, `FA-0001` when it runs on."""
    middle = "" if reset == "continuous" else f"{year}-"
    return f"{prefix}-{middle}{seq:0{digits}d}"


def D(v, default: str = "0") -> Decimal:
    try:
        return Decimal(str(v).replace(",", ".").strip() or default)
    except (InvalidOperation, ValueError):
        return Decimal(default)


def q2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), ROUND_HALF_UP)


def q4(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.0001"), ROUND_HALF_UP)


def price_str(x) -> str:
    """A price as text with at least two and at most four decimals (7.11, 7.109, 7.1095)."""
    s = f"{q4(D(x)):f}".rstrip("0")
    whole, _, dec = s.partition(".")
    return f"{whole}.{dec.ljust(2, '0')}"


def ht_from_ttc(ttc, rate) -> Decimal:
    return q4(D(ttc) / (1 + D(rate) / 100))


def ttc_from_ht(ht, rate) -> Decimal:
    return q2(D(ht) * (1 + D(rate) / 100))


def make_line(name: str, desc: str, qty, unit: str, price_ht: Decimal, vat: str) -> dict:
    qty = D(qty, "1")
    price = q4(price_ht)
    return {"name": name.strip(), "desc": (desc or "").strip(), "qty": str(qty), "unit": (unit or "").strip(),
            "price": price_str(price), "vat": str(D(vat)), "total": str(q2(qty * price))}


def totals(lines: list[dict]) -> tuple[Decimal, Decimal, Decimal]:
    """(HT, TVA, TTC). VAT per rate on the sum of that rate's lines."""
    by_rate: dict[str, Decimal] = {}
    for line in lines:
        by_rate[line["vat"]] = by_rate.get(line["vat"], Decimal("0")) + D(line["total"])
    ht = sum(by_rate.values(), Decimal("0"))
    tva = sum((q2(base * D(rate) / 100) for rate, base in by_rate.items()), Decimal("0"))
    return q2(ht), q2(tva), q2(ht + tva)


def remaining(original: list[dict], credits: list[list[dict]]) -> dict[int, Decimal]:
    """What may still be credited per line of the invoice (index -> quantity)."""
    left = {i: D(line["qty"]) for i, line in enumerate(original)}
    for credit_lines in credits:
        for line in credit_lines:
            idx = line.get("ref_idx")
            if idx is not None:
                left[idx] = left.get(idx, Decimal("0")) + D(line["qty"])  # the quantity is negative
    return left


class CreditError(ValueError):
    """What a credit note asked for cannot be done: `code` says which part."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def credit_lines(original: list[dict], left: dict[int, Decimal], picks: dict[int, Decimal]) -> list[dict]:
    """The lines of a credit note for `picks` (line index -> quantity to take back)."""
    out = []
    for idx, qty in sorted(picks.items()):
        if qty <= 0:
            continue
        if idx not in left:
            raise CreditError("unknown_line")
        if qty > left[idx]:
            raise CreditError("too_much")
        line = original[idx]
        out.append({**line, "qty": str(-qty), "total": str(-q2(qty * D(line["price"]))), "ref_idx": idx})
    if not out:
        raise CreditError("nothing_selected")
    return out
