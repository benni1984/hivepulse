"""Invoicing: the seller chooses the number format.

Three columns on the company row, each with the value the numbering had until now, so existing
accounts keep counting exactly as before.

Revision ID: 028
Revises: 027
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "028"
down_revision: Union[str, None] = "027"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("invoice_companies", sa.Column("number_reset", sa.String(10), nullable=False, server_default="yearly"))
    op.add_column("invoice_companies", sa.Column("number_digits", sa.Integer(), nullable=False, server_default="4"))
    op.add_column("invoice_companies", sa.Column("number_start", sa.Integer(), nullable=False, server_default="1"))


def downgrade() -> None:
    op.drop_column("invoice_companies", "number_start")
    op.drop_column("invoice_companies", "number_digits")
    op.drop_column("invoice_companies", "number_reset")
