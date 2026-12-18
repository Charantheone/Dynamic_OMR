from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from typing import Any

HEX_RE = r"^#(?:[0-9a-fA-F]{6})$"

class InstitutionProfile(BaseModel):
    institution_name: str = Field(default="", max_length=300)
    short_name: str = Field(default="", max_length=120)
    institution_code: str = Field(default="", max_length=80)
    institution_type: str = Field(default="", max_length=120)
    affiliated_university: str = Field(default="", max_length=300)
    accreditation: str = Field(default="", max_length=200)
    established_year: str = Field(default="", max_length=10)
    address_line_1: str = Field(default="", max_length=300)
    address_line_2: str = Field(default="", max_length=300)
    area: str = Field(default="", max_length=120)
    city: str = Field(default="", max_length=120)
    district: str = Field(default="", max_length=120)
    state: str = Field(default="", max_length=120)
    pin_code: str = Field(default="", max_length=20)
    country: str = Field(default="India", max_length=120)
    phone: str = Field(default="", max_length=40)
    alternate_phone: str = Field(default="", max_length=40)
    email: str = Field(default="", max_length=200)
    website: str = Field(default="", max_length=200)
    contact_person: str = Field(default="", max_length=200)
    tagline: str = Field(default="", max_length=300)
    footer_text: str = Field(default="", max_length=500)
    default_document_title: str = Field(default="", max_length=200)
    additional_notes: str = Field(default="", max_length=2000)

class BrandingSettings(BaseModel):
    primary_color: str = "#1e3a8a"
    secondary_color: str = "#0f766e"
    logo_alignment: str = "left"
    name_alignment: str = "center"
    header_style: str = "standard"
    footer_style: str = "standard"
    show_address: bool = True
    show_contact: bool = True
    show_website: bool = True
    show_logo: bool = True

    @field_validator("primary_color", "secondary_color")
    @classmethod
    def valid_hex(cls, v: str) -> str:
        import re
        if not re.match(HEX_RE, v or ""):
            raise ValueError("Color must be a hex value like #1e3a8a")
        return v.lower()

    @field_validator("logo_alignment")
    @classmethod
    def valid_logo_align(cls, v: str) -> str:
        if v not in {"left","center","right"}: raise ValueError("Invalid logo alignment")
        return v

    @field_validator("name_alignment")
    @classmethod
    def valid_name_align(cls, v: str) -> str:
        if v not in {"left","center","right"}: raise ValueError("Invalid name alignment")
        return v

class PrintSettings(BaseModel):
    paper_size: str = "A4"
    orientation: str = "portrait"
    margin_top_mm: float = 10
    margin_bottom_mm: float = 10
    margin_left_mm: float = 10
    margin_right_mm: float = 10
    header_height_mm: float = 24
    footer_height_mm: float = 8
    logo_width_mm: float = 24
    logo_height_mm: float = 18
    logo_position: str = "left"  # left|center|right
    name_position: str = "center"
    show_address: bool = True
    show_contact: bool = False
    show_website: bool = False
    qr_position: str = "top-right"
    registration_mark_style: str = "square"
    default_bubble_radius_mm: float = 2.5
    default_columns: int = 4
    print_scale_percent: int = 100

    @field_validator("paper_size")
    @classmethod
    def paper(cls, v: str) -> str:
        if v != "A4": raise ValueError("Only A4 is supported currently")
        return v

    @field_validator("orientation")
    @classmethod
    def orient(cls, v: str) -> str:
        if v not in {"portrait","landscape"}: raise ValueError("Invalid orientation")
        return v

class AppPreferences(BaseModel):
    default_exam_status: str = "draft"
    date_format: str = "DD-MM-YYYY"
    default_pass_percentage: float = 40
    autosave_backups: bool = False

class InstitutionSettingsOut(BaseModel):
    profile: InstitutionProfile
    branding: BrandingSettings
    print: PrintSettings
    preferences: AppPreferences
    logo: dict[str, Any] = Field(default_factory=dict)
    updated_at: str | None = None
