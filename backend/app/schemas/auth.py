from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserRegistrationRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=255)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class SessionResponse(BaseModel):
    session_token: str
    expires_at: datetime


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    groups: list[str]
    is_admin: bool
    is_active: bool
    onboarding_completed: bool
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserResponse
    session: SessionResponse


class AuthStatusResponse(BaseModel):
    authenticated: bool
    user: UserResponse | None = None