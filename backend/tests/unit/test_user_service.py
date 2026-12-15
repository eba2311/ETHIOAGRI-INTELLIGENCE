"""
User Management Service Tests

Unit tests for user management service including CRUD operations,
filtering, role assignment, and status management.
"""

import pytest
from datetime import datetime

from app.services.user_service import UserManagementService
from app.models.user import User
from app.models.role import Role, Permission
from app.exceptions import (
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)


class TestUserCreation:
    """Test user creation functionality."""

    def test_create_user_success(self, db, create_test_admin):
        """Test successful user creation."""
        admin = create_test_admin()
        service = UserManagementService(db)

        user = service.create_user(
            email="newuser@ethioagri.org",
            first_name="New",
            last_name="User",
            phone_number="+251912345678",
            created_by_id=admin.id,
        )

        assert user.id is not None
        assert user.email == "newuser@ethioagri.org"
        assert user.first_name == "New"
        assert user.last_name == "User"
        assert user.phone_number == "+251912345678"
        assert user.is_active == False
        assert user.is_verified == False

    def test_create_user_duplicate_email(self, db, create_test_user, create_test_admin):
        """Test user creation with duplicate email."""
        admin = create_test_admin()
        existing_user = create_test_user()
        service = UserManagementService(db)

        with pytest.raises(DuplicateRecordError):
            service.create_user(
                email=existing_user.email,
                first_name="Duplicate",
                last_name="User",
                created_by_id=admin.id,
            )

    def test_create_user_case_insensitive_email(self, db, create_test_admin):
        """Test email is stored lowercase."""
        admin = create_test_admin()
        service = UserManagementService(db)

        user = service.create_user(
            email="NewUser@ETHIOAGRI.ORG",
            first_name="New",
            last_name="User",
            created_by_id=admin.id,
        )

        assert user.email == "newuser@ethioagri.org"

    def test_create_user_with_roles(self, db, create_test_admin, create_test_role):
        """Test user creation with role assignment."""
        admin = create_test_admin()
        role1 = create_test_role("user", "Regular User")
        role2 = create_test_role("supervisor", "Supervisor")
        
        service = UserManagementService(db)

        user = service.create_user(
            email="newuser@ethioagri.org",
            first_name="New",
            last_name="User",
            role_ids=[role1.id, role2.id],
            created_by_id=admin.id,
        )

        assert len(user.roles) == 2
        role_names = {role.name for role in user.roles}
        assert "user" in role_names
        assert "supervisor" in role_names

    def test_create_user_with_invalid_roles(self, db, create_test_admin):
        """Test user creation with invalid role IDs."""
        admin = create_test_admin()
        service = UserManagementService(db)

        with pytest.raises(ResourceNotFoundError):
            service.create_user(
                email="newuser@ethioagri.org",
                first_name="New",
                last_name="User",
                role_ids=[9999, 10000],
                created_by_id=admin.id,
            )

    def test_create_user_whitespace_handling(self, db, create_test_admin):
        """Test whitespace is stripped from user data."""
        admin = create_test_admin()
        service = UserManagementService(db)

        user = service.create_user(
            email="  newuser@ethioagri.org  ",
            first_name="  New  ",
            last_name="  User  ",
            phone_number="  +251912345678  ",
            created_by_id=admin.id,
        )

        assert user.email == "newuser@ethioagri.org"
        assert user.first_name == "New"
        assert user.last_name == "User"
        assert user.phone_number == "+251912345678"


class TestUserRetrieval:
    """Test user retrieval functionality."""

    def test_get_user_by_id_success(self, db, create_test_user):
        """Test retrieving user by ID."""
        user = create_test_user()
        service = UserManagementService(db)

        retrieved_user = service.get_user_by_id(user.id)

        assert retrieved_user.id == user.id
        assert retrieved_user.email == user.email

    def test_get_user_by_id_not_found(self, db):
        """Test retrieving non-existent user."""
        service = UserManagementService(db)

        with pytest.raises(ResourceNotFoundError):
            service.get_user_by_id(9999)

    def test_get_user_by_email_success(self, db, create_test_user):
        """Test retrieving user by email."""
        user = create_test_user()
        service = UserManagementService(db)

        retrieved_user = service.get_user_by_email(user.email)

        assert retrieved_user.id == user.id
        assert retrieved_user.email == user.email

    def test_get_user_by_email_case_insensitive(self, db, create_test_user):
        """Test email retrieval is case-insensitive."""
        user = create_test_user()
        service = UserManagementService(db)

        retrieved_user = service.get_user_by_email(user.email.upper())

        assert retrieved_user.id == user.id

    def test_get_user_by_email_not_found(self, db):
        """Test retrieving non-existent user by email."""
        service = UserManagementService(db)

        with pytest.raises(ResourceNotFoundError):
            service.get_user_by_email("nonexistent@ethioagri.org")


class TestUserListing:
    """Test user listing and filtering functionality."""

    def test_list_users_basic(self, db, create_test_user):
        """Test basic user listing."""
        create_test_user(email="user1@ethioagri.org")
        create_test_user(email="user2@ethioagri.org")
        create_test_user(email="user3@ethioagri.org")

        service = UserManagementService(db)
        users, total = service.list_users(page=1, page_size=10)

        assert len(users) == 3
        assert total == 3

    def test_list_users_pagination(self, db, create_test_user):
        """Test user listing with pagination."""
        for i in range(25):
            create_test_user(email=f"user{i}@ethioagri.org")

        service = UserManagementService(db)

        # Page 1
        users_p1, total = service.list_users(page=1, page_size=10)
        assert len(users_p1) == 10
        assert total == 25

        # Page 2
        users_p2, _ = service.list_users(page=2, page_size=10)
        assert len(users_p2) == 10

        # Page 3
        users_p3, _ = service.list_users(page=3, page_size=10)
        assert len(users_p3) == 5

    def test_list_users_search_by_email(self, db, create_test_user):
        """Test user listing with email search."""
        create_test_user(email="john@ethioagri.org")
        create_test_user(email="jane@ethioagri.org")
        create_test_user(email="bob@ethioagri.org")

        service = UserManagementService(db)
        users, total = service.list_users(search="john")

        assert total == 1
        assert users[0].email == "john@ethioagri.org"

    def test_list_users_search_by_name(self, db, create_test_user):
        """Test user listing with name search."""
        create_test_user(
            email="user1@ethioagri.org",
            first_name="John",
            last_name="Doe",
        )
        create_test_user(
            email="user2@ethioagri.org",
            first_name="Jane",
            last_name="Doe",
        )
        create_test_user(
            email="user3@ethioagri.org",
            first_name="Bob",
            last_name="Smith",
        )

        service = UserManagementService(db)
        users, total = service.list_users(search="John")

        assert total == 1
        assert users[0].first_name == "John"

    def test_list_users_filter_by_status_active(self, db, create_test_user):
        """Test user listing with active status filter."""
        create_test_user(email="active@ethioagri.org", is_active=True)
        create_test_user(email="inactive@ethioagri.org", is_active=False)

        service = UserManagementService(db)
        users, total = service.list_users(status="active")

        assert total == 1
        assert users[0].email == "active@ethioagri.org"

    def test_list_users_filter_by_status_inactive(self, db, create_test_user):
        """Test user listing with inactive status filter."""
        create_test_user(email="active@ethioagri.org", is_active=True)
        create_test_user(email="inactive@ethioagri.org", is_active=False)

        service = UserManagementService(db)
        users, total = service.list_users(status="inactive")

        assert total == 1
        assert users[0].email == "inactive@ethioagri.org"

    def test_list_users_filter_by_status_locked(self, db, create_test_user):
        """Test user listing with locked status filter."""
        from app.models.user import User
        user1 = create_test_user(email="user1@ethioagri.org")
        user2 = create_test_user(email="user2@ethioagri.org")
        user2.is_locked = True
        db.commit()

        service = UserManagementService(db)
        users, total = service.list_users(status="locked")

        assert total == 1
        assert users[0].email == "user2@ethioagri.org"

    def test_list_users_invalid_page(self, db):
        """Test user listing with invalid page number."""
        service = UserManagementService(db)

        with pytest.raises(ValidationError):
            service.list_users(page=0)

    def test_list_users_invalid_page_size(self, db):
        """Test user listing with invalid page size."""
        service = UserManagementService(db)

        with pytest.raises(ValidationError):
            service.list_users(page_size=3)  # Too small

        with pytest.raises(ValidationError):
            service.list_users(page_size=200)  # Too large

    def test_list_users_sort_by_created_at_desc(self, db, create_test_user):
        """Test user listing sorted by created_at descending."""
        user1 = create_test_user(email="user1@ethioagri.org")
        user2 = create_test_user(email="user2@ethioagri.org")
        user3 = create_test_user(email="user3@ethioagri.org")

        service = UserManagementService(db)
        users, _ = service.list_users(sort_by="created_at", sort_direction="desc")

        # Most recent first
        assert users[0].id == user3.id
        assert users[1].id == user2.id
        assert users[2].id == user1.id

    def test_list_users_sort_by_email_asc(self, db, create_test_user):
        """Test user listing sorted by email ascending."""
        create_test_user(email="charlie@ethioagri.org")
        create_test_user(email="alice@ethioagri.org")
        create_test_user(email="bob@ethioagri.org")

        service = UserManagementService(db)
        users, _ = service.list_users(sort_by="email", sort_direction="asc")

        assert users[0].email == "alice@ethioagri.org"
        assert users[1].email == "bob@ethioagri.org"
        assert users[2].email == "charlie@ethioagri.org"


class TestUserUpdate:
    """Test user update functionality."""

    def test_update_user_success(self, db, create_test_user, create_test_admin):
        """Test successful user update."""
        user = create_test_user()
        admin = create_test_admin()
        service = UserManagementService(db)

        updated_user = service.update_user(
            user_id=user.id,
            first_name="Updated",
            last_name="Name",
            phone_number="+251922334455",
            updated_by_id=admin.id,
        )

        assert updated_user.first_name == "Updated"
        assert updated_user.last_name == "Name"
        assert updated_user.phone_number == "+251922334455"
        assert updated_user.updated_by == admin.id

    def test_update_user_partial(self, db, create_test_user):
        """Test partial user update (only some fields)."""
        original_last_name = "Original"
        user = create_test_user(last_name=original_last_name)
        service = UserManagementService(db)

        updated_user = service.update_user(
            user_id=user.id,
            first_name="New First Name",
        )

        assert updated_user.first_name == "New First Name"
        assert updated_user.last_name == original_last_name  # Unchanged

    def test_update_user_not_found(self, db):
        """Test updating non-existent user."""
        service = UserManagementService(db)

        with pytest.raises(ResourceNotFoundError):
            service.update_user(
                user_id=9999,
                first_name="New",
            )

    def test_update_user_whitespace_stripped(self, db, create_test_user):
        """Test whitespace is stripped from updated data."""
        user = create_test_user()
        service = UserManagementService(db)

        updated_user = service.update_user(
            user_id=user.id,
            first_name="  New Name  ",
            phone_number="  +251922334455  ",
        )

        assert updated_user.first_name == "New Name"
        assert updated_user.phone_number == "+251922334455"


class TestUserDeletion:
    """Test user deletion functionality."""

    def test_delete_user_success(self, db, create_test_user, create_test_admin):
        """Test successful user deletion (soft delete)."""
        user = create_test_user()
        admin = create_test_admin()
        service = UserManagementService(db)

        service.delete_user(user.id, admin.id)

        # Verify soft delete
        deleted_user = db.query(User).filter(User.id == user.id).first()
        assert deleted_user.is_active == False
        assert deleted_user.is_locked == True

    def test_delete_user_self_not_allowed(self, db, create_test_user):
        """Test user cannot delete themselves."""
        user = create_test_user()
        service = UserManagementService(db)

        with pytest.raises(OperationNotAllowedError):
            service.delete_user(user.id, user.id)

    def test_delete_user_not_found(self, db, create_test_admin):
        """Test deleting non-existent user."""
        admin = create_test_admin()
        service = UserManagementService(db)

        with pytest.raises(ResourceNotFoundError):
            service.delete_user(9999, admin.id)


class TestRoleAssignment:
    """Test role assignment functionality."""

    def test_assign_roles_success(self, db, create_test_user, create_test_role):
        """Test successful role assignment."""
        user = create_test_user()
        role1 = create_test_role("user", "User")
        role2 = create_test_role("supervisor", "Supervisor")
        
        service = UserManagementService(db)

        updated_user = service.assign_roles(
            user_id=user.id,
            role_ids=[role1.id, role2.id],
        )

        assert len(updated_user.roles) == 2
        role_names = {role.name for role in updated_user.roles}
        assert "user" in role_names
        assert "supervisor" in role_names

    def test_assign_roles_replace_existing(self, db, create_test_user, create_test_role):
        """Test role assignment with replacement."""
        role1 = create_test_role("user", "User")
        role2 = create_test_role("supervisor", "Supervisor")
        
        user = create_test_user()
        user.roles.append(role1)
        db.commit()

        service = UserManagementService(db)

        updated_user = service.assign_roles(
            user_id=user.id,
            role_ids=[role2.id],
            replace_existing=True,
        )

        assert len(updated_user.roles) == 1
        assert updated_user.roles[0].name == "supervisor"

    def test_assign_roles_add_to_existing(self, db, create_test_user, create_test_role):
        """Test role assignment without replacement (add to existing)."""
        role1 = create_test_role("user", "User")
        role2 = create_test_role("supervisor", "Supervisor")
        
        user = create_test_user()
        user.roles.append(role1)
        db.commit()

        service = UserManagementService(db)

        updated_user = service.assign_roles(
            user_id=user.id,
            role_ids=[role2.id],
            replace_existing=False,
        )

        assert len(updated_user.roles) == 2

    def test_assign_roles_invalid_role_id(self, db, create_test_user):
        """Test role assignment with invalid role ID."""
        user = create_test_user()
        service = UserManagementService(db)

        with pytest.raises(ResourceNotFoundError):
            service.assign_roles(
                user_id=user.id,
                role_ids=[9999],
            )

    def test_remove_role_success(self, db, create_test_user, create_test_role):
        """Test successful role removal."""
        role1 = create_test_role("user", "User")
        role2 = create_test_role("supervisor", "Supervisor")
        
        user = create_test_user()
        user.roles.extend([role1, role2])
        db.commit()

        service = UserManagementService(db)

        updated_user = service.remove_role(user.id, role1.id)

        assert len(updated_user.roles) == 1
        assert updated_user.roles[0].id == role2.id

    def test_remove_role_last_role_not_allowed(self, db, create_test_user, create_test_role):
        """Test cannot remove last role from user."""
        role = create_test_role("user", "User")
        
        user = create_test_user()
        user.roles.append(role)
        db.commit()

        service = UserManagementService(db)

        with pytest.raises(OperationNotAllowedError):
            service.remove_role(user.id, role.id)


class TestUserStatus:
    """Test user account status management."""

    def test_update_user_status_activate(self, db, create_test_user):
        """Test activating a user."""
        user = create_test_user(is_active=False)
        service = UserManagementService(db)

        updated_user = service.update_user_status(user.id, is_active=True)

        assert updated_user.is_active == True

    def test_update_user_status_deactivate(self, db, create_test_user):
        """Test deactivating a user."""
        user = create_test_user(is_active=True)
        service = UserManagementService(db)

        updated_user = service.update_user_status(user.id, is_active=False)

        assert updated_user.is_active == False

    def test_update_user_status_lock(self, db, create_test_user):
        """Test locking a user."""
        user = create_test_user()
        service = UserManagementService(db)

        updated_user = service.update_user_status(user.id, is_locked=True)

        assert updated_user.is_locked == True

    def test_update_user_status_unlock(self, db, create_test_user):
        """Test unlocking a user."""
        user = create_test_user()
        user.is_locked = True
        db.commit()

        service = UserManagementService(db)

        updated_user = service.update_user_status(user.id, is_locked=False)

        assert updated_user.is_locked == False

    def test_bulk_update_user_status_success(self, db, create_test_user):
        """Test successful bulk status update."""
        user1 = create_test_user(email="user1@ethioagri.org", is_active=True)
        user2 = create_test_user(email="user2@ethioagri.org", is_active=True)
        user3 = create_test_user(email="user3@ethioagri.org", is_active=True)

        service = UserManagementService(db)

        result = service.bulk_update_user_status(
            user_ids=[user1.id, user2.id, user3.id],
            is_active=False,
        )

        assert result["total_processed"] == 3
        assert result["successful"] == 3
        assert result["failed"] == 0

        # Verify all users are deactivated
        users = db.query(User).filter(User.id.in_([user1.id, user2.id, user3.id])).all()
        for user in users:
            assert user.is_active == False

    def test_bulk_update_user_status_partial_failure(self, db, create_test_user):
        """Test bulk status update with partial failure."""
        user1 = create_test_user(email="user1@ethioagri.org")
        user2 = create_test_user(email="user2@ethioagri.org")

        service = UserManagementService(db)

        result = service.bulk_update_user_status(
            user_ids=[user1.id, 9999],  # 9999 doesn't exist
            is_active=False,
        )

        assert result["total_processed"] == 2
        assert result["successful"] == 1
        assert result["failed"] == 1

    def test_bulk_update_user_status_empty_list(self, db):
        """Test bulk status update with empty user list."""
        service = UserManagementService(db)

        with pytest.raises(ValidationError):
            service.bulk_update_user_status(
                user_ids=[],
                is_active=False,
            )


class TestUserPermissions:
    """Test user permission functionality."""

    def test_get_user_permissions(self, db, create_test_user, create_test_role):
        """Test getting user permissions from roles."""
        role = create_test_role("user", "User")
        # Add permissions to role
        from app.models.role import Permission
        perm1 = Permission(name="read_data", description="Read data")
        perm2 = Permission(name="write_data", description="Write data")
        db.add(perm1)
        db.add(perm2)
        db.flush()
        role.permissions.extend([perm1, perm2])
        db.commit()

        user = create_test_user()
        user.roles.append(role)
        db.commit()

        service = UserManagementService(db)
        permissions = service.get_user_permissions(user.id)

        assert "read_data" in permissions
        assert "write_data" in permissions

    def test_check_user_permission_has_permission(self, db, create_test_user, create_test_role):
        """Test checking if user has specific permission."""
        role = create_test_role("user", "User")
        from app.models.role import Permission
        perm = Permission(name="read_data", description="Read data")
        db.add(perm)
        db.flush()
        role.permissions.append(perm)
        db.commit()

        user = create_test_user()
        user.roles.append(role)
        db.commit()

        service = UserManagementService(db)
        has_perm = service.check_user_permission(user.id, "read_data")

        assert has_perm == True

    def test_check_user_permission_no_permission(self, db, create_test_user, create_test_role):
        """Test checking for permission user doesn't have."""
        role = create_test_role("user", "User")
        user = create_test_user()
        user.roles.append(role)
        db.commit()

        service = UserManagementService(db)
        has_perm = service.check_user_permission(user.id, "admin_access")

        assert has_perm == False
