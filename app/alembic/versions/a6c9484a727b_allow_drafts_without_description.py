"""Allow SMR drafts without a description."""

import sqlalchemy as sa
from alembic import op


revision = "a6c9484a727b"
down_revision = "f0f772d25b46"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("smrs", "description", existing_type=sa.String(500), nullable=True)


def downgrade() -> None:
    smrs = sa.table("smrs", sa.column("description", sa.String(500)))
    op.execute(
        smrs.update()
        .where(smrs.c.description.is_(None))
        .values(description="Малый модульный реактор")
    )
    op.alter_column("smrs", "description", existing_type=sa.String(500), nullable=False)
