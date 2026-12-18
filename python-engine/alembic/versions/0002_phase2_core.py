from alembic import op
import sqlalchemy as sa

revision = "0002_phase2_core"
down_revision = "0001_initial_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("full_name", sa.String(length=200), nullable=False, server_default=""))

    op.create_table(
        "exams",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("academic_year", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("exam_date", sa.String(length=20), nullable=True),
        sa.Column("start_time", sa.String(length=20), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("total_marks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sections_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("instructions", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )
    op.create_index("ix_exams_code", "exams", ["code"], unique=True)
    op.create_index("ix_exams_status", "exams", ["status"], unique=False)

    op.create_table(
        "students",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("registration_number", sa.String(length=50), nullable=False),
        sa.Column("hall_ticket_number", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("class_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("group_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("institution_name", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("mobile_number", sa.String(length=30), nullable=True),
        sa.Column("email", sa.String(length=200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_students_registration_number", "students", ["registration_number"], unique=True)
    op.create_index("ix_students_hall_ticket_number", "students", ["hall_ticket_number"], unique=True)

    op.create_table(
        "exam_registrations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exam_id", sa.String(length=36), sa.ForeignKey("exams.id"), nullable=False),
        sa.Column("student_id", sa.String(length=36), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="registered"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("exam_id", "student_id", name="uq_exam_student"),
    )
    op.create_index("ix_exam_registrations_exam_id", "exam_registrations", ["exam_id"], unique=False)
    op.create_index("ix_exam_registrations_student_id", "exam_registrations", ["student_id"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("actor_user_id", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("entity_id", sa.String(length=36), nullable=True),
        sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_actor_user_id", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_exam_registrations_student_id", table_name="exam_registrations")
    op.drop_index("ix_exam_registrations_exam_id", table_name="exam_registrations")
    op.drop_table("exam_registrations")
    op.drop_index("ix_students_hall_ticket_number", table_name="students")
    op.drop_index("ix_students_registration_number", table_name="students")
    op.drop_table("students")
    op.drop_index("ix_exams_status", table_name="exams")
    op.drop_index("ix_exams_code", table_name="exams")
    op.drop_table("exams")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("full_name")
