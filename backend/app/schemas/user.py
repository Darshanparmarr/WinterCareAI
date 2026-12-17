from typing import Self

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.core.locations import get_city
from app.models.enums import UserRole
from app.schemas.common import ORMModel, Text, UtcDatetime


class OrganizationSummary(ORMModel):
    id: int
    name: str
    city: str
    is_verified: bool


class UserOut(ORMModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: UtcDatetime
    organization: OrganizationSummary | None = None


class UserBrief(ORMModel):
    id: int
    full_name: str
    email: str


class RegisterRequest(BaseModel):
    full_name: Text(2, 100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    organization_name: Text(2, 150) | None = None
    city: str | None = None

    @field_validator("password")
    @classmethod
    def password_has_letter_and_digit(cls, value: str) -> str:
        if not (any(c.isalpha() for c in value) and any(c.isdigit() for c in value)):
            raise ValueError("Password must include at least one letter and one number.")
        return value

    @model_validator(mode="after")
    def check_role_fields(self) -> Self:
        if self.role == UserRole.ADMIN:
            raise ValueError("Administrator accounts cannot be self-registered.")
        if self.role == UserRole.ORGANIZATION:
            if not self.organization_name:
                raise ValueError("Organization name is required.")
            if get_city(self.city) is None:
                raise ValueError("Choose one of the supported cities.")
        return self


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Seconds until the token expires.")
    user: UserOut


class UserStatusUpdate(BaseModel):
    is_active: bool
