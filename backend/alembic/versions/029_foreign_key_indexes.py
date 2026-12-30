"""Indexes on the foreign keys the apiary, hive and inspection lists filter on.

PostgreSQL does not index a foreign key by itself (#844). `if_not_exists`: a database built by
`create_all` from the current models already has them.

Revision ID: 029
Revises: 028
"""
from typing import Sequence, Union

from alembic import op

revision: str = "029"
down_revision: Union[str, None] = "028"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEXES = (("apiaries", "user_id"), ("hives", "apiary_id"), ("inspections", "hive_id"))


def upgrade() -> None:
    for table, column in INDEXES:
        op.create_index(f"ix_{table}_{column}", table, [column], if_not_exists=True)


def downgrade() -> None:
    for table, column in INDEXES:
        op.drop_index(f"ix_{table}_{column}", table_name=table, if_exists=True)
