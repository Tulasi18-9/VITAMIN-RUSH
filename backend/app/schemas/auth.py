import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, SecretStr

from app.schemas.common import clean_text


def _name(value: str) -> str:
    value = clean_text(value)
    if not value:
        raise ValueError("Enter your name")
    return value


FullName = Annotated[str, Field(max_length=120), AfterValidator(_name)]
Email = Annotated[EmailStr, Field(max_length=254), AfterValidator(str.lower)]


class RegisterRequest(BaseModel):
    full_name: FullName
    email: Email
    password: Annotated[SecretStr, Field(min_length=10, max_length=128)]


class LoginRequest(BaseModel):
    email: Email
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class ChangePassword(BaseModel):
    current_password: Annotated[SecretStr, Field(min_length=1, max_length=128)]
    new_password: Annotated[SecretStr, Field(min_length=10, max_length=128)]


class DeleteAccount(BaseModel):
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class UserRead(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    profile_complete: bool


class SessionRead(BaseModel):
    user: UserRead | None
