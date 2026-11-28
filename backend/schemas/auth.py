import re
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator

PHONE_REGEX = re.compile(r"^\+?[0-9]{7,15}$")


def validate_phone_format(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip().replace(" ", "").replace("-", "")
    if not cleaned:
        return None
    if not PHONE_REGEX.match(cleaned):
        raise ValueError("Phone number must contain 7 to 15 digits (optional leading '+').")
    return cleaned


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone_format(v)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    full_name: str
    email: EmailStr