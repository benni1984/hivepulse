"""Invoicing: French invoices and credit notes as Factur-X PDFs.

The rules the module stands on, one test each: it is behind a switch, every row is its owner's
alone, invoices are never changed, numbers are unbroken per user and year, and a credit note can
never take back more than there is.
"""
import io
import xml.etree.ElementTree as ET
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.invoicing import calc
from app.models import Invoice, User

API = "/api/v1/invoicing"

COMPANY = {
    "name": "Rucher de Test", "legal_form": "EI", "address": "1 chemin des Abeilles", "zip": "74000",
    "city": "Annecy", "country": "France", "siret": "12345678900012", "tva_number": "",
    "email": "rucher@example.com", "iban": "FR7630006000011234567890189", "bic": "AGRIFRPP",
}

CUSTOMER = {"name": "Épicerie Fine SARL", "address": "12 rue de la Paix", "zip": "75002", "city": "Paris",
            "country": "France", "siret": "98765432100011", "is_business": True}


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(settings, "invoices_enabled", True)


@pytest.fixture
def seller(on, auth_client):
    assert auth_client.put(f"{API}/company", json=COMPANY).status_code == 200
    return auth_client


def line(name="Miel de fleurs 500 g", qty="10", price="7.11", vat="5.5", **extra):
    return {"name": name, "qty": qty, "unit": "pot", "vat": vat, "price_ht": price, **extra}


def make_invoice(client, lines=None, issue="2026-03-15", **extra):
    body = {"customer": CUSTOMER, "issue_date": issue, "lines": lines or [line()], **extra}
    return client.post(f"{API}/invoices", json=body)


# ---------------------------------------------------------------------------
# The switch
# ---------------------------------------------------------------------------

def test_it_is_off_for_everybody_but_an_admin(auth_client, monkeypatch):
    monkeypatch.setattr(settings, "invoices_enabled", False)
    assert auth_client.get(f"{API}/status").json() == {"enabled": False}
    r = auth_client.get(f"{API}/invoices")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "INVOICING_NOT_AVAILABLE"
    assert auth_client.post(f"{API}/invoices", json={}).status_code == 404


def test_it_is_on_by_default_for_the_closed_test():
    assert settings.invoices_enabled is True


def test_an_admin_can_use_it_while_it_is_off(admin_client, monkeypatch):
    monkeypatch.setattr(settings, "invoices_enabled", False)
    assert admin_client.get(f"{API}/status").json() == {"enabled": True}
    assert admin_client.get(f"{API}/invoices").status_code == 200


def test_switched_on_it_is_open_to_everybody(on, auth_client):
    assert auth_client.get(f"{API}/status").json() == {"enabled": True}
    assert auth_client.get(f"{API}/invoices").json() == []


def test_the_status_needs_a_login(client):
    assert client.get(f"{API}/status").status_code == 401


# ---------------------------------------------------------------------------
# Arithmetic
# ---------------------------------------------------------------------------

def test_prices_keep_up_to_four_decimals_and_at_least_two():
    assert calc.price_str("7.11") == "7.11"
    assert calc.price_str("7.1") == "7.10"
    assert calc.price_str("7.1095") == "7.1095"
    assert calc.price_str("7.10951") == "7.1095"
    assert calc.price_str("7,5") == "7.50"


def test_net_and_gross_are_derived_from_each_other():
    assert calc.ht_from_ttc("7.50", "5.5") == Decimal("7.1090")
    assert calc.ttc_from_ht("7.109", "5.5") == Decimal("7.50")
    assert calc.ttc_from_ht("10", "0") == Decimal("10.00")


def test_vat_is_worked_out_per_rate_on_the_sum_and_not_per_line():
    # Three lines of 0.10 at 5.5 %: per line each VAT is 0.0055 -> 0.01 (0.03 together),
    # on the sum 0.30 * 5.5 % = 0.0165 -> 0.02. The sum is the rule.
    lines = [calc.make_line("a", "", "1", "pièce", Decimal("0.10"), "5.5") for _ in range(3)]
    ht, tva, ttc = calc.totals(lines)
    assert (ht, tva, ttc) == (Decimal("0.30"), Decimal("0.02"), Decimal("0.32"))


def test_a_line_total_is_rounded_to_cents():
    assert calc.make_line("a", "", "3", "", Decimal("7.1095"), "5.5")["total"] == "21.33"


# ---------------------------------------------------------------------------
# Company profile and logo
# ---------------------------------------------------------------------------

def test_company_round_trip_and_defaults(on, auth_client):
    assert auth_client.get(f"{API}/company").json()["complete"] is False
    r = auth_client.put(f"{API}/company", json={**COMPANY, "prefix": "FA 7!", "color": "not-a-colour", "accent": "#abcdef"})
    body = r.json()
    assert body["complete"] is True
    assert body["prefix"] == "FA7"          # letters, digits, - and _ only
    assert body["color"] is None             # an invalid colour is dropped, the default is used
    assert body["accent"] == "#abcdef"
    assert auth_client.get(f"{API}/company").json()["name"] == "Rucher de Test"


def png(size=(1200, 600)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size, (20, 83, 45)).save(buf, "PNG")
    return buf.getvalue()


def test_a_logo_is_resized_and_kept(seller):
    r = seller.put(f"{API}/company/logo", files={"file": ("logo.png", png(), "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert body["has_logo"] is True and body["logo_data_url"].startswith("data:image/png;base64,")
    from PIL import Image
    import base64
    data = base64.b64decode(body["logo_data_url"].split(",", 1)[1])
    assert Image.open(io.BytesIO(data)).size == (800, 400)   # at most 800 x 400, proportions kept
    assert seller.delete(f"{API}/company/logo").json()["has_logo"] is False


def test_something_that_is_not_an_image_is_refused_as_a_logo(seller):
    r = seller.put(f"{API}/company/logo", files={"file": ("logo.png", b"nope", "image/png")})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "INVOICE_LOGO_INVALID"


def test_the_preview_is_a_pdf_with_the_colours_from_the_form(seller):
    r = seller.get(f"{API}/company/preview.pdf?color=%23ff0000&accent=%2300ff00")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_the_live_preview_draws_the_form_before_it_is_saved(seller):
    # Unsaved values go in, nothing is stored: the stored company stays as it was.
    before = seller.get(f"{API}/company").json()["name"]
    r = seller.post(f"{API}/company/preview.pdf", json={"name": "Nur ein Entwurf SARL", "color": "#ff0000"})
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert seller.get(f"{API}/company").json()["name"] == before


def test_the_live_preview_needs_the_switch_like_everything_else(auth_client, monkeypatch):
    monkeypatch.setattr(settings, "invoices_enabled", False)
    r = auth_client.post(f"{API}/company/preview.pdf", json={"name": "x"})
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# Products and customers
# ---------------------------------------------------------------------------

def test_a_product_is_stored_net_and_shows_its_gross_price(seller):
    r = seller.post(f"{API}/products", json={"name": "Miel", "unit": "pot", "vat_rate": "5.5",
                                             "price_basis": "ttc", "price_ttc": "7.50"})
    assert r.status_code == 201
    body = r.json()
    assert body["price_ht"] == "7.109"
    assert body["price_ttc"] == "7.50"
    assert seller.get(f"{API}/products").json()[0]["id"] == body["id"]


def test_a_seller_without_vat_always_has_rate_zero(on, auth_client):
    auth_client.put(f"{API}/company", json={**COMPANY, "tva_exempt": True})
    r = auth_client.post(f"{API}/products", json={"name": "Miel", "vat_rate": "20", "price_ht": "10"})
    assert r.json()["vat_rate"] == "0"
    assert r.json()["price_ttc"] == "10.00"


def test_a_product_without_a_price_is_refused(seller):
    assert seller.post(f"{API}/products", json={"name": "Miel", "vat_rate": "5.5"}).status_code == 422
    assert seller.post(f"{API}/products", json={"name": "Miel", "vat_rate": "19", "price_ht": "1"}).status_code == 422


def test_customers_can_be_made_changed_and_removed(seller):
    created = seller.post(f"{API}/customers", json=CUSTOMER).json()
    assert seller.put(f"{API}/customers/{created['id']}", json={**CUSTOMER, "city": "Lyon"}).json()["city"] == "Lyon"
    assert seller.delete(f"{API}/customers/{created['id']}").status_code == 204
    assert seller.get(f"{API}/customers").json() == []


# ---------------------------------------------------------------------------
# Invoices
# ---------------------------------------------------------------------------

def test_an_invoice_needs_the_company_details_first(on, auth_client):
    r = make_invoice(auth_client)
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "INVOICE_COMPANY_INCOMPLETE"


def test_an_invoice_is_made_with_totals_and_a_number(seller):
    r = make_invoice(seller, lines=[line(), line("Bougie", "3", "10.00", "20")])
    assert r.status_code == 201
    inv = r.json()
    assert inv["number"] == "FA-2026-0001" and inv["kind"] == "invoice"
    # 10 x 7.11 = 71.10 @5.5 -> 3.91 (3.9105) ; 3 x 10 = 30.00 @20 -> 6.00
    assert (inv["total_ht"], inv["total_tva"], inv["total_ttc"]) == ("101.10", "9.91", "111.01")
    assert inv["due_date"] == "2026-04-14"                   # 30 days after the issue date
    assert inv["seller"]["name"] == "Rucher de Test" and inv["customer"]["name"] == CUSTOMER["name"]


def test_a_gross_price_on_a_line_is_turned_into_a_net_one(seller):
    inv = make_invoice(seller, lines=[{"name": "Miel", "qty": "1", "vat": "5.5", "price_basis": "ttc",
                                       "price_ttc": "7.50"}]).json()
    assert inv["lines"][0]["price"] == "7.109"
    assert inv["total_ttc"] == "7.50"


def test_a_seller_without_vat_charges_none(on, auth_client):
    auth_client.put(f"{API}/company", json={**COMPANY, "tva_exempt": True})
    inv = make_invoice(auth_client, lines=[line(vat="20")]).json()
    assert inv["total_tva"] == "0.00" and inv["lines"][0]["vat"] == "0"


def test_numbers_are_unbroken_per_year_and_shared_with_credit_notes(seller):
    assert make_invoice(seller).json()["number"] == "FA-2026-0001"
    second = make_invoice(seller).json()
    assert second["number"] == "FA-2026-0002"
    credit = seller.post(f"{API}/invoices/{second['id']}/credit",
                         json={"reason": "retour", "issue_date": "2026-03-15",
                               "lines": [{"index": 0, "qty": "1"}]}).json()
    assert credit["number"] == "AV-2026-0003"
    assert make_invoice(seller).json()["number"] == "FA-2026-0004"
    assert make_invoice(seller, issue="2025-01-05").json()["number"] == "FA-2025-0001"


def test_the_database_itself_refuses_a_number_taken_twice(seller, db_session):
    inv = make_invoice(seller).json()
    first = db_session.get(Invoice, inv["id"])
    db_session.add(Invoice(user_id=first.user_id, year=first.year, seq=first.seq, number="X", kind="invoice",
                           issue_date="2026-01-01", seller={}, customer={}, lines=[],
                           total_ht="0", total_tva="0", total_ttc="0"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_an_invoice_cannot_be_changed_or_deleted(seller):
    inv = make_invoice(seller).json()
    url = f"{API}/invoices/{inv['id']}"
    assert seller.put(url, json={}).status_code == 405
    assert seller.patch(url, json={}).status_code == 405
    assert seller.delete(url).status_code == 405
    assert seller.get(url).json()["number"] == inv["number"]


def test_an_invoice_keeps_the_seller_and_customer_of_the_day(seller):
    saved = make_invoice(seller, save_customer=True).json()
    seller.put(f"{API}/company", json={**COMPANY, "name": "Autre Nom", "city": "Lyon"})
    customer_id = seller.get(f"{API}/customers").json()[0]["id"]
    seller.put(f"{API}/customers/{customer_id}", json={**CUSTOMER, "name": "Renamed"})
    again = seller.get(f"{API}/invoices/{saved['id']}").json()
    assert again["seller"]["name"] == "Rucher de Test"
    assert again["customer"]["name"] == CUSTOMER["name"]


def test_the_list_is_newest_first_and_can_be_filtered_by_year(seller):
    make_invoice(seller, issue="2025-03-15")
    make_invoice(seller, issue="2026-02-01")
    assert [i["number"] for i in seller.get(f"{API}/invoices").json()] == ["FA-2026-0001", "FA-2025-0001"]
    assert [i["number"] for i in seller.get(f"{API}/invoices?year=2025").json()] == ["FA-2025-0001"]


@pytest.mark.parametrize("bad", [
    {"lines": []},
    {"lines": [line(qty="0")]},
    {"lines": [line(qty="-2")]},
    {"lines": [line(vat="19")]},
    {"lines": [line(price="")]},
    {"customer": {**CUSTOMER, "name": ""}},
])
def test_an_invoice_with_nonsense_is_refused(seller, bad):
    body = {"customer": CUSTOMER, "issue_date": "2026-03-15", "lines": [line()], **bad}
    assert seller.post(f"{API}/invoices", json=body).status_code == 422


# ---------------------------------------------------------------------------
# Credit notes
# ---------------------------------------------------------------------------

def credit(client, invoice_id, qty="4", index=0, reason="Pots cassés"):
    return client.post(f"{API}/invoices/{invoice_id}/credit",
                       json={"reason": reason, "issue_date": "2026-04-01", "lines": [{"index": index, "qty": qty}]})


def test_a_credit_note_takes_back_part_of_an_invoice(seller):
    inv = make_invoice(seller).json()           # 10 pots at 7.11
    r = credit(seller, inv["id"])
    assert r.status_code == 201
    note = r.json()
    assert note["kind"] == "credit" and note["ref_number"] == inv["number"]
    assert note["lines"][0]["qty"] == "-4" and note["lines"][0]["total"] == "-28.44"
    assert note["total_ht"] == "-28.44"
    again = seller.get(f"{API}/invoices/{inv['id']}").json()
    assert again["creditable"]["0"] == "6" and [c["number"] for c in again["credits"]] == [note["number"]]


def test_a_credit_note_cannot_take_back_more_than_there_is(seller):
    inv = make_invoice(seller).json()
    assert credit(seller, inv["id"], qty="7").status_code == 201
    r = credit(seller, inv["id"], qty="4")      # only 3 are left
    assert r.status_code == 422 and r.json()["detail"]["code"] == "INVOICE_CREDIT_INVALID"
    assert credit(seller, inv["id"], qty="3").status_code == 201
    assert credit(seller, inv["id"], qty="1").status_code == 422   # nothing left


def test_a_credit_note_needs_a_reason_and_a_real_line(seller):
    inv = make_invoice(seller).json()
    assert credit(seller, inv["id"], reason="").status_code == 422
    assert credit(seller, inv["id"], index=5).status_code == 422
    assert credit(seller, inv["id"], qty="0").status_code == 422


def test_a_credit_note_cannot_be_credited(seller):
    inv = make_invoice(seller).json()
    note = credit(seller, inv["id"]).json()
    assert credit(seller, note["id"], qty="1").status_code == 422


# ---------------------------------------------------------------------------
# The PDF and the XML
# ---------------------------------------------------------------------------

def test_the_pdf_is_a_facturx_with_the_data_inside(seller):
    from pypdf import PdfReader
    inv = make_invoice(seller).json()
    r = seller.get(f"{API}/invoices/{inv['id']}/pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    reader = PdfReader(io.BytesIO(r.content))
    assert "factur-x.xml" in reader.attachments
    root = ET.fromstring(reader.attachments["factur-x.xml"][0])
    assert "CrossIndustryInvoice" in root.tag


def test_the_xml_has_the_number_and_the_total(seller):
    inv = make_invoice(seller).json()
    xml = seller.get(f"{API}/invoices/{inv['id']}/xml").content.decode()
    assert inv["number"] in xml and inv["total_ttc"] in xml


def test_the_xml_passes_the_official_en16931_rules(seller):
    """The schematron of the standard, for an invoice and for a credit note. Slow to start, and the
    reason saxonche is a test-only package."""
    from app.invoicing.facturx_xml import validate_xml
    inv = make_invoice(seller, lines=[line(), line("Bougie", "3", "10.00", "20")]).json()
    note = credit(seller, inv["id"], qty="2").json()
    for doc in (inv, note):
        xml = seller.get(f"{API}/invoices/{doc['id']}/xml").content
        problems = validate_xml(xml)
        assert problems is not None, "saxonche is not installed"
        # French e-reporting wants a buyer address on B2B; this customer has one.
        assert problems == [], problems


def test_a_logo_is_drawn_on_the_pdf(seller):
    seller.put(f"{API}/company/logo", files={"file": ("l.png", png((300, 100)), "image/png")})
    inv = make_invoice(seller).json()
    plain = seller.get(f"{API}/invoices/{inv['id']}/pdf").content
    assert plain.startswith(b"%PDF") and len(plain) > 15000


def test_making_a_pdf_does_not_change_how_other_pdfs_are_drawn():
    # The standalone tool set reportlab's default font for the whole process, which would change
    # every other PDF this server makes (QR sheets, the treatment record). The port must not.
    from reportlab import rl_config
    import app.invoicing.pdf  # noqa: F401
    assert rl_config.canvas_basefontname != "Vera"


# ---------------------------------------------------------------------------
# One user never reaches another's rows
# ---------------------------------------------------------------------------

def test_another_user_reaches_nothing(seller, auth_client2):
    inv = make_invoice(seller).json()
    cust = seller.post(f"{API}/customers", json=CUSTOMER).json()
    prod = seller.post(f"{API}/products", json={"name": "Miel", "vat_rate": "5.5", "price_ht": "7"}).json()
    note = credit(seller, inv["id"]).json()

    other = auth_client2
    assert other.get(f"{API}/status").json() == {"enabled": True}
    for url in (f"{API}/invoices/{inv['id']}", f"{API}/invoices/{inv['id']}/pdf", f"{API}/invoices/{inv['id']}/xml",
                f"{API}/invoices/{note['id']}", f"{API}/invoices/{note['id']}/pdf"):
        assert other.get(url).status_code == 404, url
    assert other.post(f"{API}/invoices/{inv['id']}/credit",
                      json={"reason": "x", "lines": [{"index": 0, "qty": "1"}]}).status_code == 404
    assert other.put(f"{API}/customers/{cust['id']}", json=CUSTOMER).status_code == 404
    assert other.delete(f"{API}/customers/{cust['id']}").status_code == 404
    assert other.put(f"{API}/products/{prod['id']}", json={"name": "x", "vat_rate": "5.5", "price_ht": "1"}).status_code == 404
    assert other.delete(f"{API}/products/{prod['id']}").status_code == 404

    assert other.get(f"{API}/invoices").json() == []
    assert other.get(f"{API}/customers").json() == []
    assert other.get(f"{API}/products").json() == []
    assert other.get(f"{API}/company").json()["name"] == ""
    # ... and what is theirs is untouched by what they did.
    assert seller.get(f"{API}/customers").json()[0]["id"] == cust["id"]


def test_a_second_user_has_a_numbering_of_their_own(seller, auth_client2):
    make_invoice(seller)
    auth_client2.put(f"{API}/company", json=COMPANY)
    assert make_invoice(auth_client2).json()["number"] == "FA-2026-0001"


# ---------------------------------------------------------------------------
# Deleting the account
# ---------------------------------------------------------------------------

def test_deleting_the_account_deletes_everything_invoicing_holds(seller, db_session):
    from app.models import InvoiceCompany, InvoiceCustomer, InvoiceLogo, InvoiceProduct
    seller.put(f"{API}/company/logo", files={"file": ("l.png", png((50, 50)), "image/png")})
    seller.post(f"{API}/customers", json=CUSTOMER)
    seller.post(f"{API}/products", json={"name": "Miel", "vat_rate": "5.5", "price_ht": "7"})
    inv = make_invoice(seller).json()
    credit(seller, inv["id"])

    assert seller.delete("/api/v1/users/me").status_code == 204
    db_session.expire_all()
    for model in (Invoice, InvoiceCompany, InvoiceCustomer, InvoiceProduct, InvoiceLogo):
        assert db_session.query(model).count() == 0, model.__name__
    assert db_session.query(User).count() == 0


# ---------------------------------------------------------------------------
# A rate the seller types, and a number format the seller chooses
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("typed,stored", [("13", "13"), ("8,5", "8.5"), ("20.00", "20"), ("19.60", "19.6"), ("0", "0")])
def test_a_typed_rate_has_one_spelling(typed, stored):
    assert calc.vat_rate(typed) == stored


@pytest.mark.parametrize("typed", ["-1", "19", "100", "5.555", "abc", "", "NaN", "Infinity"])
def test_what_is_not_a_rate_is_refused(typed):
    assert calc.vat_rate(typed) is None


def test_an_invoice_takes_any_rate_the_french_rules_accept(seller):
    r = make_invoice(seller, lines=[line(qty="10", price="10", vat="8,5")])
    assert r.status_code == 201
    assert r.json()["lines"][0]["vat"] == "8.5"
    assert r.json()["total_tva"] == "8.50"
    assert make_invoice(seller, lines=[line(vat="19")]).status_code == 422


def test_zero_percent_needs_a_reason_and_carries_it_to_the_xml(seller):
    r = make_invoice(seller, lines=[line(vat="0")])
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "INVOICE_VAT_EXEMPTION_REQUIRED"

    r = make_invoice(seller, lines=[line(vat="0"), line(vat="5.5")], vat_exemption="Art. 262 ter I du CGI")
    assert r.status_code == 201
    invoice = r.json()
    assert invoice["lines"][0]["exemption"] == "Art. 262 ter I du CGI"
    assert "exemption" not in invoice["lines"][1]
    xml = seller.get(f"{API}/invoices/{invoice['id']}/xml").text
    assert "<ram:ExemptionReason>Art. 262 ter I du CGI</ram:ExemptionReason>" in xml
    assert "<ram:CategoryCode>Z</ram:CategoryCode>" not in xml
    assert seller.get(f"{API}/invoices/{invoice['id']}/pdf").status_code == 200

    credit = seller.post(f"{API}/invoices/{invoice['id']}/credit",
                         json={"reason": "retour", "lines": [{"index": 0, "qty": "1"}]})
    assert credit.json()["lines"][0]["exemption"] == "Art. 262 ter I du CGI"


def test_an_invoice_with_a_reason_passes_the_official_rules(seller):
    from app.invoicing.facturx_xml import validate_xml
    invoice = make_invoice(seller, lines=[line(vat="0"), line(vat="13")], vat_exemption="Art. 262 I du CGI").json()
    problems = validate_xml(seller.get(f"{API}/invoices/{invoice['id']}/xml").content)
    if problems is None:
        pytest.skip("saxonche is not installed")
    assert [p for p in problems if p[1] != "warning"] == []


def test_every_offered_rate_passes_the_official_rules(seller):
    from app.invoicing.facturx_xml import validate_xml
    lines = [line(vat=rate) for rate in calc.VAT_RATES]
    r = make_invoice(seller, lines=lines, vat_exemption="Art. 262 I du CGI")
    assert r.status_code == 201
    problems = validate_xml(seller.get(f"{API}/invoices/{r.json()['id']}/xml").content)
    if problems is None:
        pytest.skip("saxonche is not installed")
    assert [p for p in problems if p[1] != "warning"] == []


def company(client, **changes):
    return client.put(f"{API}/company", json={**COMPANY, **changes})


def today():
    from app.clock import today_utc
    return today_utc()


def test_numbers_can_run_on_over_the_years(seller):
    assert company(seller, number_reset="continuous", number_digits=6).status_code == 200
    assert make_invoice(seller, issue="2025-12-30").json()["number"] == "FA-000001"
    assert make_invoice(seller, issue="2026-01-02").json()["number"] == "FA-000002"


def test_the_start_number_is_for_the_first_invoice_only(seller):
    assert company(seller, number_start=57).status_code == 200
    assert make_invoice(seller, issue="2025-12-30").json()["number"] == "FA-2025-0057"
    assert make_invoice(seller, issue="2025-12-31").json()["number"] == "FA-2025-0058"
    assert make_invoice(seller, issue="2026-01-02").json()["number"] == "FA-2026-0001"


def test_the_format_is_fixed_once_the_year_has_an_invoice(seller):
    assert seller.get(f"{API}/company").json()["numbering_locked"] is False
    assert make_invoice(seller, issue=today().isoformat()).status_code == 201
    assert seller.get(f"{API}/company").json()["numbering_locked"] is True
    for change in ({"prefix": "RE"}, {"number_reset": "continuous"}, {"number_digits": 5}, {"number_start": 9}):
        r = company(seller, **change)
        assert r.status_code == 409, change
        assert r.json()["detail"]["code"] == "INVOICE_NUMBERING_LOCKED"
    # Everything else can still be changed.
    assert company(seller, name="Nouveau nom").status_code == 200


def test_last_years_invoice_does_not_lock_the_format(seller):
    assert make_invoice(seller, issue=f"{today().year - 1}-06-01").status_code == 201
    assert company(seller, prefix="RE").status_code == 200


# ---------------------------------------------------------------------------
# Numbers follow the dates
# ---------------------------------------------------------------------------

def refused_with(response, code):
    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == code


def test_nothing_is_dated_before_the_last_invoice(seller):
    assert make_invoice(seller, issue="2026-03-15").status_code == 201
    refused_with(make_invoice(seller, issue="2026-03-14"), "INVOICE_DATE_TOO_EARLY")
    assert make_invoice(seller, issue="2026-03-15").status_code == 201
    assert seller.get(f"{API}/company").json()["last_issue_date"] == "2026-03-15"
    # A count per year: an earlier year has its own numbers.
    assert make_invoice(seller, issue="2025-12-30").status_code == 201


def test_a_running_count_keeps_the_order_over_the_years(seller):
    assert company(seller, number_reset="continuous").status_code == 200
    assert make_invoice(seller, issue="2026-01-02").status_code == 201
    refused_with(make_invoice(seller, issue="2025-12-30"), "INVOICE_DATE_TOO_EARLY")


def test_a_date_in_the_future_is_refused(seller):
    from datetime import timedelta
    refused_with(make_invoice(seller, issue=(today() + timedelta(days=2)).isoformat()), "INVOICE_DATE_IN_FUTURE")


def test_a_credit_note_keeps_the_order_too(seller):
    from datetime import timedelta
    tomorrow = (today() + timedelta(days=1)).isoformat()
    invoice = make_invoice(seller, issue=tomorrow).json()
    url = f"{API}/invoices/{invoice['id']}/credit"
    body = {"reason": "retour", "lines": [{"index": 0, "qty": "1"}]}
    refused_with(seller.post(url, json={**body, "issue_date": today().isoformat()}), "INVOICE_DATE_TOO_EARLY")
    # Without a date it takes one that fits.
    assert seller.post(url, json=body).json()["issue_date"] == tomorrow


def test_a_credit_note_is_never_older_than_its_invoice_across_new_year(seller, monkeypatch):
    """An invoice dated tomorrow on New Year's Eve counts in next year; its credit note must not be in the old one."""
    from datetime import date
    monkeypatch.setattr("app.routers.invoices.today_utc", lambda: date(2026, 12, 31))
    invoice = make_invoice(seller, issue="2027-01-01").json()
    url = f"{API}/invoices/{invoice['id']}/credit"
    body = {"reason": "retour", "lines": [{"index": 0, "qty": "1"}]}
    refused_with(seller.post(url, json={**body, "issue_date": "2026-12-31"}), "INVOICE_DATE_TOO_EARLY")
    assert seller.post(url, json=body).json()["issue_date"] == "2027-01-01"
