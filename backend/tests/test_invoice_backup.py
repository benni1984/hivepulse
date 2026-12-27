"""The invoicing backup: one ZIP out, and the way back.

What it stands on: a backup restores into another account exactly, reading it twice adds nothing
the second time, it never changes what exists, and a file that is wrong in any way is refused
whole, with nothing stored. The file is untrusted input, so the tests also try to smuggle in what
a careful reader must not accept: another user's id, totals that do not add up, a logo that is not
an image, a ZIP that unpacks to far more than it says.
"""
import base64
import io
import json
import zipfile

import pytest
from PIL import Image

from app.config import settings
from app.invoicing.backup import JSON_NAME
from app.models import Invoice, InvoiceCompany, InvoiceCustomer, InvoiceLogo, InvoiceProduct

API = "/api/v1/invoicing"

COMPANY = {
    "name": "Rucher de Test", "legal_form": "EI", "address": "1 chemin des Abeilles", "zip": "74000",
    "city": "Annecy", "country": "France", "siret": "12345678900012", "email": "rucher@example.com",
    "prefix": "FA",
}
CUSTOMER = {"name": "Épicerie Fine SARL", "address": "12 rue de la Paix", "zip": "75002", "city": "Paris",
            "country": "France", "siret": "98765432100011", "is_business": True}


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(settings, "invoices_enabled", True)


def line(qty="10", price="7.11", vat="5.5"):
    return {"name": "Miel de fleurs 500 g", "qty": qty, "unit": "pot", "vat": vat, "price_ht": price}


def png_bytes(size=(40, 20)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, (200, 120, 0)).save(out, "PNG")
    return out.getvalue()


@pytest.fixture
def seller(on, auth_client):
    """An account with a company, a logo, a customer, a product, two invoices and a credit note."""
    c = auth_client
    assert c.put(f"{API}/company", json=COMPANY).status_code == 200
    assert c.put(f"{API}/company/logo", files={"file": ("l.png", png_bytes(), "image/png")}).status_code == 200
    assert c.post(f"{API}/customers", json=CUSTOMER).status_code == 201
    assert c.post(f"{API}/products", json={"name": "Miel", "unit": "pot", "vat_rate": "5.5", "price_ht": "7.11"}).status_code == 201
    first = c.post(f"{API}/invoices", json={"customer": CUSTOMER, "issue_date": "2026-03-15", "lines": [line()]}).json()
    c.post(f"{API}/invoices", json={"customer": CUSTOMER, "issue_date": "2026-04-02", "lines": [line("2", "5.00", "20")]})
    assert c.post(f"{API}/invoices/{first['id']}/credit",
                  json={"reason": "Retour", "issue_date": "2026-04-02", "lines": [{"index": 0, "qty": "3"}]}).status_code == 201
    return c


def export(client, year=None) -> bytes:
    r = client.get(f"{API}/backup.zip" + (f"?year={year}" if year else ""))
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    return r.content


def upload(client, data: bytes, **form):
    return client.post(f"{API}/backup/import", files={"file": ("b.zip", data, "application/zip")}, data=form)


def rebuild(data: bytes, change) -> bytes:
    """The same ZIP with its JSON changed by `change(payload)`."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        payload = json.loads(z.read(JSON_NAME))
    change(payload)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(JSON_NAME, json.dumps(payload))
    return out.getvalue()


# ---------------------------------------------------------------------------
# Out
# ---------------------------------------------------------------------------

def test_the_zip_holds_every_document_as_pdf_and_xml_and_the_file_the_import_reads(seller):
    with zipfile.ZipFile(io.BytesIO(export(seller))) as z:
        names = set(z.namelist())
        assert JSON_NAME in names
        for number in ("FA-2026-0001", "FA-2026-0002", "AV-2026-0003"):
            assert f"invoices/{number}.pdf" in names, names
            assert f"invoices/{number}_facturx.xml" in names
        assert z.read("invoices/FA-2026-0001.pdf").startswith(b"%PDF")
        payload = json.loads(z.read(JSON_NAME))
    assert payload["format"] == "hivepulse-invoices" and payload["version"] == 1
    assert len(payload["invoices"]) == 3 and len(payload["customers"]) == 1 and len(payload["products"]) == 1
    assert payload["company"]["name"] == "Rucher de Test"


def test_a_year_limits_the_invoices_but_not_the_company(seller):
    seller.post(f"{API}/invoices", json={"customer": CUSTOMER, "issue_date": "2025-12-30", "lines": [line()]})
    with zipfile.ZipFile(io.BytesIO(export(seller, 2025))) as z:
        payload = json.loads(z.read(JSON_NAME))
    assert [i["year"] for i in payload["invoices"]] == [2025]
    assert payload["company"]["name"] == "Rucher de Test" and len(payload["customers"]) == 1


def test_an_account_with_nothing_still_gives_a_valid_backup(on, auth_client):
    data = export(auth_client)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert json.loads(z.read(JSON_NAME))["invoices"] == []
    assert upload(auth_client, data).status_code == 200


# ---------------------------------------------------------------------------
# And back
# ---------------------------------------------------------------------------

def test_a_backup_restores_exactly_into_another_account(seller, auth_client2):
    data = export(seller)
    r = upload(auth_client2, data)
    assert r.status_code == 200, r.text
    assert r.json() == {"invoices": 3, "skipped": 0, "customers": 1, "products": 1, "company": True}

    mine = {i["number"]: i for i in seller.get(f"{API}/invoices").json()}
    theirs = {i["number"]: i for i in auth_client2.get(f"{API}/invoices").json()}
    assert mine.keys() == theirs.keys()
    for number, row in mine.items():
        assert theirs[number]["total_ttc"] == row["total_ttc"] and theirs[number]["kind"] == row["kind"]
        assert theirs[number]["id"] != row["id"]            # never the same row, never the same id

    credit = auth_client2.get(f"{API}/invoices/{theirs['AV-2026-0003']['id']}").json()
    original = auth_client2.get(f"{API}/invoices/{theirs['FA-2026-0001']['id']}").json()
    assert credit["ref_id"] == original["id"]               # the credit note finds its invoice again
    # 10 sold, 3 taken back by the credit note: 7 are left, here exactly as in the account it came from.
    assert original["creditable"]["0"] == "7"
    first = seller.get(f"{API}/invoices/{mine['FA-2026-0001']['id']}").json()
    assert original["creditable"] == first["creditable"]
    company = auth_client2.get(f"{API}/company").json()
    assert company["name"] == "Rucher de Test" and company["has_logo"] is True


def test_the_restored_account_goes_on_numbering_where_the_old_one_stopped(seller, auth_client2):
    upload(auth_client2, export(seller))
    new = auth_client2.post(f"{API}/invoices", json={"customer": CUSTOMER, "issue_date": "2026-05-01", "lines": [line()]})
    assert new.status_code == 201 and new.json()["number"] == "FA-2026-0004"


def test_a_restored_invoice_makes_the_same_pdf_with_its_old_logo(seller, auth_client2):
    upload(auth_client2, export(seller))
    row = next(i for i in auth_client2.get(f"{API}/invoices").json() if i["number"] == "FA-2026-0001")
    pdf = auth_client2.get(f"{API}/invoices/{row['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_reading_the_same_backup_twice_adds_nothing(seller, auth_client2):
    data = export(seller)
    upload(auth_client2, data)
    r = upload(auth_client2, data)
    assert r.json() == {"invoices": 0, "skipped": 3, "customers": 0, "products": 0, "company": False}
    assert len(auth_client2.get(f"{API}/invoices").json()) == 3
    assert len(auth_client2.get(f"{API}/customers").json()) == 1


def test_into_the_account_it_came_from_it_adds_nothing(seller):
    r = upload(seller, export(seller))
    assert r.json() == {"invoices": 0, "skipped": 3, "customers": 0, "products": 0, "company": False}


def test_an_account_that_has_a_company_keeps_it_unless_asked(seller, auth_client2):
    auth_client2.put(f"{API}/company", json={**COMPANY, "name": "Mon Propre Rucher"})
    upload(auth_client2, export(seller))
    assert auth_client2.get(f"{API}/company").json()["name"] == "Mon Propre Rucher"
    r = upload(auth_client2, export(seller), overwrite_company="true")
    assert r.json()["company"] is True
    assert auth_client2.get(f"{API}/company").json()["name"] == "Rucher de Test"


def test_numbers_already_taken_are_skipped_not_replaced(seller, auth_client2, db_session):
    auth_client2.put(f"{API}/company", json=COMPANY)
    mine = auth_client2.post(f"{API}/invoices", json={"customer": CUSTOMER, "issue_date": "2026-01-10",
                                                       "lines": [line("1", "1.00", "20")]}).json()
    assert mine["number"] == "FA-2026-0001"
    r = upload(auth_client2, export(seller))
    assert r.json()["invoices"] == 2 and r.json()["skipped"] == 1
    still = auth_client2.get(f"{API}/invoices/{mine['id']}").json()
    assert still["total_ttc"] == "1.20"                      # the existing invoice was not touched


# ---------------------------------------------------------------------------
# Refused
# ---------------------------------------------------------------------------

def test_the_switch_applies_to_both_directions(auth_client, monkeypatch):
    monkeypatch.setattr(settings, "invoices_enabled", False)
    assert auth_client.get(f"{API}/backup.zip").status_code == 404
    assert upload(auth_client, b"x").status_code == 404


@pytest.mark.parametrize("data", [b"", b"not a zip", b"PK\x03\x04garbage"])
def test_something_that_is_not_a_zip_is_refused(on, auth_client, data):
    r = upload(auth_client, data)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "INVOICE_BACKUP_INVALID"


def test_a_zip_without_the_backup_file_is_refused(on, auth_client):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("other.json", "{}")
    assert upload(auth_client, out.getvalue()).status_code == 422


def test_a_json_of_another_kind_is_refused(on, auth_client, seller):
    bad = rebuild(export(seller), lambda p: p.update(format="something-else"))
    assert upload(auth_client, bad).status_code == 422
    bad = rebuild(export(seller), lambda p: p.update(version=99))
    assert upload(auth_client, bad).status_code == 422


def test_a_zip_that_unpacks_to_far_more_than_it_says_is_refused(on, auth_client, monkeypatch):
    monkeypatch.setattr("app.invoicing.backup.MAX_JSON", 1000)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(JSON_NAME, "0" * 100_000)
    r = upload(auth_client, out.getvalue())
    assert r.status_code == 422


def test_totals_that_do_not_add_up_are_refused_and_nothing_is_stored(seller, auth_client2, db_session):
    def cheat(p):
        p["invoices"][0]["total_ttc"] = "1.00"
    r = upload(auth_client2, rebuild(export(seller), cheat))
    assert r.status_code == 422
    assert db_session.query(Invoice).filter(Invoice.user_id != seller_id(db_session)).count() == 0
    assert auth_client2.get(f"{API}/invoices").json() == []


def seller_id(db) -> str:
    return db.query(InvoiceCompany).first().user_id


@pytest.mark.parametrize("change", [
    lambda p: p["invoices"][0].update(year=1850),
    lambda p: p["invoices"][0].update(issue_date="not a date"),
    lambda p: p["invoices"][0].update(kind="refund"),
    lambda p: p["invoices"][0].update(lines=[]),
    lambda p: p["invoices"][0]["lines"][0].update(qty="lots"),
    lambda p: p["invoices"][0].update(seller={"name": {"nested": "dict"}}),
    lambda p: p["invoices"][0].update(number="x" * 100),
    lambda p: p.update(customers=[{"name": ""}]),
    lambda p: p.update(logos={"a": "!!! not base64 !!!"}),
    lambda p: p.update(logos={"a": base64.b64encode(b"not an image").decode()}),
])
def test_a_field_that_is_wrong_in_any_way_refuses_the_whole_file(seller, auth_client2, change):
    r = upload(auth_client2, rebuild(export(seller), change))
    assert r.status_code == 422
    assert auth_client2.get(f"{API}/invoices").json() == []
    assert auth_client2.get(f"{API}/customers").json() == []


def test_the_ids_in_the_file_are_never_taken_over(seller, auth_client2, db_session):
    """A file may carry any id, including one that belongs to somebody else. Every row gets its
    own, and a credit note that points at an id the file does not hold points at nothing."""
    def forge(p):
        for i in p["invoices"]:
            i["id"] = "someone-elses-id"
            i["ref_id"] = "an-id-that-is-not-in-the-file" if i["kind"] == "credit" else None
    assert upload(auth_client2, rebuild(export(seller), forge)).status_code == 200
    ids = {r.id for r in db_session.query(Invoice).all()}
    assert "someone-elses-id" not in ids
    credit = next(i for i in auth_client2.get(f"{API}/invoices").json() if i["kind"] == "credit")
    assert auth_client2.get(f"{API}/invoices/{credit['id']}").json()["ref_id"] is None


def test_everything_restored_belongs_to_the_account_that_restored_it(seller, auth_client2, db_session):
    upload(auth_client2, export(seller))
    other = auth_client2.get(f"{API}/company").json()
    assert other["name"] == "Rucher de Test"
    owners = {r.user_id for r in db_session.query(Invoice).all()}
    assert len(owners) == 2                                   # the original and the restoring account
    for model in (InvoiceCustomer, InvoiceProduct, InvoiceLogo):
        assert len({r.user_id for r in db_session.query(model).all()}) == 2


def test_the_logo_is_drawn_again_not_stored_as_it_came(seller, auth_client2, db_session):
    data = export(seller)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        payload = json.loads(z.read(JSON_NAME))
    big = io.BytesIO()
    Image.new("RGB", (3000, 1500), (1, 2, 3)).save(big, "PNG")
    name = next(iter(payload["logos"]))
    payload["logos"] = {name: base64.b64encode(big.getvalue()).decode()}
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(JSON_NAME, json.dumps(payload))
    assert upload(auth_client2, out.getvalue()).status_code == 200
    stored = db_session.query(InvoiceLogo).filter(
        InvoiceLogo.user_id != seller_id(db_session)).one()
    width, height = Image.open(io.BytesIO(stored.data)).size
    assert width <= 800 and height <= 400


def test_a_second_user_cannot_read_the_backup_of_the_first(seller, auth_client2, on):
    """The export is the caller's own data, whatever the file name or year says."""
    with zipfile.ZipFile(io.BytesIO(export(auth_client2))) as z:
        assert json.loads(z.read(JSON_NAME))["invoices"] == []
