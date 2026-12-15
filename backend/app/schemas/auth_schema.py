"""
Authentication Request/Response Schemas

Pydantic models for authentication endpoints validation and documentation.
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime

from app.utils.constants import AVAILABLE_ROLES


# ==================== REQUEST SCHEMAS ====================

class UserLoginRequest(BaseModel):
    """User login request schema."""

    email: EmailStr = Field(
        ...,
        description="User email address",
        example="user@ethioagri.org"
    )
    password: str = Field(
        ...,
        min_length=1,
        description="User password",
        example="SecurePassword123!"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "email": "user@ethioagri.org",
                "password": "SecurePassword123!"
            }
        }


class UserRegisterRequest(BaseModel):
    """User registration request schema (admin-only)."""

    email: EmailStr = Field(
        ...,
        description="User email address (must be unique)",
        example="newuser@ethioagri.org"
    )
    first_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="User first name",
        example="John"
    )
    last_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="User last name",
        example="Doe"
    )
    phone_number: Optional[str] = Field(
        None,
        max_length=20,
        description="User phone number",
        example="+251912345678"
    )
    roles: list[str] = Field(
        default=[],
        description="Roles to assign to user",
        example=["DATA_ANALYST", "REGIONAL_MANAGER"]
    )
    organization_id: Optional[int] = Field(
        None,
        description="Organization ID",
        example=1
    )

    @validator("roles")
    def validate_roles(cls, v):
        """Validate that all roles are valid."""
        for role in v:
            if role not in AVAILABLE_ROLES:
                raise ValueError(f"Invalid role: {role}")
        return v

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "email": "newuser@ethioagri.org",
                "first_name": "John",
                "last_name": "Doe",
                "phone_number": "+251912345678",
                "roles": ["DATA_ANALYST"],
                "organization_id": 1
            }
        }


class ChangePasswordRequest(BaseModel):
    """Change password request schema."""

    current_password: str = Field(
        ...,
        min_length=1,
        description="Current password for verification"
    )
    new_password: str = Field(
        ...,
        min_length=12,
        description="New password (must meet complexity requirements)"
    )
    confirm_password: str = Field(
        ...,
        min_length=12,
        description="Confirm new password"
    )

    @validator("confirm_password")
    def passwords_match(cls, v, values):
        """Verify new password and confirmation match."""
        if "new_password" in values and v != values["new_password"]:
            raise ValueError("Passwords do not match")
        return v

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "current_password": "OldPassword123!",
                "new_password": "NewPassword456!",
                "confirm_password": "NewPassword456!"
            }
        }


class ForgotPasswordRequest(BaseModel):
    """Forgot password request schema."""

    email: EmailStr = Field(
        ...,
        description="User email address for password reset"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "email": "user@ethioagri.org"
            }
        }


class ResetPasswordRequest(BaseModel):
    """Reset password request schema."""

    token: str = Field(
        ...,
        description="Password reset token from email"
    )
    new_password: str = Field(
        ...,
        min_length=12,
        description="New password"
    )
    confirm_password: str = Field(
        ...,
        min_length=12,
        description="Confirm new password"
    )

    @validator("confirm_password")
    def passwords_match(cls, v, values):
        """Verify passwords match."""
        if "new_password" in values and v != values["new_password"]:
            raise ValueError("Passwords do not match")
        return v

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "new_password": "NewPassword456!",
                "confirm_password": "NewPassword456!"
            }
        }


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""

    refresh_token: str = Field(
        ...,
        description="Refresh token for getting new access token"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            }
        }


# ==================== RESPONSE SCHEMAS ====================

class TokenResponse(BaseModel):
    """Token response with access and refresh tokens."""

    access_token: str = Field(
        ...,
        description="JWT access token for authenticated requests"
    )
    refresh_token: str = Field(
        ...,
        description="JWT refresh token for getting new access token"
    )
    token_type: str = Field(
        default="bearer",
        description="Token type (always 'bearer')"
    )
    expires_in: int = Field(
        ...,
        description="Access token expiration time in seconds"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 1800
            }
        }


class UserSimpleResponse(BaseModel):
    """Simple user response (without sensitive data)."""

    id: int = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    first_name: str = Field(..., description="User first name")
    last_name: str = Field(..., description="User last name")
    is_active: bool = Field(..., description="Is user account active")
    is_verified: bool = Field(..., description="Is email verified")
    phone_number: Optional[str] = Field(None, description="User phone")
    created_at: datetime = Field(..., description="Account creation date")
    last_login: Optional[datetime] = Field(None, description="Last login time")

    class Config:
        """Pydantic configuration."""
        from_attributes = True


class UserDetailResponse(UserSimpleResponse):
    """Detailed user response with roles and permissions."""

    roles: list[dict] = Field(
        default=[],
        description="User roles"
    )
    permissions: list[str] = Field(
        default=[],
        description="User permissions through roles"
    )
    organization_id: Optional[int] = Field(None, description="Organization ID")
    is_locked: bool = Field(default=False, description="Is account locked")
    last_password_change: Optional[datetime] = Field(
        None,
        description="Last password change date"
    )

    class Config:
        """Pydantic configuration."""
        from_attributes = True


class LoginResponse(BaseModel):
    """Complete login response with tokens and user info."""

    user: UserDetailResponse = Field(..., description="User information")
    tokens: TokenResponse = Field(..., description="Access and refresh tokens")

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "user": {
                    "id": 1,
                    "email": "user@ethioagri.org",
                    "first_name": "John",
                    "last_name": "Doe",
                    "is_active": True,
                    "is_verified": True,
                    "phone_number": "+251912345678",
                    "created_at": "2026-12-01T10:00:00Z",
                    "last_login": "2026-12-01T14:30:00Z",
                    "roles": [{"id": 1, "name": "DATA_ANALYST"}],
                    "permissions": ["DATA_READ", "DATA_IMPORT"],
                    "organization_id": 1
                },
                "tokens": {
                    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "token_type": "bearer",
                    "expires_in": 1800
                }
            }
        }


class AuthSuccessResponse(BaseModel):
    """Generic authentication success response."""

    success: bool = Field(True, description="Operation success")
    message: str = Field(..., description="Success message")
    data: Optional[dict] = Field(None, description="Additional data")

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Password reset successful. Please login with your new password.",
                "data": None
            }
        }


class PasswordValidationResponse(BaseModel):
    """Password validation requirements response."""

    valid: bool = Field(
        ...,
        description="Is password valid"
    )
    has_min_length: bool = Field(
        ...,
        description="Meets minimum length requirement"
    )
    has_uppercase: bool = Field(
        ...,
        description="Contains uppercase letters"
    )
    has_lowercase: bool = Field(
        ...,
        description="Contains lowercase letters"
    )
    has_numbers: bool = Field(
        ...,
        description="Contains numbers"
    )
    has_special_chars: bool = Field(
        ...,
        description="Contains special characters"
    )
    errors: list[str] = Field(
        default=[],
        description="List of validation errors"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "valid": False,
                "has_min_length": True,
                "has_uppercase": True,
                "has_lowercase": True,
                "has_numbers": True,
                "has_special_chars": False,
                "errors": ["Password must contain special characters"]
            }
        }


class AuthErrorResponse(BaseModel):
    """Authentication error response."""

    success: bool = Field(False, description="Operation success")
    error_code: str = Field(..., description="Error code for client handling")
    message: str = Field(..., description="Error message")
    details: Optional[dict] = Field(None, description="Additional error details")

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "success": False,
                "error_code": "INVALID_CREDENTIALS",
                "message": "Email or password is incorrect",
                "details": None
            }
        }


# ==================== INTERNAL SCHEMAS ====================

class TokenPayload(BaseModel):
    """JWT token payload schema (internal use)."""

    sub: int = Field(..., description="Subject (user ID)")
    exp: int = Field(..., description="Expiration time (unix timestamp)")
    iat: int = Field(..., description="Issued at (unix timestamp)")
    type: str = Field(default="access", description="Token type (access or refresh)")
    email: Optional[str] = Field(None, description="User email")
    roles: list[str] = Field(default=[], description="User roles")

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "sub": 1,
                "exp": 1702563600,
                "iat": 1702561800,
                "type": "access",
                "email": "user@ethioagri.org",
                "roles": ["DATA_ANALYST", "REGIONAL_MANAGER"]
            }
        }
