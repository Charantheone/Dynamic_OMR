from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal

Role = Literal["admin", "operator", "viewer"]


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=4, max_length=200)


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    full_name: str = ""
    password: str = Field(min_length=6, max_length=200)
    role: Role = "operator"
    is_active: bool = True


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    username: str
    full_name: str
    role: Role
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
