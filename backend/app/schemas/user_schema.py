"""
User Management Schemas

Pydantic schemas for user CRUD operations, user administration,
role assignment, and user listing with filtering.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ==================== ENUMS ====================

class UserStatusEnum(str, Enum):
    """User account status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    LOCKED = "locked"
    PENDING = "pending"


class SortDirectionEnum(str, Enum):
    """Sort direction for pagination."""

    ASC = "asc"
    DESC = "desc"


# ==================== REQUEST SCHEMAS ====================

class UserCreateRequest(BaseModel):
    """Request to create a new user (admin only)."""

    email: EmailStr = Field(..., description="User email address")
    first_name: str = Field(
        ..., min_length=1, max_length=100, description="First name"
    )
    last_name: str = Field(
        ..., min_length=1, max_length=100, description="Last name"
    )
    phone_number: Optional[str] = Field(
        None, max_length=20, description="Phone number"
    )
    organization_id: Optional[int] = Field(
        None, description="Organization ID for multi-tenancy"
    )
    role_ids: Optional[List[int]] = Field(
        None, description="List of role IDs to assign"
    )
    send_invitation: bool = Field(
        True, description="Send invitation email to user"
    )
    password: Optional[str] = Field(
        None, min_length=8, max_length=128, description="Initial password"
    )
    is_active: Optional[bool] = Field(
        None, description="Activate the account immediately"
    )

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name(cls, v):
        """Validate name contains only valid characters."""
        if not v.replace(" ", "").replace("-", "").isalpha():
            raise ValueError("Name must contain only letters, spaces, and hyphens")
        return v.strip()

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "phone_number": "+251911234567",
                "organization_id": 1,
                "role_ids": [2, 3],
                "send_invitation": True,
            }
        }


class UserUpdateRequest(BaseModel):
    """Request to update user details."""

    first_name: Optional[str] = Field(
        None, min_length=1, max_length=100, description="First name"
    )
    last_name: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Last name"
    )
    phone_number: Optional[str] = Field(
        None, max_length=20, description="Phone number"
    )
    organization_id: Optional[int] = Field(
        None, description="Organization ID"
    )

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name(cls, v):
        """Validate name contains only valid characters."""
        if v and not v.replace(" ", "").replace("-", "").isalpha():
            raise ValueError("Name must contain only letters, spaces, and hyphens")
        return v.strip() if v else v

    class Config:
        json_schema_extra = {
            "example": {
                "first_name": "Jane",
                "last_name": "Smith",
                "phone_number": "+251922334455",
                "organization_id": 2,
            }
        }


class UserAssignRolesRequest(BaseModel):
    """Request to assign roles to a user."""

    role_ids: List[int] = Field(
        ..., min_length=1, description="List of role IDs to assign"
    )
    replace_existing: bool = Field(
        False, description="Replace existing roles or add to them"
    )

    class Config:
        json_schema_extra = {
            "example": {"role_ids": [2, 3, 4], "replace_existing": True}
        }


class UserStatusUpdateRequest(BaseModel):
    """Request to update user account status."""

    is_active: Optional[bool] = Field(
        None, description="Activate or deactivate account"
    )
    is_locked: Optional[bool] = Field(
        None, description="Lock or unlock account"
    )
    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for status change"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "is_active": False,
                "is_locked": False,
                "reason": "Account no longer needed",
            }
        }


class UserListFilterRequest(BaseModel):
    """Request to list and filter users."""

    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(10, ge=5, le=100, description="Items per page")
    search: Optional[str] = Field(
        None, max_length=100, description="Search by email, name"
    )
    status: Optional[UserStatusEnum] = Field(None, description="Filter by status")
    role_id: Optional[int] = Field(None, description="Filter by role ID")
    organization_id: Optional[int] = Field(None, description="Filter by organization")
    sort_by: str = Field("created_at", description="Sort field")
    sort_direction: SortDirectionEnum = Field(
        SortDirectionEnum.DESC, description="Sort direction"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "page": 1,
                "page_size": 10,
                "search": "john",
                "status": "active",
                "role_id": 2,
                "organization_id": 1,
                "sort_by": "created_at",
                "sort_direction": "desc",
            }
        }


# ==================== RESPONSE SCHEMAS ====================

class RoleBasicResponse(BaseModel):
    """Basic role information in user response."""

    id: int
    name: str
    description: Optional[str]

    class Config:
        from_attributes = True


class UserBasicResponse(BaseModel):
    """Basic user information."""

    id: int
    email: str
    first_name: str
    last_name: str
    full_name: str

    class Config:
        from_attributes = True


class UserDetailResponse(BaseModel):
    """Detailed user information."""

    id: int
    email: str
    first_name: str
    last_name: str
    full_name: str
    phone_number: Optional[str]
    is_active: bool
    is_verified: bool
    is_locked: bool
    last_login: Optional[datetime]
    last_password_change: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]
    roles: List[RoleBasicResponse]
    organization_id: Optional[int]

    class Config:
        from_attributes = True


class UserCreateResponse(BaseModel):
    """Response after creating a user."""

    id: int
    email: str
    first_name: str
    last_name: str
    is_active: bool
    created_at: datetime
    message: str = "User created successfully"

    class Config:
        from_attributes = True


class UserUpdateResponse(BaseModel):
    """Response after updating a user."""

    id: int
    email: str
    first_name: str
    last_name: str
    updated_at: Optional[datetime]
    message: str = "User updated successfully"

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """Response for user list with pagination."""

    items: List[UserDetailResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool

    class Config:
        json_schema_extra = {
            "example": {
                "items": [
                    {
                        "id": 1,
                        "email": "admin@example.com",
                        "first_name": "Admin",
                        "last_name": "User",
                        "full_name": "Admin User",
                        "phone_number": "+251911234567",
                        "is_active": True,
                        "is_verified": True,
                        "is_locked": False,
                        "last_login": "2024-01-15T10:30:00",
                        "last_password_change": "2024-01-10T12:00:00",
                        "created_at": "2024-01-01T00:00:00",
                        "updated_at": "2024-01-15T14:30:00",
                        "roles": [
                            {
                                "id": 1,
                                "name": "super_admin",
                                "description": "Super Administrator",
                            }
                        ],
                        "organization_id": 1,
                    }
                ],
                "total": 25,
                "page": 1,
                "page_size": 10,
                "total_pages": 3,
                "has_next": True,
                "has_previous": False,
            }
        }


class UserRolesResponse(BaseModel):
    """Response after assigning roles to user."""

    id: int
    email: str
    full_name: str
    roles: List[RoleBasicResponse]
    message: str = "Roles assigned successfully"

    class Config:
        from_attributes = True


class UserStatusResponse(BaseModel):
    """Response after updating user status."""

    id: int
    email: str
    is_active: bool
    is_locked: bool
    message: str = "User status updated successfully"

    class Config:
        from_attributes = True


class UserDeleteResponse(BaseModel):
    """Response after deleting a user."""

    message: str = "User deleted successfully"
    user_id: int
    email: str


class UserBulkActionRequest(BaseModel):
    """Request for bulk user operations."""

    user_ids: List[int] = Field(..., min_length=1, description="List of user IDs")
    action: str = Field(..., description="Action to perform: activate, deactivate, lock, unlock")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for action")

    class Config:
        json_schema_extra = {
            "example": {
                "user_ids": [5, 6, 7],
                "action": "deactivate",
                "reason": "Team restructuring",
            }
        }


class UserBulkActionResponse(BaseModel):
    """Response for bulk user operations."""

    total_processed: int
    successful: int
    failed: int
    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "total_processed": 3,
                "successful": 3,
                "failed": 0,
                "message": "Bulk action completed successfully",
            }
        }


class UserActivityLogEntry(BaseModel):
    """Single activity log entry."""

    timestamp: datetime
    action: str
    details: Optional[str]
    ip_address: Optional[str]

    class Config:
        from_attributes = True


class UserActivityResponse(BaseModel):
    """Response for user activity log."""

    user_id: int
    email: str
    full_name: str
    activity_logs: List[UserActivityLogEntry]
    total_entries: int

    class Config:
        from_attributes = True
