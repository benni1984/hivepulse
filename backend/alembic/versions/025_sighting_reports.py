"""Reports of hornet sighting photos as objectionable (#661).

Two columns on an existing table; existing rows start at 0 and visible.

Revision ID: 025
Revises: 024
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "025"
down_revision: Union[str, None] = "024"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "hornet_sightings",
        sa.Column("report_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "hornet_sightings",
        sa.Column("hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("hornet_sightings", "hidden")
    op.drop_column("hornet_sightings", "report_count")
