from alembic import op
import sqlalchemy as sa

revision = "0005_scan_batches"
down_revision = "0004_generated_sheets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scan_batches",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exam_id", sa.String(length=36), sa.ForeignKey("exams.id"), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("source_type", sa.String(length=30), nullable=False, server_default="upload"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("total_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("processed_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_scan_batches_exam_id", "scan_batches", ["exam_id"], unique=False)

    op.create_table(
        "scan_pages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("batch_id", sa.String(length=36), sa.ForeignKey("scan_batches.id"), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("original_path", sa.String(length=500), nullable=False),
        sa.Column("processed_path", sa.String(length=500), nullable=True),
        sa.Column("sheet_code_detected", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_scan_pages_batch_id", "scan_pages", ["batch_id"], unique=False)
    op.create_index("ix_scan_pages_sheet_code_detected", "scan_pages", ["sheet_code_detected"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_scan_pages_sheet_code_detected", table_name="scan_pages")
    op.drop_index("ix_scan_pages_batch_id", table_name="scan_pages")
    op.drop_table("scan_pages")
    op.drop_index("ix_scan_batches_exam_id", table_name="scan_batches")
    op.drop_table("scan_batches")
