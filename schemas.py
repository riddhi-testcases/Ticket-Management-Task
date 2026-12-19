from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


def trimmed(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be empty")
    return value


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegistrationRequest(StrictModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return trimmed(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class LoginRequest(StrictModel):
    email: EmailStr
    password: str = Field(min_length=1)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool


class TicketCreate(StrictModel):
    title: str
    description: str
    category: str
    priority: str

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return trimmed(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        return trimmed(value)

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        value = trimmed(value)
        if value not in {"Technical", "Billing", "General"}:
            raise ValueError("category must be Technical, Billing or General")
        return value

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: str) -> str:
        value = trimmed(value)
        if value not in {"Low", "Medium", "High"}:
            raise ValueError("priority must be Low, Medium or High")
        return value


class TicketUpdate(TicketCreate):
    pass


class TicketPatch(StrictModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> Optional[str]:
        return trimmed(value) if value is not None else value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: Optional[str]) -> Optional[str]:
        return trimmed(value) if value is not None else value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            value = trimmed(value)
            if value not in {"Technical", "Billing", "General"}:
                raise ValueError("invalid category")
        return value

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            value = trimmed(value)
            if value not in {"Low", "Medium", "High"}:
                raise ValueError("invalid priority")
        return value

    @model_validator(mode="after")
    def reject_empty_update(self):
        if not self.model_fields_set:
            raise ValueError("at least one field must be supplied")
        if any(getattr(self, field_name) is None for field_name in self.model_fields_set):
            raise ValueError("updated fields must not be null")
        return self


class AdministratorTicketPatch(StrictModel):
    status: Optional[str] = None
    priority: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            value = trimmed(value)
            if value not in {"Open", "In Progress", "Resolved", "Closed"}:
                raise ValueError("invalid status")
        return value

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            value = trimmed(value)
            if value not in {"Low", "Medium", "High"}:
                raise ValueError("invalid priority")
        return value

    @model_validator(mode="after")
    def reject_empty_update(self):
        if not self.model_fields_set:
            raise ValueError("at least one field must be supplied")
        if any(getattr(self, field_name) is None for field_name in self.model_fields_set):
            raise ValueError("updated fields must not be null")
        return self


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: str
    priority: str
    status: str
    user_id: int
    created_at: datetime
    updated_at: datetime


class AdministratorTicketResponse(TicketResponse):
    user: UserResponse


class UserDashboardResponse(BaseModel):
    welcome_message: str
    user_id: int
    user_name: str
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    recent_tickets: list[TicketResponse]


class AdministratorDashboardResponse(BaseModel):
    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
