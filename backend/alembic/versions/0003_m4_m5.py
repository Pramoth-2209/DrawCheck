"""measurements table + calibration marker_rect / rectified size

Revision ID: 0003_m4_m5
Revises: 0002_m2_m3
Create Date: 2026-12-25

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_m4_m5"
down_revision: str | None = "0002_m2_m3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("calibrations", sa.Column("marker_rect", sa.JSON(), nullable=True))
    op.add_column("calibrations", sa.Column("rectified_width", sa.Integer(), nullable=True))
    op.add_column("calibrations", sa.Column("rectified_height", sa.Integer(), nullable=True))

    op.create_table(
        "measurements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("capture_id", sa.Integer(), nullable=False),
        sa.Column("dimension_id", sa.Integer(), nullable=True),
        sa.Column("method", sa.String(length=20), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("value_mm", sa.Float(), nullable=False),
        sa.Column("points", sa.JSON(), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["capture_id"], ["captures.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["dimension_id"], ["dimensions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_measurements_capture_id", "measurements", ["capture_id"])
    op.create_index("ix_measurements_dimension_id", "measurements", ["dimension_id"])


def downgrade() -> None:
    op.drop_index("ix_measurements_dimension_id", table_name="measurements")
    op.drop_index("ix_measurements_capture_id", table_name="measurements")
    op.drop_table("measurements")
    op.drop_column("calibrations", "rectified_height")
    op.drop_column("calibrations", "rectified_width")
    op.drop_column("calibrations", "marker_rect")
