"""
Authentication Service

Comprehensive authentication logic including login, registration,
password management, and token handling.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.user import User
from app.models.role import Role, Permission
from app.utils.security import (
    hash_password,
    verify_password,
    validate_password_requirements,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password_reset_token,
    generate_password_reset_token,
)
from app.utils.constants import ROLE_SUPER_ADMIN, ROLE_SYSTEM_ADMIN
from app.exceptions import (
    AuthenticationError,
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)
from app.logging_config import get_logger
from app.config import settings

logger = get_logger(__name__)


class AuthenticationService:
    """
    Comprehensive authentication service.

    Handles:
    - User login and authentication
    - User registration (admin-only)
    - Password management (change, reset)
    - Token generation and validation
    - Account status management
    """

    def __init__(self, db: Session):
        """
        Initialize authentication service.

        Args:
            db: Database session
        """
        self.db = db

    # ==================== LOGIN & AUTHENTICATION ====================

    def authenticate_user(
        self,
        email: str,
        password: str,
        ip_address: Optional[str] = None,
    ) -> Tuple[User, Dict[str, str]]:
        """
        Authenticate user with email and password.

        Args:
            email: User email
            password: User password (plain text)
            ip_address: IP address for audit logging

        Returns:
            Tuple of (User object, tokens dictionary)

        Raises:
            AuthenticationError: If authentication fails
            OperationNotAllowedError: If account is locked or inactive
        """
        logger.info(f"Authentication attempt for email: {email}")

        # Find user by email
        user = self.db.query(User).filter(User.email == email.lower()).first()

        if not user:
            logger.warning(f"Authentication failed: User not found - {email}")
            raise AuthenticationError("Email or password is incorrect")

        # Check if account is locked
        if user.is_locked:
            logger.warning(f"Authentication failed: Account locked - {email}")
            raise OperationNotAllowedError("Account is locked")

        # Check if account is active
        if not user.is_active:
            logger.warning(f"Authentication failed: Account inactive - {email}")
            raise OperationNotAllowedError("Account is not active")

        # Verify password
        if not verify_password(password, user.hashed_password):
            logger.warning(f"Authentication failed: Invalid password - {email}")
            raise AuthenticationError("Email or password is incorrect")

        # Generate tokens
        try:
            tokens = self._generate_tokens(user)
            logger.info(f"Authentication successful: {email}")

            # Update last login
            user.last_login = datetime.utcnow()
            self.db.commit()

            return user, tokens
        except Exception as e:
            logger.error(f"Token generation failed: {e}")
            raise AuthenticationError("Token generation failed")

    def register_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        created_by_user_id: int,
        phone_number: Optional[str] = None,
        organization_id: Optional[int] = None,
        roles: Optional[list] = None,
    ) -> User:
        """
        Register a new user (admin-only operation).

        Args:
            email: User email (must be unique)
            password: User password (will be hashed)
            first_name: User first name
            last_name: User last name
            created_by_user_id: ID of admin creating the user
            phone_number: Optional phone number
            organization_id: Optional organization assignment
            roles: Optional list of role names to assign

        Returns:
            Created User object

        Raises:
            ValidationError: If validation fails
            DuplicateRecordError: If email already exists
        """
        logger.info(f"User registration attempt: {email}")

        # Normalize email
        email = email.lower().strip()

        # Check if user already exists
        existing_user = self.db.query(User).filter(User.email == email).first()
        if existing_user:
            logger.warning(f"Registration failed: Email already exists - {email}")
            raise DuplicateRecordError("User", email)

        # Validate password requirements
        password_validation = validate_password_requirements(password)
        if not password_validation["valid"]:
            logger.warning(f"Registration failed: Password doesn't meet requirements - {email}")
            errors = []
            if not password_validation.get("has_min_length"):
                errors.append(f"Password must be at least {settings.password_min_length} characters")
            if settings.password_require_uppercase and not password_validation.get("has_uppercase"):
                errors.append("Password must contain uppercase letters")
            if settings.password_require_lowercase and not password_validation.get("has_lowercase"):
                errors.append("Password must contain lowercase letters")
            if settings.password_require_numbers and not password_validation.get("has_numbers"):
                errors.append("Password must contain numbers")
            if settings.password_require_special_chars and not password_validation.get("has_special_chars"):
                errors.append("Password must contain special characters")
            raise ValidationError("; ".join(errors), "password")

        # Hash password
        hashed_password = hash_password(password)

        # Create user
        try:
            user = User(
                email=email,
                first_name=first_name.strip(),
                last_name=last_name.strip(),
                hashed_password=hashed_password,
                phone_number=phone_number,
                organization_id=organization_id,
                created_by=created_by_user_id,
                is_active=True,  # New users are active by default
                is_verified=False,  # Email verification can be implemented
            )

            self.db.add(user)
            self.db.flush()  # Flush to get the user ID

            # Assign roles if provided
            if roles:
                self._assign_roles_to_user(user, roles)

            self.db.commit()
            logger.info(f"User registered successfully: {email}")
            return user

        except Exception as e:
            self.db.rollback()
            logger.error(f"User registration failed: {e}")
            raise

    # ==================== PASSWORD MANAGEMENT ====================

    def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> None:
        """
        Change user password.

        Args:
            user_id: User ID
            current_password: Current password for verification
            new_password: New password

        Raises:
            ResourceNotFoundError: If user not found
            AuthenticationError: If current password is wrong
            ValidationError: If new password doesn't meet requirements
        """
        logger.info(f"Password change requested for user: {user_id}")

        # Find user
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.warning(f"Password change failed: User not found - {user_id}")
            raise ResourceNotFoundError("User", str(user_id))

        # Verify current password
        if not verify_password(current_password, user.hashed_password):
            logger.warning(f"Password change failed: Invalid current password - {user_id}")
            raise AuthenticationError("Current password is incorrect")

        # Validate new password
        password_validation = validate_password_requirements(new_password)
        if not password_validation["valid"]:
            logger.warning(f"Password change failed: New password doesn't meet requirements - {user_id}")
            raise ValidationError("New password doesn't meet complexity requirements", "new_password")

        # Hash and update password
        try:
            user.hashed_password = hash_password(new_password)
            user.last_password_change = datetime.utcnow()
            user.updated_at = datetime.utcnow()
            self.db.commit()
            logger.info(f"Password changed successfully for user: {user_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Password change failed: {e}")
            raise

    def request_password_reset(self, email: str) -> str:
        """
        Request password reset (send reset token via email).

        Args:
            email: User email

        Returns:
            Password reset token

        Raises:
            ResourceNotFoundError: If email not found
        """
        logger.info(f"Password reset requested for email: {email}")

        # Find user
        user = self.db.query(User).filter(
            User.email == email.lower()
        ).first()

        if not user:
            # Don't reveal if email exists or not
            logger.warning(f"Password reset requested for non-existent email: {email}")
            # Return success anyway (security best practice)
            return None

        # Generate reset token
        reset_token = generate_password_reset_token(user.id)

        logger.info(f"Password reset token generated for user: {email}")

        # Note: In production, send email with reset link
        # Email would contain: https://app.ethioagri.org/reset-password?token={reset_token}

        return reset_token

    def reset_password(
        self,
        token: str,
        new_password: str,
    ) -> User:
        """
        Reset password using reset token.

        Args:
            token: Password reset token
            new_password: New password

        Returns:
            User object

        Raises:
            AuthenticationError: If token is invalid or expired
            ValidationError: If new password doesn't meet requirements
        """
        logger.info("Password reset attempt with token")

        # Verify token and get user ID
        user_id = verify_password_reset_token(token)
        if not user_id:
            logger.warning("Password reset failed: Invalid or expired token")
            raise AuthenticationError("Password reset token is invalid or expired")

        # Find user
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.warning(f"Password reset failed: User not found - {user_id}")
            raise ResourceNotFoundError("User", str(user_id))

        # Validate new password
        password_validation = validate_password_requirements(new_password)
        if not password_validation["valid"]:
            logger.warning(f"Password reset failed: Password doesn't meet requirements - {user_id}")
            raise ValidationError("Password doesn't meet complexity requirements", "new_password")

        # Update password
        try:
            user.hashed_password = hash_password(new_password)
            user.last_password_change = datetime.utcnow()
            user.updated_at = datetime.utcnow()
            self.db.commit()
            logger.info(f"Password reset successful for user: {user_id}")
            return user
        except Exception as e:
            self.db.rollback()
            logger.error(f"Password reset failed: {e}")
            raise

    # ==================== TOKEN MANAGEMENT ====================

    def _generate_tokens(
        self,
        user: User,
        additional_claims: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """
        Generate access and refresh tokens for user.

        Args:
            user: User object
            additional_claims: Additional JWT claims

        Returns:
            Dictionary with access_token and refresh_token

        Raises:
            Exception: If token generation fails
        """
        # Build token data
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "roles": user.role_names,
        }

        # Add additional claims if provided
        if additional_claims:
            token_data.update(additional_claims)

        # Generate tokens
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        # Calculate expiration
        expires_in = settings.access_token_expire_minutes * 60

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": expires_in,
        }

    def refresh_access_token(self, refresh_token: str) -> Dict[str, str]:
        """
        Generate new access token using refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            Dictionary with new access_token and updated refresh_token

        Raises:
            AuthenticationError: If refresh token is invalid
        """
        logger.info("Access token refresh attempt")

        try:
            # Decode refresh token
            payload = decode_token(refresh_token)

            # Verify token type
            if payload.get("type") != "refresh":
                logger.warning("Token refresh failed: Invalid token type")
                raise AuthenticationError("Invalid refresh token")

            user_id = payload.get("sub")
            if not user_id:
                logger.warning("Token refresh failed: No user ID in token")
                raise AuthenticationError("Invalid refresh token")

            # Find user
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.warning(f"Token refresh failed: User not found - {user_id}")
                raise ResourceNotFoundError("User", str(user_id))

            # Generate new tokens
            tokens = self._generate_tokens(user)
            logger.info(f"Access token refreshed for user: {user_id}")
            return tokens

        except Exception as e:
            logger.error(f"Token refresh failed: {e}")
            raise AuthenticationError("Token refresh failed")

    def validate_token(self, token: str) -> Dict[str, Any]:
        """
        Validate JWT token and return payload.

        Args:
            token: JWT token to validate

        Returns:
            Token payload

        Raises:
            AuthenticationError: If token is invalid or expired
        """
        try:
            payload = decode_token(token)
            return payload
        except Exception as e:
            logger.warning(f"Token validation failed: {e}")
            raise AuthenticationError("Invalid or expired token")

    # ==================== ACCOUNT MANAGEMENT ====================

    def lock_account(self, user_id: int, reason: str = None) -> None:
        """
        Lock user account.

        Args:
            user_id: User ID
            reason: Reason for locking

        Raises:
            ResourceNotFoundError: If user not found
        """
        logger.info(f"Locking account for user: {user_id}")

        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ResourceNotFoundError("User", str(user_id))

        try:
            user.is_locked = True
            user.updated_at = datetime.utcnow()
            self.db.commit()
            logger.info(f"Account locked for user: {user_id}. Reason: {reason}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to lock account: {e}")
            raise

    def unlock_account(self, user_id: int) -> None:
        """
        Unlock user account.

        Args:
            user_id: User ID

        Raises:
            ResourceNotFoundError: If user not found
        """
        logger.info(f"Unlocking account for user: {user_id}")

        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ResourceNotFoundError("User", str(user_id))

        try:
            user.is_locked = False
            user.updated_at = datetime.utcnow()
            self.db.commit()
            logger.info(f"Account unlocked for user: {user_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to unlock account: {e}")
            raise

    def deactivate_account(self, user_id: int) -> None:
        """
        Deactivate user account.

        Args:
            user_id: User ID

        Raises:
            ResourceNotFoundError: If user not found
        """
        logger.info(f"Deactivating account for user: {user_id}")

        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ResourceNotFoundError("User", str(user_id))

        try:
            user.is_active = False
            user.updated_at = datetime.utcnow()
            self.db.commit()
            logger.info(f"Account deactivated for user: {user_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to deactivate account: {e}")
            raise

    def activate_account(self, user_id: int) -> None:
        """
        Activate user account.

        Args:
            user_id: User ID

        Raises:
            ResourceNotFoundError: If user not found
        """
        logger.info(f"Activating account for user: {user_id}")

        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ResourceNotFoundError("User", str(user_id))

        try:
            user.is_active = True
            user.updated_at = datetime.utcnow()
            self.db.commit()
            logger.info(f"Account activated for user: {user_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to activate account: {e}")
            raise

    # ==================== ROLE & PERMISSION MANAGEMENT ====================

    def _assign_roles_to_user(self, user: User, role_names: list) -> None:
        """
        Assign roles to user.

        Args:
            user: User object
            role_names: List of role names
        """
        for role_name in role_names:
            role = self.db.query(Role).filter(
                Role.name == role_name
            ).first()

            if role and role not in user.roles:
                user.roles.append(role)
                logger.info(f"Role {role_name} assigned to user {user.id}")

    def get_user_permissions(self, user_id: int) -> list:
        """
        Get all permissions for user through roles.

        Args:
            user_id: User ID

        Returns:
            List of permission names

        Raises:
            ResourceNotFoundError: If user not found
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ResourceNotFoundError("User", str(user_id))

        permissions = set()
        for role in user.roles:
            for permission in role.permissions:
                permissions.add(permission.name)

        return sorted(list(permissions))

    def has_permission(self, user_id: int, permission_name: str) -> bool:
        """
        Check if user has specific permission.

        Args:
            user_id: User ID
            permission_name: Permission name

        Returns:
            True if user has permission, False otherwise
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return False

        return user.has_permission(permission_name)

    def has_role(self, user_id: int, role_name: str) -> bool:
        """
        Check if user has specific role.

        Args:
            user_id: User ID
            role_name: Role name

        Returns:
            True if user has role, False otherwise
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return False

        return user.has_role(role_name)
