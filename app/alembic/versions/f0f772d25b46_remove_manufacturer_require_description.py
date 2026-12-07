"""Remove the SMR manufacturer and require a description."""

import sqlalchemy as sa
from alembic import op


revision = "f0f772d25b46"
down_revision = "9d1c4f3a7b20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    smrs = sa.table("smrs", sa.column("description", sa.String(500)))
    op.execute(
        smrs.update()
        .where(
            sa.or_(
                smrs.c.description.is_(None),
                smrs.c.description.op("~")(r"^[[:space:]]*$"),
            )
        )
        .values(description="Малый модульный реактор")
    )
    op.alter_column("smrs", "description", existing_type=sa.String(500), nullable=False)
    op.drop_column("smrs", "manufacturer")


def downgrade() -> None:
    op.add_column(
        "smrs",
        sa.Column("manufacturer", sa.String(100), nullable=False, server_default=""),
    )
    op.alter_column("smrs", "manufacturer", existing_type=sa.String(100), server_default=None)
    op.alter_column("smrs", "description", existing_type=sa.String(500), nullable=True)
