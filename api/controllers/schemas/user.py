"""User authentication schemas."""

import re

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    """User registration request."""

    username: str = Field(..., min_length=1, max_length=50, description="Username")
    email: str | None = Field(None, max_length=100, description="Email address")
    password: str = Field(..., min_length=6, max_length=18, description="Password (6-18 characters)")

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """
        Validate password strength.
        
        Password must contain both letters and numbers.
        """
        if not re.search(r"[a-zA-Z]", v):
            raise ValueError("密码必须包含字母")
        if not re.search(r"\d", v):
            raise ValueError("密码必须包含数字")
        return v


class LoginRequest(BaseModel):
    """User login request."""

    email: str = Field(..., description="Email address")
    password: str = Field(..., description="Password")


class UserResponse(BaseModel):
    """User response."""

    id: str
    username: str
    email: str | None
    created_at: int
    updated_at: int


class LoginResponse(BaseModel):
    """Login response."""

    token: str = Field(..., description="JWT token")
    username: str = Field(..., description="Username")
    email: str | None = Field(None, description="Email address")
