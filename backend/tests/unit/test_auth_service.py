"""
Authentication Service Unit Tests

Tests for authentication business logic without HTTP layer.
"""

import pytest
from datetime import datetime

from app.services.auth_service import AuthenticationService
from app.models.user import User
from app.models.role import Role, Permission
from app.exceptions import (
    AuthenticationError,
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)


class TestUserAuthentication:
    """Test user authentication."""

    def test_successful_login(self, db, create_test_user, test_user_data):
        """Test successful user login."""
        # Create test user
        create_test_user(**test_user_data)

        # Attempt login
        auth_service = AuthenticationService(db)
        user, tokens = auth_service.authenticate_user(
            email=test_user_data["email"],
            password=test_user_data["password"],
        )

        # Verify results
        assert user.email == test_user_data["email"]
        assert "access_token" in tokens
        assert "refresh_token" in tokens
        assert tokens["token_type"] == "bearer"
        assert user.last_login is not None

    def test_login_with_invalid_email(self, db):
        """Test login with non-existent email."""
        auth_service = AuthenticationService(db)

        with pytest.raises(AuthenticationError):
            auth_service.authenticate_user(
                email="nonexistent@ethioagri.org",
                password="SomePassword123!",
            )

    def test_login_with_invalid_password(self, db, create_test_user, test_user_data):
        """Test login with incorrect password."""
        create_test_user(**test_user_data)

        auth_service = AuthenticationService(db)

        with pytest.raises(AuthenticationError):
            auth_service.authenticate_user(
                email=test_user_data["email"],
                password="WrongPassword123!",
            )

    def test_login_with_locked_account(self, db, create_test_user, test_user_data):
        """Test login with locked account."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)
        auth_service.lock_account(user.id)

        with pytest.raises(OperationNotAllowedError):
            auth_service.authenticate_user(
                email=test_user_data["email"],
                password=test_user_data["password"],
            )

    def test_login_with_inactive_account(self, db):
        """Test login with inactive account."""
        auth_service = AuthenticationService(db)

        # Create inactive user
        user = User(
            email="inactive@ethioagri.org",
            hashed_password=auth_service.db.query(User).first().__class__.__dict__ if db.query(User).first() else
            "hashed",  # Placeholder
            first_name="Inactive",
            last_name="User",
            is_active=False,
            is_verified=True,
        )
        db.add(user)
        db.commit()

        with pytest.raises(OperationNotAllowedError):
            auth_service.authenticate_user(
                email="inactive@ethioagri.org",
                password="TestPassword123!",
            )


class TestUserRegistration:
    """Test user registration."""

    def test_successful_registration(self, db, create_test_admin, test_user_data):
        """Test successful user registration."""
        admin = create_test_admin()
        auth_service = AuthenticationService(db)

        # Register new user
        new_user = auth_service.register_user(
            email=test_user_data["email"],
            password=test_user_data["password"],
            first_name=test_user_data["first_name"],
            last_name=test_user_data["last_name"],
            created_by_user_id=admin.id,
            phone_number=test_user_data["phone_number"],
        )

        # Verify results
        assert new_user.email == test_user_data["email"]
        assert new_user.first_name == test_user_data["first_name"]
        assert new_user.is_active is True
        assert new_user.created_by == admin.id

    def test_registration_with_duplicate_email(self, db, create_test_user, create_test_admin, test_user_data):
        """Test registration with duplicate email."""
        create_test_user(**test_user_data)
        admin = create_test_admin()

        auth_service = AuthenticationService(db)

        with pytest.raises(DuplicateRecordError):
            auth_service.register_user(
                email=test_user_data["email"],
                password=test_user_data["password"],
                first_name=test_user_data["first_name"],
                last_name=test_user_data["last_name"],
                created_by_user_id=admin.id,
            )

    def test_registration_with_weak_password(self, db, create_test_admin):
        """Test registration with weak password."""
        admin = create_test_admin()
        auth_service = AuthenticationService(db)

        with pytest.raises(ValidationError):
            auth_service.register_user(
                email="newuser@ethioagri.org",
                password="weak",  # Too short and doesn't meet requirements
                first_name="New",
                last_name="User",
                created_by_user_id=admin.id,
            )


class TestPasswordManagement:
    """Test password change and reset."""

    def test_change_password_successfully(self, db, create_test_user, test_user_data):
        """Test successful password change."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Change password
        auth_service.change_password(
            user_id=user.id,
            current_password=test_user_data["password"],
            new_password="NewPassword456!",
        )

        # Verify new password works
        db.refresh(user)
        from app.utils.security import verify_password
        assert verify_password("NewPassword456!", user.hashed_password)

    def test_change_password_with_wrong_current(self, db, create_test_user, test_user_data):
        """Test password change with wrong current password."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        with pytest.raises(AuthenticationError):
            auth_service.change_password(
                user_id=user.id,
                current_password="WrongPassword123!",
                new_password="NewPassword456!",
            )

    def test_password_reset_request(self, db, create_test_user, test_user_data):
        """Test password reset request."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Request reset
        reset_token = auth_service.request_password_reset(test_user_data["email"])

        # Verify token was generated
        assert reset_token is not None
        assert isinstance(reset_token, str)

    def test_password_reset_with_token(self, db, create_test_user, test_user_data):
        """Test password reset with valid token."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Request reset
        reset_token = auth_service.request_password_reset(test_user_data["email"])

        # Reset password
        auth_service.reset_password(
            token=reset_token,
            new_password="ResetPassword789!",
        )

        # Verify new password works
        db.refresh(user)
        from app.utils.security import verify_password
        assert verify_password("ResetPassword789!", user.hashed_password)

    def test_password_reset_with_invalid_token(self, db):
        """Test password reset with invalid token."""
        auth_service = AuthenticationService(db)

        with pytest.raises(AuthenticationError):
            auth_service.reset_password(
                token="invalid.token.here",
                new_password="NewPassword123!",
            )


class TestTokenManagement:
    """Test token generation and validation."""

    def test_token_generation(self, db, create_test_user, test_user_data):
        """Test JWT token generation."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Generate tokens
        tokens = auth_service._generate_tokens(user)

        # Verify tokens
        assert "access_token" in tokens
        assert "refresh_token" in tokens
        assert tokens["token_type"] == "bearer"
        assert tokens["expires_in"] > 0

    def test_refresh_token(self, db, create_test_user, test_user_data):
        """Test token refresh."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Get initial tokens
        tokens1 = auth_service._generate_tokens(user)

        # Refresh token
        tokens2 = auth_service.refresh_access_token(tokens1["refresh_token"])

        # Verify new tokens
        assert "access_token" in tokens2
        assert "refresh_token" in tokens2
        assert tokens2["access_token"] != tokens1["access_token"]

    def test_token_validation(self, db, create_test_user, test_user_data):
        """Test token validation."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Generate token
        tokens = auth_service._generate_tokens(user)

        # Validate token
        payload = auth_service.validate_token(tokens["access_token"])

        # Verify payload
        assert payload["sub"] == user.id
        assert payload["email"] == user.email

    def test_invalid_token_validation(self, db):
        """Test validation of invalid token."""
        auth_service = AuthenticationService(db)

        with pytest.raises(AuthenticationError):
            auth_service.validate_token("invalid.token.here")


class TestAccountManagement:
    """Test account locking and status management."""

    def test_lock_account(self, db, create_test_user, test_user_data):
        """Test locking account."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Lock account
        auth_service.lock_account(user.id)

        # Verify locked
        db.refresh(user)
        assert user.is_locked is True

    def test_unlock_account(self, db, create_test_user, test_user_data):
        """Test unlocking account."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Lock then unlock
        auth_service.lock_account(user.id)
        auth_service.unlock_account(user.id)

        # Verify unlocked
        db.refresh(user)
        assert user.is_locked is False

    def test_deactivate_account(self, db, create_test_user, test_user_data):
        """Test deactivating account."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Deactivate
        auth_service.deactivate_account(user.id)

        # Verify deactivated
        db.refresh(user)
        assert user.is_active is False

    def test_activate_account(self, db, create_test_user, test_user_data):
        """Test activating account."""
        user = create_test_user(**test_user_data)
        auth_service = AuthenticationService(db)

        # Deactivate then activate
        auth_service.deactivate_account(user.id)
        auth_service.activate_account(user.id)

        # Verify active
        db.refresh(user)
        assert user.is_active is True


class TestPermissionManagement:
    """Test permission and role management."""

    def test_get_user_permissions(self, db, create_test_admin):
        """Test getting user permissions."""
        admin = create_test_admin()
        auth_service = AuthenticationService(db)

        # Get permissions
        permissions = auth_service.get_user_permissions(admin.id)

        # Verify admin has permissions
        assert len(permissions) > 0
        assert "USER_READ" in permissions or any("USER" in p for p in permissions)

    def test_has_permission(self, db, create_test_admin):
        """Test permission checking."""
        admin = create_test_admin()
        auth_service = AuthenticationService(db)

        # Check permission
        has_perm = auth_service.has_permission(admin.id, "USER_READ")

        # Verify
        assert has_perm is True

    def test_has_role(self, db, create_test_admin):
        """Test role checking."""
        admin = create_test_admin()
        auth_service = AuthenticationService(db)

        # Check role
        has_role = auth_service.has_role(admin.id, "SUPER_ADMIN")

        # Verify
        assert has_role is True
