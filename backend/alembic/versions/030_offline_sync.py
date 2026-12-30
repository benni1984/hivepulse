"""Versions for offline editing, and the client's id of a move (#867).

Revision ID: 030
Revises: 029
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "030"
down_revision: Union[str, None] = "029"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

#: table, and what an existing row counts as last changed
TABLES = (
    ("apiaries", "created_at"),
    ("hives", "created_at"),
    ("inspections", "created_at"),
    ("planned_treatments", "created_at"),
    ("field_definitions", "CURRENT_TIMESTAMP"),
)


def upgrade() -> None:
    for table, changed in TABLES:
        op.add_column(table, sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
        op.add_column(table, sa.Column("updated_at", sa.DateTime(), nullable=True))
        op.execute(f"UPDATE {table} SET updated_at = {changed}")
    op.add_column("hive_moves", sa.Column("request_id", sa.String(), nullable=True))
    op.create_index("ix_hive_moves_request_id", "hive_moves", ["request_id"])


def downgrade() -> None:
    op.drop_index("ix_hive_moves_request_id", table_name="hive_moves")
    op.drop_column("hive_moves", "request_id")
    for table, _ in TABLES:
        op.drop_column(table, "updated_at")
        op.drop_column(table, "version")
