"""remember the last check-in

Revision: 0003
Previous: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("check_ins", sa.Column("patient_id", sa.Uuid(), nullable=True))
    op.add_column(
        "check_ins",
        sa.Column(
            "previous", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
    )
    op.create_index(
        "ix_check_ins_patient_id_created_at",
        "check_ins",
        ["patient_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_check_ins_patient_id_created_at", table_name="check_ins")
    op.drop_column("check_ins", "previous")
    op.drop_column("check_ins", "patient_id")
