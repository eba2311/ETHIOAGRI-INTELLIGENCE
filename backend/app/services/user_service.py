"""
User Management Service

Comprehensive user management logic including CRUD operations,
user administration, role assignment, and account status management.
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.user import User
from app.models.role import Role
from app.utils.security import hash_password
from app.exceptions import (
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
    AuthenticationError,
)
from app.logging_config import get_logger
from app.config import settings

logger = get_logger(__name__)


class UserManagementService:
    """
    Comprehensive user management service.

    Handles:
    - User creation and profile management
    - User listing and filtering
    - Role assignment and permission management
    - Account status management
    - User activity tracking
    """

    def __init__(self, db: Session):
        """
        Initialize user management service.

        Args:
            db: Database session
        """
        self.db = db

    # ==================== USER CREATION & RETRIEVAL ====================

    def create_user(
        self,
        email: str,
        first_name: str,
        last_name: str,
        phone_number: Optional[str] = None,
        organization_id: Optional[int] = None,
        role_ids: Optional[List[int]] = None,
        created_by_id: Optional[int] = None,
        password: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> User:
        """
        Create a new user (admin operation).

        Args:
            email: User email
            first_name: First name
            last_name: Last name
            phone_number: Phone number (optional)
            organization_id: Organization ID for multi-tenancy
            role_ids: List of role IDs to assign
            created_by_id: ID of user creating this user

        Returns:
            Created User object

        Raises:
            DuplicateRecordError: If email already exists
            ResourceNotFoundError: If roles or organization not found
            ValidationError: If input validation fails
        """
        logger.info(f"Creating new user: {email}")

        # Check if email already exists
        existing_user = self.db.query(User).filter(
            User.email == email.lower()
        ).first()
        if existing_user:
            logger.warning(f"User creation failed: Email already exists - {email}")
            raise DuplicateRecordError(f"User with email {email} already exists")

        # Validate email format
        if "@" not in email or "." not in email.split("@")[1]:
            raise ValidationError("Invalid email format")

        # Create new user
        user = User(
            email=email.lower(),
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            phone_number=phone_number.strip() if phone_number else None,
            organization_id=organization_id,
            created_by=created_by_id,
            is_active=bool(is_active) if is_active is not None else bool(password),
            is_verified=bool(password),
        )

        user.hashed_password = hash_password(password or "TEMP_PASSWORD_MUST_RESET")

        # Assign roles if provided
        if role_ids:
            roles = self._validate_and_fetch_roles(role_ids)
            user.roles = roles

        try:
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
            logger.info(f"User created successfully: {email} (ID: {user.id})")
            return user
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating user: {str(e)}")
            raise ValidationError(f"Failed to create user: {str(e)}")

    def get_user_by_id(self, user_id: int) -> User:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            User object

        Raises:
            ResourceNotFoundError: If user not found
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ResourceNotFoundError(f"User with ID {user_id} not found")
        return user

    def get_user_by_email(self, email: str) -> User:
        """
        Get user by email.

        Args:
            email: User email

        Returns:
            User object

        Raises:
            ResourceNotFoundError: If user not found
        """
        user = self.db.query(User).filter(
            User.email == email.lower()
        ).first()
        if not user:
            raise ResourceNotFoundError(f"User with email {email} not found")
        return user

    # ==================== USER LISTING & FILTERING ====================

    def list_users(
        self,
        page: int = 1,
        page_size: int = 10,
        search: Optional[str] = None,
        status: Optional[str] = None,
        role_id: Optional[int] = None,
        organization_id: Optional[int] = None,
        sort_by: str = "created_at",
        sort_direction: str = "desc",
    ) -> Tuple[List[User], int]:
        """
        List users with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            search: Search by email or name
            status: Filter by status (active, inactive, locked, pending)
            role_id: Filter by role ID
            organization_id: Filter by organization ID
            sort_by: Sort field
            sort_direction: Sort direction (asc, desc)

        Returns:
            Tuple of (list of User objects, total count)

        Raises:
            ValidationError: If parameters are invalid
        """
        logger.debug(f"Listing users with filters: page={page}, search={search}")

        # Validate pagination
        if page < 1:
            raise ValidationError("Page must be >= 1")
        if page_size < 5 or page_size > 100:
            raise ValidationError("Page size must be between 5 and 100")

        # Build query
        query = self.db.query(User)

        # Apply search filter
        if search:
            search_term = f"%{search.lower()}%"
            query = query.filter(
                or_(
                    User.email.ilike(search_term),
                    User.first_name.ilike(search_term),
                    User.last_name.ilike(search_term),
                )
            )

        # Apply status filter
        if status:
            if status == "active":
                query = query.filter(and_(User.is_active == True, User.is_locked == False))
            elif status == "inactive":
                query = query.filter(User.is_active == False)
            elif status == "locked":
                query = query.filter(User.is_locked == True)
            elif status == "pending":
                query = query.filter(and_(User.is_active == False, User.is_verified == False))
            else:
                raise ValidationError(f"Invalid status: {status}")

        # Apply role filter
        if role_id:
            query = query.filter(User.roles.any(Role.id == role_id))

        # Apply organization filter
        if organization_id:
            query = query.filter(User.organization_id == organization_id)

        # Get total count
        total_count = query.count()

        # Apply sorting
        sort_column = getattr(User, sort_by, User.created_at)
        if sort_direction.lower() == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        # Apply pagination
        offset = (page - 1) * page_size
        users = query.offset(offset).limit(page_size).all()

        return users, total_count

    # ==================== USER UPDATE & MANAGEMENT ====================

    def update_user(
        self,
        user_id: int,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        phone_number: Optional[str] = None,
        organization_id: Optional[int] = None,
        updated_by_id: Optional[int] = None,
    ) -> User:
        """
        Update user details.

        Args:
            user_id: User ID to update
            first_name: Updated first name
            last_name: Updated last name
            phone_number: Updated phone number
            organization_id: Updated organization ID
            updated_by_id: ID of user making the update

        Returns:
            Updated User object

        Raises:
            ResourceNotFoundError: If user not found
            ValidationError: If validation fails
        """
        logger.info(f"Updating user: {user_id}")

        user = self.get_user_by_id(user_id)

        # Update fields if provided
        if first_name is not None:
            user.first_name = first_name.strip()
        if last_name is not None:
            user.last_name = last_name.strip()
        if phone_number is not None:
            user.phone_number = phone_number.strip() if phone_number else None
        if organization_id is not None:
            user.organization_id = organization_id

        user.updated_by = updated_by_id
        user.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            self.db.refresh(user)
            logger.info(f"User updated successfully: {user_id}")
            return user
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating user: {str(e)}")
            raise ValidationError(f"Failed to update user: {str(e)}")

    def delete_user(self, user_id: int, current_user_id: int) -> None:
        """
        Delete a user (soft delete via deactivation).

        Args:
            user_id: User ID to delete
            current_user_id: ID of user performing deletion

        Raises:
            ResourceNotFoundError: If user not found
            OperationNotAllowedError: If operation not allowed
        """
        logger.info(f"Deleting user: {user_id}")

        if user_id == current_user_id:
            raise OperationNotAllowedError("Cannot delete your own account")

        user = self.get_user_by_id(user_id)

        # Soft delete: deactivate and lock account
        user.is_active = False
        user.is_locked = True
        user.updated_by = current_user_id
        user.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            logger.info(f"User deleted successfully: {user_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting user: {str(e)}")
            raise ValidationError(f"Failed to delete user: {str(e)}")

    # ==================== ROLE MANAGEMENT ====================

    def assign_roles(
        self,
        user_id: int,
        role_ids: List[int],
        replace_existing: bool = False,
    ) -> User:
        """
        Assign roles to a user.

        Args:
            user_id: User ID
            role_ids: List of role IDs to assign
            replace_existing: Replace existing roles or add to them

        Returns:
            Updated User object

        Raises:
            ResourceNotFoundError: If user or roles not found
            ValidationError: If validation fails
        """
        logger.info(f"Assigning roles to user {user_id}: {role_ids}")

        user = self.get_user_by_id(user_id)
        roles = self._validate_and_fetch_roles(role_ids)

        if replace_existing:
            user.roles = roles
        else:
            # Add new roles to existing ones
            existing_role_ids = {role.id for role in user.roles}
            for role in roles:
                if role.id not in existing_role_ids:
                    user.roles.append(role)

        try:
            self.db.commit()
            self.db.refresh(user)
            logger.info(f"Roles assigned successfully to user {user_id}")
            return user
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error assigning roles: {str(e)}")
            raise ValidationError(f"Failed to assign roles: {str(e)}")

    def remove_role(self, user_id: int, role_id: int) -> User:
        """
        Remove a role from a user.

        Args:
            user_id: User ID
            role_id: Role ID to remove

        Returns:
            Updated User object

        Raises:
            ResourceNotFoundError: If user or role not found
            OperationNotAllowedError: If user has no other roles
        """
        logger.info(f"Removing role {role_id} from user {user_id}")

        user = self.get_user_by_id(user_id)

        if len(user.roles) <= 1:
            raise OperationNotAllowedError(
                "User must have at least one role"
            )

        role = self.db.query(Role).filter(Role.id == role_id).first()
        if not role:
            raise ResourceNotFoundError(f"Role with ID {role_id} not found")

        if role in user.roles:
            user.roles.remove(role)
            try:
                self.db.commit()
                self.db.refresh(user)
                logger.info(f"Role removed successfully from user {user_id}")
                return user
            except Exception as e:
                self.db.rollback()
                logger.error(f"Error removing role: {str(e)}")
                raise ValidationError(f"Failed to remove role: {str(e)}")
        else:
            raise ValidationError(f"User does not have role with ID {role_id}")

    # ==================== ACCOUNT STATUS MANAGEMENT ====================

    def update_user_status(
        self,
        user_id: int,
        is_active: Optional[bool] = None,
        is_locked: Optional[bool] = None,
    ) -> User:
        """
        Update user account status (activate/deactivate/lock/unlock).

        Args:
            user_id: User ID
            is_active: Activate or deactivate
            is_locked: Lock or unlock

        Returns:
            Updated User object

        Raises:
            ResourceNotFoundError: If user not found
            ValidationError: If validation fails
        """
        logger.info(f"Updating status for user {user_id}")

        user = self.get_user_by_id(user_id)

        if is_active is not None:
            user.is_active = is_active
        if is_locked is not None:
            user.is_locked = is_locked

        user.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            self.db.refresh(user)
            logger.info(f"User status updated successfully: {user_id}")
            return user
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating user status: {str(e)}")
            raise ValidationError(f"Failed to update user status: {str(e)}")

    def bulk_update_user_status(
        self,
        user_ids: List[int],
        is_active: Optional[bool] = None,
        is_locked: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Perform bulk status update on multiple users.

        Args:
            user_ids: List of user IDs
            is_active: Activate or deactivate
            is_locked: Lock or unlock

        Returns:
            Dictionary with operation results

        Raises:
            ValidationError: If parameters are invalid
        """
        logger.info(f"Bulk updating status for {len(user_ids)} users")

        if not user_ids:
            raise ValidationError("No user IDs provided")

        successful = 0
        failed = 0
        errors = []

        for user_id in user_ids:
            try:
                self.update_user_status(user_id, is_active, is_locked)
                successful += 1
            except Exception as e:
                failed += 1
                errors.append({
                    "user_id": user_id,
                    "error": str(e)
                })
                logger.warning(f"Failed to update user {user_id}: {str(e)}")

        return {
            "total_processed": len(user_ids),
            "successful": successful,
            "failed": failed,
            "errors": errors if errors else None,
        }

    # ==================== HELPER METHODS ====================

    def _validate_and_fetch_roles(self, role_ids: List[int]) -> List[Role]:
        """
        Validate and fetch roles by IDs.

        Args:
            role_ids: List of role IDs

        Returns:
            List of Role objects

        Raises:
            ResourceNotFoundError: If any role not found
        """
        roles = self.db.query(Role).filter(Role.id.in_(role_ids)).all()

        if len(roles) != len(role_ids):
            found_ids = {role.id for role in roles}
            missing_ids = set(role_ids) - found_ids
            raise ResourceNotFoundError(
                f"Roles with IDs {missing_ids} not found"
            )

        return roles

    def get_user_permissions(self, user_id: int) -> List[str]:
        """
        Get all permissions for a user (from all assigned roles).

        Args:
            user_id: User ID

        Returns:
            List of permission names

        Raises:
            ResourceNotFoundError: If user not found
        """
        user = self.get_user_by_id(user_id)

        permissions = set()
        for role in user.roles:
            for permission in role.permissions:
                permissions.add(permission.name)

        return list(permissions)

    def check_user_permission(
        self,
        user_id: int,
        permission_name: str,
    ) -> bool:
        """
        Check if user has a specific permission.

        Args:
            user_id: User ID
            permission_name: Permission name

        Returns:
            True if user has permission, False otherwise

        Raises:
            ResourceNotFoundError: If user not found
        """
        user = self.get_user_by_id(user_id)
        return user.has_permission(permission_name)
