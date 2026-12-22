"""Index published SMRs by thermal power.

Revision ID: c4a19d302f81
Revises: a6c9484a727b
"""
from alembic import op
import sqlalchemy as sa

revision = "c4a19d302f81"
down_revision = "a6c9484a727b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_smrs_formed_thermal_power_id", "smrs", ["thermal_power", "id"],
        postgresql_where=sa.text("status = 'formed'"),
    )


def downgrade() -> None:
    op.drop_index("ix_smrs_formed_thermal_power_id", table_name="smrs")
