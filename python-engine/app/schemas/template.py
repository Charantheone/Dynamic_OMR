from pydantic import BaseModel, Field, ConfigDict
from typing import Any

from app.services.template_geometry import REFERENCE_BUBBLE_RADIUS_MM, REFERENCE_QUESTIONS_PER_SECTION


class TemplateVersionCreate(BaseModel):
    total_questions: int = Field(default=50, ge=20, le=200)
    options_per_question: int = Field(default=4, ge=2, le=6)
    columns_count: int = Field(default=2)
    bubble_radius_mm: float = Field(default=3.0, ge=1.5, le=6.0)
    page_size: str = "A4"
    orientation: str = "portrait"
    layout_mode: str = "standard"  # standard|compact|ultra_compact|multi_page|reference
    questions_per_page: int | None = Field(default=None, ge=10, le=300)
    layout_json: dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context):
        if self.columns_count not in (1, 2, 3, 4):
            raise ValueError("columns_count must be 1, 2, 3, or 4")
        if self.layout_mode not in ("standard", "compact", "ultra_compact", "multi_page", "reference"):
            raise ValueError("layout_mode must be standard, compact, ultra_compact, multi_page, or reference")
        if self.layout_mode == "reference":
            self.columns_count = 4
            self.options_per_question = 4
            self.bubble_radius_mm = REFERENCE_BUBBLE_RADIUS_MM
            self.questions_per_page = REFERENCE_QUESTIONS_PER_SECTION


class TemplateCreate(BaseModel):
    exam_id: str
    name: str = Field(min_length=2, max_length=200)
    description: str = ""
    version: TemplateVersionCreate = Field(default_factory=TemplateVersionCreate)


class TemplateVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    template_id: str
    version_number: int
    status: str
    page_size: str
    orientation: str
    total_questions: int
    options_per_question: int
    columns_count: int
    bubble_radius_mm: float
    layout_json: str
    is_locked: bool


class TemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    exam_id: str
    name: str
    description: str
    is_active: bool
