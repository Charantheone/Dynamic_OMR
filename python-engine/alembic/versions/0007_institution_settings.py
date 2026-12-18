"""institution settings

Revision ID: 0007_institution_settings
Revises: 0006_answers_evaluation
Create Date: 2026-12-16
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_institution_settings"
down_revision = "0006_answers_evaluation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "institution_settings",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("institution_name", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("short_name", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("institution_code", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("institution_type", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("affiliated_university", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("accreditation", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("established_year", sa.String(length=10), nullable=False, server_default=""),
        sa.Column("address_line_1", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("address_line_2", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("area", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("city", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("district", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("state", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("pin_code", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("country", sa.String(length=120), nullable=False, server_default="India"),
        sa.Column("phone", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("alternate_phone", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("email", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("website", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("contact_person", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("tagline", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("footer_text", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("default_document_title", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("additional_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("logo_path", sa.String(length=600), nullable=False, server_default=""),
        sa.Column("logo_original_name", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("logo_mime_type", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("logo_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("primary_color", sa.String(length=20), nullable=False, server_default="#1e3a8a"),
        sa.Column("secondary_color", sa.String(length=20), nullable=False, server_default="#0f766e"),
        sa.Column("logo_alignment", sa.String(length=20), nullable=False, server_default="left"),
        sa.Column("name_alignment", sa.String(length=20), nullable=False, server_default="center"),
        sa.Column("header_style", sa.String(length=30), nullable=False, server_default="standard"),
        sa.Column("footer_style", sa.String(length=30), nullable=False, server_default="standard"),
        sa.Column("show_address", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("show_contact", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("show_website", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("show_logo", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("print_settings_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("preferences_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("institution_settings")
