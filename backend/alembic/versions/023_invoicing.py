"""Invoicing: French invoices and credit notes as Factur-X PDFs.

Six tables, all new: nothing that exists is touched, so this can run on production before the
feature is switched on (`INVOICES_ENABLED`). Every row belongs to one user and goes with the
account.

An invoice keeps a copy of the seller, the customer and the lines as they were on the day
(JSON), so editing a profile or a customer never rewrites an invoice that was already issued.
The numbering is unique per user and year at the database level, which is what makes two
simultaneous requests safe.

Revision ID: 023
Revises: 022
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "023"
down_revision: Union[str, None] = "022"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "invoice_companies",
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("name", sa.String(200)),
        sa.Column("legal_form", sa.String(100)),
        sa.Column("capital", sa.String(50)),
        sa.Column("address", sa.String(300)),
        sa.Column("zip", sa.String(20)),
        sa.Column("city", sa.String(100)),
        sa.Column("country", sa.String(100)),
        sa.Column("siret", sa.String(20)),
        sa.Column("tva_number", sa.String(30)),
        sa.Column("rcs", sa.String(100)),
        sa.Column("email", sa.String(200)),
        sa.Column("phone", sa.String(50)),
        sa.Column("iban", sa.String(40)),
        sa.Column("bic", sa.String(20)),
        sa.Column("tva_exempt", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("payment_days", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("late_rate", sa.String(200)),
        sa.Column("prefix", sa.String(10), nullable=False, server_default="FA"),
        sa.Column("footer", sa.Text()),
        sa.Column("color", sa.String(7)),
        sa.Column("accent", sa.String(7)),
        sa.Column("logo", sa.String(60)),
    )
    op.create_table(
        "invoice_logos",
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("name", sa.String(60), primary_key=True),
        sa.Column("data", sa.LargeBinary(), nullable=False),
    )
    op.create_table(
        "invoice_customers",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("address", sa.String(300)),
        sa.Column("zip", sa.String(20)),
        sa.Column("city", sa.String(100)),
        sa.Column("country", sa.String(100)),
        sa.Column("siret", sa.String(20)),
        sa.Column("tva_number", sa.String(30)),
        sa.Column("email", sa.String(200)),
        sa.Column("is_business", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_invoice_customers_user_id", "invoice_customers", ["user_id"])
    op.create_table(
        "invoice_products",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("unit", sa.String(30), nullable=False, server_default="pièce"),
        sa.Column("price_ht", sa.String(20), nullable=False),
        sa.Column("vat_rate", sa.String(6), nullable=False, server_default="5.5"),
    )
    op.create_index("ix_invoice_products_user_id", "invoice_products", ["user_id"])
    op.create_table(
        "invoices",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("number", sa.String(40), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False, server_default="invoice"),
        sa.Column("issue_date", sa.String(10), nullable=False),
        sa.Column("delivery_date", sa.String(10)),
        sa.Column("due_date", sa.String(10)),
        sa.Column("operation", sa.String(100)),
        sa.Column("payment_method", sa.String(60)),
        sa.Column("notes", sa.Text()),
        sa.Column("seller", sa.JSON(), nullable=False),
        sa.Column("customer", sa.JSON(), nullable=False),
        sa.Column("lines", sa.JSON(), nullable=False),
        sa.Column("total_ht", sa.String(20), nullable=False),
        sa.Column("total_tva", sa.String(20), nullable=False),
        sa.Column("total_ttc", sa.String(20), nullable=False),
        sa.Column("ref_id", sa.String(), sa.ForeignKey("invoices.id", ondelete="CASCADE")),
        sa.Column("ref_number", sa.String(40)),
        sa.Column("ref_date", sa.String(10)),
        sa.Column("reason", sa.Text()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("user_id", "year", "seq", name="uq_invoice_user_year_seq"),
    )
    op.create_index("ix_invoices_user_id", "invoices", ["user_id"])
    op.create_index("ix_invoices_ref_id", "invoices", ["ref_id"])


def downgrade() -> None:
    op.drop_table("invoices")
    op.drop_table("invoice_products")
    op.drop_table("invoice_customers")
    op.drop_table("invoice_logos")
    op.drop_table("invoice_companies")
