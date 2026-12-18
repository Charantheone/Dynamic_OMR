"""two up sheet slots

Revision ID: 0008_two_up_sheet_slots
Revises: 0007_institution_settings
Create Date: 2026-12-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_two_up_sheet_slots"
down_revision = "0007_institution_settings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("generated_sheets") as batch_op:
        batch_op.add_column(sa.Column("sheet_group_id", sa.String(length=36), nullable=True))
        batch_op.create_index("ix_generated_sheets_sheet_group_id", ["sheet_group_id"], unique=False)
        batch_op.add_column(sa.Column("sheet_slot", sa.Integer(), nullable=False, server_default="1"))
        batch_op.add_column(sa.Column("sheets_per_page", sa.Integer(), nullable=False, server_default="1"))
    with op.batch_alter_table("scan_pages") as batch_op:
        batch_op.add_column(sa.Column("sheet_id", sa.String(length=36), nullable=True))
        batch_op.create_index("ix_scan_pages_sheet_id", ["sheet_id"], unique=False)
        batch_op.add_column(sa.Column("sheet_slot", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("slot_count", sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("scan_pages") as batch_op:
        batch_op.drop_column("slot_count")
        batch_op.drop_column("sheet_slot")
        batch_op.drop_index("ix_scan_pages_sheet_id")
        batch_op.drop_column("sheet_id")
    with op.batch_alter_table("generated_sheets") as batch_op:
        batch_op.drop_column("sheets_per_page")
        batch_op.drop_column("sheet_slot")
        batch_op.drop_index("ix_generated_sheets_sheet_group_id")
        batch_op.drop_column("sheet_group_id")
