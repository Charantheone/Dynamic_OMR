from alembic import op
import sqlalchemy as sa

revision = "0006_answers_evaluation"
down_revision = "0005_scan_batches"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "answer_keys",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exam_id", sa.String(length=36), sa.ForeignKey("exams.id"), nullable=False),
        sa.Column("template_version_id", sa.String(length=36), sa.ForeignKey("template_versions.id"), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_answer_keys_exam_id", "answer_keys", ["exam_id"], unique=False)
    op.create_table(
        "answer_key_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("answer_key_id", sa.String(length=36), sa.ForeignKey("answer_keys.id"), nullable=False),
        sa.Column("question_number", sa.Integer(), nullable=False),
        sa.Column("correct_option", sa.String(length=5), nullable=False),
        sa.Column("marks", sa.Float(), nullable=False, server_default="1"),
    )
    op.create_index("ix_answer_key_items_answer_key_id", "answer_key_items", ["answer_key_id"], unique=False)

    op.create_table(
        "scan_page_responses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("scan_page_id", sa.String(length=36), sa.ForeignKey("scan_pages.id"), nullable=False),
        sa.Column("question_number", sa.Integer(), nullable=False),
        sa.Column("selected_option", sa.String(length=5), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("is_multiple", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_blank", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_scan_page_responses_scan_page_id", "scan_page_responses", ["scan_page_id"], unique=False)

    op.create_table(
        "evaluation_results",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("scan_page_id", sa.String(length=36), sa.ForeignKey("scan_pages.id"), nullable=False),
        sa.Column("exam_id", sa.String(length=36), sa.ForeignKey("exams.id"), nullable=False),
        sa.Column("answer_key_id", sa.String(length=36), sa.ForeignKey("answer_keys.id"), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wrong_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("blank_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("multiple_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("max_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_evaluation_results_scan_page_id", "evaluation_results", ["scan_page_id"], unique=False)
    op.create_index("ix_evaluation_results_exam_id", "evaluation_results", ["exam_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_evaluation_results_exam_id", table_name="evaluation_results")
    op.drop_index("ix_evaluation_results_scan_page_id", table_name="evaluation_results")
    op.drop_table("evaluation_results")
    op.drop_index("ix_scan_page_responses_scan_page_id", table_name="scan_page_responses")
    op.drop_table("scan_page_responses")
    op.drop_index("ix_answer_key_items_answer_key_id", table_name="answer_key_items")
    op.drop_table("answer_key_items")
    op.drop_index("ix_answer_keys_exam_id", table_name="answer_keys")
    op.drop_table("answer_keys")
