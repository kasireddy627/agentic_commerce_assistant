from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator
from backend.schemas.auth import validate_phone_format


class UserProfileResponse(BaseModel):
    user_id: str
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    is_active: bool
    created_at: str
    updated_at: str


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=20)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone_format(v)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class AddressCreateRequest(BaseModel):
    label: str = Field(..., min_length=1, max_length=40)
    recipient_name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=7, max_length=20)
    line1: str = Field(..., min_length=3, max_length=200)
    line2: Optional[str] = Field(default=None, max_length=200)
    city: str = Field(..., min_length=2, max_length=80)
    state: str = Field(..., min_length=2, max_length=80)
    postal_code: str = Field(..., min_length=4, max_length=15)
    country: str = Field(default="India", min_length=2, max_length=60)
    is_default: bool = False

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str) -> str:
        validated = validate_phone_format(v)
        if not validated:
            raise ValueError("Phone number is required.")
        return validated


class AddressUpdateRequest(BaseModel):
    label: Optional[str] = Field(default=None, min_length=1, max_length=40)
    recipient_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    line1: Optional[str] = Field(default=None, min_length=3, max_length=200)
    line2: Optional[str] = Field(default=None, max_length=200)
    city: Optional[str] = Field(default=None, min_length=2, max_length=80)
    state: Optional[str] = Field(default=None, min_length=2, max_length=80)
    postal_code: Optional[str] = Field(default=None, min_length=4, max_length=15)
    country: Optional[str] = Field(default=None, min_length=2, max_length=60)
    is_default: Optional[bool] = None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone_format(v)


class AddressResponse(BaseModel):
    address_id: str
    user_id: str
    label: str
    recipient_name: str
    phone: str
    line1: str
    line2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    country: str
    is_default: bool
    created_at: str