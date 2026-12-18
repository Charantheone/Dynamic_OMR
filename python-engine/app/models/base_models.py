from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey, Text, UniqueConstraint, Float
from sqlalchemy.orm import relationship
from app.database.db import Base


def utcnow():
    return datetime.now(timezone.utc)


class AppSetting(Base):
    __tablename__ = "app_settings"
    key = Column(String(100), primary_key=True)
    value = Column(String(2000), nullable=False, default="")
    updated_at = Column(DateTime, default=utcnow, nullable=False)


class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True)
    username = Column(String(100), nullable=False, unique=True, index=True)
    full_name = Column(String(200), nullable=False, default="")
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="admin", index=True)  # admin|operator|viewer
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, nullable=False)


class Exam(Base):
    __tablename__ = "exams"
    id = Column(String(36), primary_key=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), nullable=False, unique=True, index=True)
    academic_year = Column(String(20), nullable=False, default="")
    exam_date = Column(String(20), nullable=True)
    start_time = Column(String(20), nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    total_marks = Column(Integer, nullable=False, default=0)
    total_questions = Column(Integer, nullable=False, default=0)
    sections_count = Column(Integer, nullable=False, default=0)
    instructions = Column(Text, nullable=False, default="")
    status = Column(String(30), nullable=False, default="draft", index=True)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, nullable=False)
    is_deleted = Column(Boolean, nullable=False, default=False)

    students = relationship("ExamRegistration", back_populates="exam")
    templates = relationship("OmrTemplate", back_populates="exam")


class Student(Base):
    __tablename__ = "students"
    id = Column(String(36), primary_key=True)
    registration_number = Column(String(50), nullable=False, unique=True, index=True)
    hall_ticket_number = Column(String(50), nullable=False, unique=True, index=True)
    name = Column(String(200), nullable=False)
    class_name = Column(String(100), nullable=False, default="")
    group_name = Column(String(100), nullable=False, default="")
    institution_name = Column(String(200), nullable=False, default="")
    mobile_number = Column(String(30), nullable=True)
    email = Column(String(200), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, nullable=False)


class ExamRegistration(Base):
    __tablename__ = "exam_registrations"
    __table_args__ = (UniqueConstraint("exam_id", "student_id", name="uq_exam_student"),)

    id = Column(String(36), primary_key=True)
    exam_id = Column(String(36), ForeignKey("exams.id"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id"), nullable=False, index=True)
    status = Column(String(30), nullable=False, default="registered")
    created_at = Column(DateTime, default=utcnow, nullable=False)

    exam = relationship("Exam", back_populates="students")
    student = relationship("Student")


class OmrTemplate(Base):
    __tablename__ = "omr_templates"
    id = Column(String(36), primary_key=True)
    exam_id = Column(String(36), ForeignKey("exams.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False, default="")
    is_active = Column(Boolean, nullable=False, default=True)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, nullable=False)

    exam = relationship("Exam", back_populates="templates")
    versions = relationship("TemplateVersion", back_populates="template", order_by="desc(TemplateVersion.version_number)")


class TemplateVersion(Base):
    __tablename__ = "template_versions"
    __table_args__ = (UniqueConstraint("template_id", "version_number", name="uq_template_version"),)

    id = Column(String(36), primary_key=True)
    template_id = Column(String(36), ForeignKey("omr_templates.id"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    status = Column(String(30), nullable=False, default="draft")  # draft|published|archived
    page_size = Column(String(20), nullable=False, default="A4")
    orientation = Column(String(20), nullable=False, default="portrait")
    total_questions = Column(Integer, nullable=False, default=50)
    options_per_question = Column(Integer, nullable=False, default=4)
    columns_count = Column(Integer, nullable=False, default=2)
    bubble_radius_mm = Column(Float, nullable=False, default=3.0)
    layout_json = Column(Text, nullable=False, default="{}")
    is_locked = Column(Boolean, nullable=False, default=False)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    template = relationship("OmrTemplate", back_populates="versions")

class GeneratedSheet(Base):
    __tablename__ = "generated_sheets"
    id = Column(String(36), primary_key=True)
    exam_id = Column(String(36), ForeignKey("exams.id"), nullable=False, index=True)
    student_id = Column(String(36), ForeignKey("students.id"), nullable=False, index=True)
    template_version_id = Column(String(36), ForeignKey("template_versions.id"), nullable=False, index=True)
    sheet_code = Column(String(64), nullable=False, unique=True)
    pdf_path = Column(String(500), nullable=False)
    sheet_group_id = Column(String(36), nullable=True, index=True)
    sheet_slot = Column(Integer, nullable=False, default=1)
    sheets_per_page = Column(Integer, nullable=False, default=1)
    status = Column(String(30), nullable=False, default="generated")

    created_at = Column(DateTime, default=utcnow, nullable=False)


class ScanBatch(Base):
    __tablename__ = "scan_batches"
    id = Column(String(36), primary_key=True)
    exam_id = Column(String(36), ForeignKey("exams.id"), nullable=True, index=True)
    name = Column(String(200), nullable=False)
    source_type = Column(String(30), nullable=False, default="upload")
    status = Column(String(30), nullable=False, default="pending")
    total_pages = Column(Integer, nullable=False, default=0)
    processed_pages = Column(Integer, nullable=False, default=0)
    failed_pages = Column(Integer, nullable=False, default=0)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

class ScanPage(Base):
    __tablename__ = "scan_pages"
    id = Column(String(36), primary_key=True)
    batch_id = Column(String(36), ForeignKey("scan_batches.id"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False, default=1)
    original_path = Column(String(500), nullable=False)
    processed_path = Column(String(500), nullable=True)
    sheet_code_detected = Column(String(64), nullable=True, index=True)
    sheet_id = Column(String(36), nullable=True, index=True)
    sheet_slot = Column(Integer, nullable=True)
    slot_count = Column(Integer, nullable=True)
    status = Column(String(30), nullable=False, default="pending")

    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class AnswerKey(Base):
    __tablename__ = "answer_keys"
    id = Column(String(36), primary_key=True)
    exam_id = Column(String(36), ForeignKey("exams.id"), nullable=False, index=True)
    template_version_id = Column(String(36), ForeignKey("template_versions.id"), nullable=True)
    name = Column(String(200), nullable=False)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

class AnswerKeyItem(Base):
    __tablename__ = "answer_key_items"
    id = Column(String(36), primary_key=True)
    answer_key_id = Column(String(36), ForeignKey("answer_keys.id"), nullable=False, index=True)
    question_number = Column(Integer, nullable=False)
    correct_option = Column(String(5), nullable=False)
    marks = Column(Float, nullable=False, default=1.0)

class ScanPageResponse(Base):
    __tablename__ = "scan_page_responses"
    id = Column(String(36), primary_key=True)
    scan_page_id = Column(String(36), ForeignKey("scan_pages.id"), nullable=False, index=True)
    question_number = Column(Integer, nullable=False)
    selected_option = Column(String(5), nullable=True)
    confidence = Column(Float, nullable=False, default=0.0)
    is_multiple = Column(Boolean, nullable=False, default=False)
    is_blank = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    id = Column(String(36), primary_key=True)
    scan_page_id = Column(String(36), ForeignKey("scan_pages.id"), nullable=False, index=True)
    exam_id = Column(String(36), ForeignKey("exams.id"), nullable=False, index=True)
    answer_key_id = Column(String(36), ForeignKey("answer_keys.id"), nullable=False)
    total_questions = Column(Integer, nullable=False, default=0)
    correct_count = Column(Integer, nullable=False, default=0)
    wrong_count = Column(Integer, nullable=False, default=0)
    blank_count = Column(Integer, nullable=False, default=0)
    multiple_count = Column(Integer, nullable=False, default=0)
    score = Column(Float, nullable=False, default=0.0)
    max_score = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class InstitutionSetting(Base):
    __tablename__ = "institution_settings"
    id = Column(String(36), primary_key=True)
    institution_name = Column(String(300), nullable=False, default="")
    short_name = Column(String(120), nullable=False, default="")
    institution_code = Column(String(80), nullable=False, default="")
    institution_type = Column(String(120), nullable=False, default="")
    affiliated_university = Column(String(300), nullable=False, default="")
    accreditation = Column(String(200), nullable=False, default="")
    established_year = Column(String(10), nullable=False, default="")
    address_line_1 = Column(String(300), nullable=False, default="")
    address_line_2 = Column(String(300), nullable=False, default="")
    area = Column(String(120), nullable=False, default="")
    city = Column(String(120), nullable=False, default="")
    district = Column(String(120), nullable=False, default="")
    state = Column(String(120), nullable=False, default="")
    pin_code = Column(String(20), nullable=False, default="")
    country = Column(String(120), nullable=False, default="India")
    phone = Column(String(40), nullable=False, default="")
    alternate_phone = Column(String(40), nullable=False, default="")
    email = Column(String(200), nullable=False, default="")
    website = Column(String(200), nullable=False, default="")
    contact_person = Column(String(200), nullable=False, default="")
    tagline = Column(String(300), nullable=False, default="")
    footer_text = Column(String(500), nullable=False, default="")
    default_document_title = Column(String(200), nullable=False, default="")
    additional_notes = Column(Text, nullable=False, default="")
    logo_path = Column(String(600), nullable=False, default="")
    logo_original_name = Column(String(255), nullable=False, default="")
    logo_mime_type = Column(String(100), nullable=False, default="")
    logo_size = Column(Integer, nullable=False, default=0)
    primary_color = Column(String(20), nullable=False, default="#1e3a8a")
    secondary_color = Column(String(20), nullable=False, default="#0f766e")
    logo_alignment = Column(String(20), nullable=False, default="left")  # left|center|right
    name_alignment = Column(String(20), nullable=False, default="center")
    header_style = Column(String(30), nullable=False, default="standard")
    footer_style = Column(String(30), nullable=False, default="standard")
    show_address = Column(Boolean, nullable=False, default=True)
    show_contact = Column(Boolean, nullable=False, default=True)
    show_website = Column(Boolean, nullable=False, default=True)
    show_logo = Column(Boolean, nullable=False, default=True)
    print_settings_json = Column(Text, nullable=False, default="{}")
    preferences_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, nullable=False)
    updated_by = Column(String(36), ForeignKey("users.id"), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String(36), primary_key=True)
    actor_user_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(36), nullable=True)
    details_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime, default=utcnow, nullable=False)
