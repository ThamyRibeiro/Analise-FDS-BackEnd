from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CredentialsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=3, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: UUID
    email: EmailStr


class LoginResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expires_in: int
    user: UserResponse
