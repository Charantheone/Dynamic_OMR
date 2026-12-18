from alembic import op
import sqlalchemy as sa

revision = "0003_templates"
down_revision = "0002_phase2_core"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "omr_templates",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exam_id", sa.String(length=36), sa.ForeignKey("exams.id"), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_omr_templates_exam_id", "omr_templates", ["exam_id"], unique=False)

    op.create_table(
        "template_versions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("template_id", sa.String(length=36), sa.ForeignKey("omr_templates.id"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("page_size", sa.String(length=20), nullable=False, server_default="A4"),
        sa.Column("orientation", sa.String(length=20), nullable=False, server_default="portrait"),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("options_per_question", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("columns_count", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("bubble_radius_mm", sa.Float(), nullable=False, server_default="3.0"),
        sa.Column("layout_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("is_locked", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("template_id", "version_number", name="uq_template_version"),
    )
    op.create_index("ix_template_versions_template_id", "template_versions", ["template_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_template_versions_template_id", table_name="template_versions")
    op.drop_table("template_versions")
    op.drop_index("ix_omr_templates_exam_id", table_name="omr_templates")
    op.drop_table("omr_templates")
