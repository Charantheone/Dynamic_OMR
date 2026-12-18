from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class StudentCreate(BaseModel):
    registration_number: str = Field(min_length=1, max_length=50)
    hall_ticket_number: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    class_name: str = ""
    group_name: str = ""
    institution_name: str = ""
    mobile_number: Optional[str] = None
    email: Optional[str] = None
    is_active: bool = True


class StudentUpdate(StudentCreate):
    pass


class StudentOut(StudentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str


class StudentImportError(BaseModel):
    row: int
    message: str
    data: dict = {}


class StudentImportResult(BaseModel):
    total_rows: int
    valid: int
    imported: int
    duplicates: int
    invalid: int
    errors: list[StudentImportError] = []
