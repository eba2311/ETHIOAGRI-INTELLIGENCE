"""
User Management Routes

API endpoints for user CRUD operations, user administration,
role assignment, and user listing with filtering.
"""

from fastapi import APIRouter, Depends, status, Header, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from app.database import get_db
from app.services.user_service import UserManagementService
from app.schemas.user_schema import (
    UserCreateRequest,
    UserUpdateRequest,
    UserAssignRolesRequest,
    UserStatusUpdateRequest,
    UserListFilterRequest,
    UserCreateResponse,
    UserUpdateResponse,
    UserDetailResponse,
    UserListResponse,
    UserRolesResponse,
    UserStatusResponse,
    UserDeleteResponse,
    UserBulkActionRequest,
    UserBulkActionResponse,
    UserActivityResponse,
)
from app.exceptions import (
    AuthenticationError,
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)
from app.utils.security import decode_token
from app.logging_config import get_logger
from app.config import settings
from math import ceil

logger = get_logger(__name__)

# Create router
router = APIRouter(
    prefix="/users",
    tags=["User Management"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Not Found"},
        422: {"description": "Validation Error"},
        500: {"description": "Internal Server Error"},
    },
)


# ==================== DEPENDENCY INJECTION ====================

def get_current_user_id(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> int:
    """
    Extract and validate current user ID from JWT token.

    Args:
        authorization: Authorization header value
        db: Database session

    Returns:
        User ID

    Raises:
        AuthenticationError: If token is invalid
    """
    if not authorization:
        raise AuthenticationError("Missing authorization header")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError("Invalid authorization header format")

    token = parts[1]

    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid token: missing user ID")
        return int(user_id)
    except Exception as e:
        logger.warning(f"Token validation failed: {str(e)}")
        raise AuthenticationError(f"Invalid token: {str(e)}")


def require_admin(
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> int:
    """
    Dependency to require admin role for endpoints.

    Args:
        current_user_id: Current user ID
        db: Database session

    Returns:
        User ID if authorized

    Raises:
        OperationNotAllowedError: If user is not admin
    """
    service = UserManagementService(db)
    
    try:
        user = service.get_user_by_id(current_user_id)
        # Check if user has admin role (you can customize this check)
        if not any(role.name.upper() in ["SUPER_ADMIN", "SYSTEM_ADMIN"] for role in user.roles):
            raise OperationNotAllowedError(
                "Admin access required"
            )
        return current_user_id
    except ResourceNotFoundError:
        raise OperationNotAllowedError("User not found")


# ==================== USER CRUD ENDPOINTS ====================

@router.post(
    "/",
    response_model=UserCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
    description="Create a new user account (admin only). User starts inactive until verified.",
)
def create_user(
    request: UserCreateRequest,
    current_user_id: int = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Create a new user account.

    **Required roles:** Admin, System Admin

    **Process:**
    1. Validate email uniqueness
    2. Create user account (inactive)
    3. Assign roles if provided
    4. Send invitation email (optional)

    **Request body:**
    - email: User email address
    - first_name: First name
    - last_name: Last name
    - phone_number: (optional) Phone number
    - organization_id: (optional) Organization for multi-tenancy
    - role_ids: (optional) List of role IDs to assign
    - send_invitation: (optional, default: True) Send invitation email

    **Returns:** Created user details
    """
    logger.info(f"User creation request for {request.email} by user {current_user_id}")

    service = UserManagementService(db)

    try:
        user = service.create_user(
            email=request.email,
            first_name=request.first_name,
            last_name=request.last_name,
            phone_number=request.phone_number,
            organization_id=request.organization_id,
            role_ids=request.role_ids,
            created_by_id=current_user_id,
            password=request.password,
            is_active=request.is_active,
        )

        if request.send_invitation:
            logger.info("User invitation requested for %s; email delivery is not configured", user.email)

        return UserCreateResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    except DuplicateRecordError as e:
        logger.warning(f"User creation failed - duplicate email: {request.email}")
        raise
    except (ValidationError, ResourceNotFoundError) as e:
        logger.warning(f"User creation failed: {str(e)}")
        raise


@router.get(
    "/{user_id}",
    response_model=UserDetailResponse,
    summary="Get user details",
    description="Get detailed information about a specific user.",
)
def get_user(
    user_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Get user details by ID.

    **Process:**
    1. Validate user exists
    2. Check permissions (users can view themselves, admins can view anyone)
    3. Return user details with roles

    **Returns:** User details including roles and account status
    """
    logger.debug(f"Fetching user details: {user_id} by user {current_user_id}")

    service = UserManagementService(db)

    try:
        user = service.get_user_by_id(user_id)

        # Check permissions: users can only view themselves unless they're admin
        if current_user_id != user_id:
            current_user = service.get_user_by_id(current_user_id)
            if not any(role.name.upper() in ["SUPER_ADMIN", "SYSTEM_ADMIN"] for role in current_user.roles):
                raise OperationNotAllowedError(
                    "You can only view your own profile"
                )

        return UserDetailResponse.from_orm(user)

    except ResourceNotFoundError as e:
        logger.warning(f"User not found: {user_id}")
        raise


@router.put(
    "/{user_id}",
    response_model=UserUpdateResponse,
    summary="Update user details",
    description="Update user profile information.",
)
def update_user(
    user_id: int,
    request: UserUpdateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Update user details.

    **Process:**
    1. Validate user exists
    2. Check permissions
    3. Update provided fields
    4. Return updated user details

    **Request body:**
    - first_name: (optional) New first name
    - last_name: (optional) New last name
    - phone_number: (optional) New phone number
    - organization_id: (optional) New organization ID

    **Returns:** Updated user details
    """
    logger.info(f"User update request for user {user_id} by user {current_user_id}")

    service = UserManagementService(db)

    try:
        # Check permissions
        if current_user_id != user_id:
            current_user = service.get_user_by_id(current_user_id)
            if not any(role.name in ["super_admin", "system_admin"] for role in current_user.roles):
                raise OperationNotAllowedError(
                    "You can only update your own profile"
                )

        user = service.update_user(
            user_id=user_id,
            first_name=request.first_name,
            last_name=request.last_name,
            phone_number=request.phone_number,
            organization_id=request.organization_id,
            updated_by_id=current_user_id,
        )

        return UserUpdateResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            updated_at=user.updated_at,
        )

    except (ResourceNotFoundError, ValidationError, OperationNotAllowedError) as e:
        logger.warning(f"User update failed: {str(e)}")
        raise


@router.delete(
    "/{user_id}",
    response_model=UserDeleteResponse,
    summary="Delete a user",
    description="Delete (deactivate) a user account.",
)
def delete_user(
    user_id: int,
    current_user_id: int = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Delete a user account.

    **Required roles:** Admin, System Admin

    **Process:**
    1. Validate user exists
    2. Prevent self-deletion
    3. Soft delete: deactivate and lock account
    4. Preserve audit trail

    **Returns:** Deletion confirmation
    """
    logger.info(f"User deletion request for user {user_id} by user {current_user_id}")

    service = UserManagementService(db)

    try:
        user = service.get_user_by_id(user_id)
        email = user.email

        service.delete_user(user_id, current_user_id)

        return UserDeleteResponse(
            user_id=user_id,
            email=email,
        )

    except (ResourceNotFoundError, OperationNotAllowedError) as e:
        logger.warning(f"User deletion failed: {str(e)}")
        raise


# ==================== USER LISTING & FILTERING ====================

@router.get(
    "/",
    response_model=UserListResponse,
    summary="List users with filtering",
    description="List users with filtering, search, and pagination.",
)
def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=5, le=100, description="Items per page"),
    search: Optional[str] = Query(None, max_length=100, description="Search by email or name"),
    status: Optional[str] = Query(None, description="Filter by status: active, inactive, locked, pending"),
    role_id: Optional[int] = Query(None, description="Filter by role ID"),
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    sort_by: str = Query("created_at", description="Sort field"),
    sort_direction: str = Query("desc", description="Sort direction: asc or desc"),
    current_user_id: int = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    List users with filtering and pagination.

    **Required roles:** Admin, System Admin

    **Query parameters:**
    - page: Page number (default: 1)
    - page_size: Items per page (default: 10, max: 100)
    - search: Search by email, first name, or last name
    - status: Filter by status (active, inactive, locked, pending)
    - role_id: Filter by role ID
    - organization_id: Filter by organization ID
    - sort_by: Sort field (default: created_at)
    - sort_direction: Sort direction (asc or desc, default: desc)

    **Returns:** Paginated user list with total count
    """
    logger.debug(f"Listing users with filters by user {current_user_id}")

    service = UserManagementService(db)

    try:
        users, total_count = service.list_users(
            page=page,
            page_size=page_size,
            search=search,
            status=status,
            role_id=role_id,
            organization_id=organization_id,
            sort_by=sort_by,
            sort_direction=sort_direction,
        )

        total_pages = ceil(total_count / page_size) if total_count > 0 else 1

        return UserListResponse(
            items=[UserDetailResponse.from_orm(user) for user in users],
            total=total_count,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )

    except ValidationError as e:
        logger.warning(f"User listing failed: {str(e)}")
        raise


# ==================== ROLE MANAGEMENT ENDPOINTS ====================

@router.post(
    "/{user_id}/roles",
    response_model=UserRolesResponse,
    summary="Assign roles to user",
    description="Assign one or more roles to a user.",
)
def assign_roles(
    user_id: int,
    request: UserAssignRolesRequest,
    current_user_id: int = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Assign roles to a user.

    **Required roles:** Admin, System Admin

    **Process:**
    1. Validate user and roles exist
    2. Optionally replace existing roles or add to them
    3. Update user's role assignments

    **Request body:**
    - role_ids: List of role IDs to assign
    - replace_existing: (optional, default: False) Replace existing roles or add to them

    **Returns:** Updated user with assigned roles
    """
    logger.info(f"Assigning roles to user {user_id}: {request.role_ids}")

    service = UserManagementService(db)

    try:
        user = service.assign_roles(
            user_id=user_id,
            role_ids=request.role_ids,
            replace_existing=request.replace_existing,
        )

        return UserRolesResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            roles=[
                {
                    "id": role.id,
                    "name": role.name,
                    "description": role.description,
                }
                for role in user.roles
            ],
        )

    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Role assignment failed: {str(e)}")
        raise


@router.delete(
    "/{user_id}/roles/{role_id}",
    response_model=UserRolesResponse,
    summary="Remove role from user",
    description="Remove a specific role from a user.",
)
def remove_role(
    user_id: int,
    role_id: int,
    current_user_id: int = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Remove a role from a user.

    **Required roles:** Admin, System Admin

    **Process:**
    1. Validate user and role exist
    2. Ensure user has at least one role remaining
    3. Remove the role

    **Returns:** Updated user with remaining roles
    """
    logger.info(f"Removing role {role_id} from user {user_id}")

    service = UserManagementService(db)

    try:
        user = service.remove_role(user_id, role_id)

        return UserRolesResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            roles=[
                {
                    "id": role.id,
                    "name": role.name,
                    "description": role.description,
                }
                for role in user.roles
            ],
        )

    except (ResourceNotFoundError, ValidationError, OperationNotAllowedError) as e:
        logger.warning(f"Role removal failed: {str(e)}")
        raise


# ==================== ACCOUNT STATUS ENDPOINTS ====================

@router.patch(
    "/{user_id}/status",
    response_model=UserStatusResponse,
    summary="Update user account status",
    description="Activate, deactivate, lock, or unlock a user account.",
)
def update_user_status(
    user_id: int,
    request: UserStatusUpdateRequest,
    current_user_id: int = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Update user account status.

    **Required roles:** Admin, System Admin

    **Process:**
    1. Validate user exists
    2. Update status (is_active, is_locked)
    3. Log the status change

    **Request body:**
    - is_active: (optional) Activate (True) or deactivate (False)
    - is_locked: (optional) Lock (True) or unlock (False)
    - reason: (optional) Reason for status change

    **Returns:** Updated user status
    """
    logger.info(f"Updating status for user {user_id}")

    service = UserManagementService(db)

    try:
        user = service.update_user_status(
            user_id=user_id,
            is_active=request.is_active,
            is_locked=request.is_locked,
        )

        return UserStatusResponse(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            is_locked=user.is_locked,
        )

    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Status update failed: {str(e)}")
        raise


@router.post(
    "/bulk/update-status",
    response_model=UserBulkActionResponse,
    summary="Bulk update user statuses",
    description="Perform bulk status update on multiple users.",
)
def bulk_update_status(
    request: UserBulkActionRequest,
    current_user_id: int = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Perform bulk status update on multiple users.

    **Required roles:** Admin, System Admin

    **Process:**
    1. Validate user IDs
    2. Update status for each user
    3. Return operation results

    **Request body:**
    - user_ids: List of user IDs
    - action: Action to perform (activate, deactivate, lock, unlock)
    - reason: (optional) Reason for action

    **Returns:** Operation results with success/failure counts
    """
    logger.info(f"Bulk status update for {len(request.user_ids)} users, action: {request.action}")

    service = UserManagementService(db)

    try:
        # Map action to parameters
        action_map = {
            "activate": {"is_active": True, "is_locked": False},
            "deactivate": {"is_active": False, "is_locked": False},
            "lock": {"is_locked": True},
            "unlock": {"is_locked": False},
        }

        if request.action not in action_map:
            raise ValidationError(
                f"Invalid action: {request.action}. Must be one of: {', '.join(action_map.keys())}"
            )

        action_params = action_map[request.action]

        result = service.bulk_update_user_status(
            user_ids=request.user_ids,
            **action_params,
        )

        return UserBulkActionResponse(
            total_processed=result["total_processed"],
            successful=result["successful"],
            failed=result["failed"],
            message=f"Bulk action '{request.action}' completed: {result['successful']} successful, {result['failed']} failed",
        )

    except ValidationError as e:
        logger.warning(f"Bulk update failed: {str(e)}")
        raise


# ==================== USER PERMISSIONS ENDPOINTS ====================

@router.get(
    "/{user_id}/permissions",
    summary="Get user permissions",
    description="Get all permissions for a user (from all assigned roles).",
)
def get_user_permissions(
    user_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Get all permissions for a user.

    **Process:**
    1. Fetch user
    2. Collect permissions from all assigned roles
    3. Return unique permission list

    **Returns:** List of permission names
    """
    logger.debug(f"Fetching permissions for user {user_id}")

    service = UserManagementService(db)

    try:
        # Check permissions
        if current_user_id != user_id:
            current_user = service.get_user_by_id(current_user_id)
            if not any(role.name in ["super_admin", "system_admin"] for role in current_user.roles):
                raise OperationNotAllowedError(
                    "You can only view your own permissions"
                )

        permissions = service.get_user_permissions(user_id)

        return {
            "user_id": user_id,
            "permissions": permissions,
            "total": len(permissions),
        }

    except ResourceNotFoundError as e:
        logger.warning(f"User not found: {user_id}")
        raise
