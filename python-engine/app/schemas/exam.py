from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class ExamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    code: str = Field(min_length=2, max_length=50)
    academic_year: str = ""
    exam_date: Optional[str] = None
    start_time: Optional[str] = None
    duration_minutes: Optional[int] = Field(default=None, ge=0)
    total_marks: int = Field(default=0, ge=0)
    total_questions: int = Field(default=0, ge=0)
    sections_count: int = Field(default=0, ge=0)
    instructions: str = ""
    status: str = "draft"


class ExamUpdate(ExamCreate):
    pass


class ExamOut(ExamCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    is_deleted: bool = False
