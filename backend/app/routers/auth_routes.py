"""
Authentication Routes

API endpoints for user authentication, login, password management,
and token handling.
"""

from fastapi import APIRouter, Depends, status, Header
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.services.auth_service import AuthenticationService
from app.schemas.auth_schema import (
    UserLoginRequest,
    UserRegisterRequest,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    RefreshTokenRequest,
    LoginResponse,
    TokenResponse,
    AuthSuccessResponse,
    PasswordValidationResponse,
    AuthErrorResponse,
    UserDetailResponse,
)
from app.exceptions import (
    AuthenticationError,
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)
from app.utils.security import decode_token, validate_password_requirements
from app.logging_config import get_logger
from app.config import settings

logger = get_logger(__name__)

# Create router
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    responses={
        401: {"description": "Unauthorized"},
        422: {"description": "Validation Error"},
        500: {"description": "Internal Server Error"},
    },
)


def _user_to_response(user) -> UserDetailResponse:
    """Build a UserDetailResponse from ORM user safely."""
    roles = []
    permissions = set()
    for role in (user.roles or []):
        roles.append({"id": role.id, "name": role.name})
        for perm in (getattr(role, "permissions", None) or []):
            permissions.add(perm.name)
    return UserDetailResponse(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        is_active=user.is_active,
        is_verified=user.is_verified,
        phone_number=user.phone_number,
        created_at=user.created_at,
        last_login=user.last_login,
        roles=roles,
        permissions=sorted(permissions),
        organization_id=user.organization_id,
        is_locked=user.is_locked,
        last_password_change=user.last_password_change,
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

    # Extract token from "Bearer <token>"
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError("Invalid authorization header format")

    token = parts[1]

    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid token")
        return user_id
    except Exception as e:
        logger.warning(f"Token validation failed: {e}")
        raise AuthenticationError("Invalid or expired token")


# ==================== PUBLIC ENDPOINTS ====================

@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="User Login",
    description="Authenticate user with email and password. Returns access and refresh tokens.",
)
async def login(
    request: UserLoginRequest,
    db: Session = Depends(get_db),
):
    """
    User login endpoint.

    **Request Body:**
    - `email`: User email address
    - `password`: User password

    **Response:**
    - `user`: User information and permissions
    - `tokens`: Access and refresh tokens

    **Errors:**
    - 401: Invalid credentials
    - 400: Account locked or inactive
    - 422: Validation error
    """
    try:
        auth_service = AuthenticationService(db)
        user, tokens = auth_service.authenticate_user(
            email=request.email,
            password=request.password,
        )

        return LoginResponse(
            user=_user_to_response(user),
            tokens=TokenResponse(**tokens),
        )

    except (AuthenticationError, OperationNotAllowedError) as e:
        logger.warning(f"Login failed: {e.message}")
        raise
    except Exception as e:
        logger.error(f"Login endpoint error: {e}")
        raise


@router.post(
    "/register",
    response_model=UserDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register New User (Admin Only)",
    description="Create a new user account. Requires admin privileges.",
)
async def register(
    request: UserRegisterRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    User registration endpoint (admin-only).

    **Authorization:** Requires admin privileges

    **Request Body:**
    - `email`: Unique email address
    - `first_name`: User first name
    - `last_name`: User last name
    - `phone_number`: Optional phone number
    - `roles`: List of roles to assign
    - `organization_id`: Optional organization

    **Response:** New user information

    **Errors:**
    - 401: Unauthorized (not admin)
    - 409: Email already exists
    - 422: Validation error
    """
    try:
        auth_service = AuthenticationService(db)

        # Verify current user is admin
        if not auth_service.has_role(current_user_id, "SUPER_ADMIN"):
            logger.warning(f"Registration denied: User {current_user_id} is not admin")
            raise AuthenticationError("Only administrators can register users")

        # Register user
        user = auth_service.register_user(
            email=request.email,
            password="TempPassword123!",  # Initial temporary password
            first_name=request.first_name,
            last_name=request.last_name,
            created_by_user_id=current_user_id,
            phone_number=request.phone_number,
            organization_id=request.organization_id,
            roles=request.roles,
        )

        logger.info(f"New user registered: {request.email}")
        return _user_to_response(user)

    except (AuthenticationError, DuplicateRecordError, ValidationError) as e:
        logger.warning(f"Registration failed: {e.message}")
        raise
    except Exception as e:
        logger.error(f"Registration endpoint error: {e}")
        raise


@router.post(
    "/forgot-password",
    response_model=AuthSuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Request Password Reset",
    description="Request a password reset token. Email with reset link will be sent.",
)
async def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    """
    Forgot password request endpoint.

    **Request Body:**
    - `email`: User email address

    **Response:** Success message (always returns success for security)

    **Note:** Password reset token is sent via email.
    """
    try:
        auth_service = AuthenticationService(db)
        auth_service.request_password_reset(email=request.email)

        return AuthSuccessResponse(
            success=True,
            message="If an account exists with that email, a password reset link will be sent.",
            data=None,
        )

    except Exception as e:
        logger.error(f"Forgot password endpoint error: {e}")
        # Always return success for security (don't reveal if email exists)
        return AuthSuccessResponse(
            success=True,
            message="If an account exists with that email, a password reset link will be sent.",
            data=None,
        )


@router.post(
    "/reset-password",
    response_model=AuthSuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset Password",
    description="Reset password using reset token from email.",
)
async def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    """
    Reset password endpoint.

    **Request Body:**
    - `token`: Password reset token from email
    - `new_password`: New password
    - `confirm_password`: Confirm new password

    **Response:** Success message

    **Errors:**
    - 401: Invalid or expired token
    - 422: Password doesn't meet requirements
    """
    try:
        auth_service = AuthenticationService(db)
        auth_service.reset_password(
            token=request.token,
            new_password=request.new_password,
        )

        return AuthSuccessResponse(
            success=True,
            message="Password reset successful. Please login with your new password.",
            data=None,
        )

    except (AuthenticationError, ValidationError) as e:
        logger.warning(f"Password reset failed: {e.message}")
        raise
    except Exception as e:
        logger.error(f"Password reset endpoint error: {e}")
        raise


@router.post(
    "/refresh-token",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh Access Token",
    description="Generate new access token using refresh token.",
)
async def refresh_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    """
    Refresh token endpoint.

    **Request Body:**
    - `refresh_token`: Valid refresh token

    **Response:** New access token and refresh token

    **Errors:**
    - 401: Invalid or expired refresh token
    """
    try:
        auth_service = AuthenticationService(db)
        tokens = auth_service.refresh_access_token(request.refresh_token)

        return TokenResponse(**tokens)

    except AuthenticationError as e:
        logger.warning(f"Token refresh failed: {e.message}")
        raise
    except Exception as e:
        logger.error(f"Token refresh endpoint error: {e}")
        raise


# ==================== AUTHENTICATED ENDPOINTS ====================

@router.post(
    "/logout",
    response_model=AuthSuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="User Logout",
    description="Logout user. Token becomes invalid.",
)
async def logout(
    authorization: Optional[str] = Header(None),
    current_user_id: int = Depends(get_current_user_id),
):
    """
    Logout endpoint.

    **Authorization:** Required

    **Response:** Success message

    **Note:** Client should delete stored tokens and clear session.
    """
    logger.info(f"User logged out: {current_user_id}")

    return AuthSuccessResponse(
        success=True,
        message="Logged out successfully. Please clear your tokens and session.",
        data=None,
    )


@router.post(
    "/change-password",
    response_model=AuthSuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Change Password",
    description="Change user password with current password verification.",
)
async def change_password(
    request: ChangePasswordRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Change password endpoint.

    **Authorization:** Required

    **Request Body:**
    - `current_password`: Current password for verification
    - `new_password`: New password
    - `confirm_password`: Confirm new password

    **Response:** Success message

    **Errors:**
    - 401: Unauthorized or invalid current password
    - 422: Password doesn't meet requirements
    """
    try:
        auth_service = AuthenticationService(db)
        auth_service.change_password(
            user_id=current_user_id,
            current_password=request.current_password,
            new_password=request.new_password,
        )

        logger.info(f"Password changed for user: {current_user_id}")

        return AuthSuccessResponse(
            success=True,
            message="Password changed successfully.",
            data=None,
        )

    except (AuthenticationError, ValidationError) as e:
        logger.warning(f"Password change failed: {e.message}")
        raise
    except Exception as e:
        logger.error(f"Password change endpoint error: {e}")
        raise


@router.get(
    "/validate-password",
    response_model=PasswordValidationResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate Password",
    description="Check if password meets complexity requirements.",
)
async def validate_password(
    password: str,
):
    """
    Validate password endpoint.

    **Query Parameters:**
    - `password`: Password to validate

    **Response:** Validation result with requirements breakdown

    **Note:** This endpoint doesn't require authentication.
    """
    validation_result = validate_password_requirements(password)

    errors = []
    if not validation_result.get("has_min_length"):
        errors.append(f"Password must be at least {settings.password_min_length} characters")
    if settings.password_require_uppercase and not validation_result.get("has_uppercase"):
        errors.append("Password must contain uppercase letters")
    if settings.password_require_lowercase and not validation_result.get("has_lowercase"):
        errors.append("Password must contain lowercase letters")
    if settings.password_require_numbers and not validation_result.get("has_numbers"):
        errors.append("Password must contain numbers")
    if settings.password_require_special_chars and not validation_result.get("has_special_chars"):
        errors.append("Password must contain special characters")

    return PasswordValidationResponse(
        valid=validation_result.get("valid", False),
        has_min_length=validation_result.get("has_min_length", False),
        has_uppercase=validation_result.get("has_uppercase", False),
        has_lowercase=validation_result.get("has_lowercase", False),
        has_numbers=validation_result.get("has_numbers", False),
        has_special_chars=validation_result.get("has_special_chars", False),
        errors=errors,
    )


@router.get(
    "/me",
    response_model=UserDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Current User",
    description="Get authenticated user information.",
)
async def get_current_user(
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Get current user endpoint.

    **Authorization:** Required

    **Response:** Current user information with roles and permissions

    **Errors:**
    - 401: Unauthorized
    - 404: User not found
    """
    try:
        from app.models.user import User

        user = db.query(User).filter(User.id == current_user_id).first()
        if not user:
            raise ResourceNotFoundError("User", str(current_user_id))

        return _user_to_response(user)

    except ResourceNotFoundError:
        raise
    except Exception as e:
        logger.error(f"Get current user endpoint error: {e}")
        raise


# ==================== ERROR HANDLERS ====================

@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Auth Service Health",
    description="Check authentication service health.",
)
async def auth_health():
    """
    Authentication service health check.

    **Response:** Service status
    """
    return {
        "status": "healthy",
        "service": "authentication",
        "version": "1.0.0",
    }
