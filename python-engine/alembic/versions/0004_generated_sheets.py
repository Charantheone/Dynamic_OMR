from alembic import op
import sqlalchemy as sa

revision = "0004_generated_sheets"
down_revision = "0003_templates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "generated_sheets",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exam_id", sa.String(length=36), sa.ForeignKey("exams.id"), nullable=False),
        sa.Column("student_id", sa.String(length=36), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("template_version_id", sa.String(length=36), sa.ForeignKey("template_versions.id"), nullable=False),
        sa.Column("sheet_code", sa.String(length=64), nullable=False),
        sa.Column("pdf_path", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="generated"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("sheet_code", name="uq_generated_sheet_code"),
    )
    op.create_index("ix_generated_sheets_exam_id", "generated_sheets", ["exam_id"], unique=False)
    op.create_index("ix_generated_sheets_student_id", "generated_sheets", ["student_id"], unique=False)
    op.create_index("ix_generated_sheets_template_version_id", "generated_sheets", ["template_version_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_generated_sheets_template_version_id", table_name="generated_sheets")
    op.drop_index("ix_generated_sheets_student_id", table_name="generated_sheets")
    op.drop_index("ix_generated_sheets_exam_id", table_name="generated_sheets")
    op.drop_table("generated_sheets")
