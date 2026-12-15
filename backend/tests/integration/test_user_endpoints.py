"""
User Management Endpoints Integration Tests

Integration tests for user management API endpoints including creation,
retrieval, updating, and role assignment.
"""

import pytest
from fastapi import status


class TestUserEndpoints:
    """Test user CRUD endpoints."""

    # ==================== CREATE USER ====================

    def test_create_user_success(self, client, create_test_admin, get_auth_headers):
        """Test successful user creation."""
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.post(
            "/api/v1/users/",
            json={
                "email": "newuser@ethioagri.org",
                "first_name": "New",
                "last_name": "User",
                "phone_number": "+251912345678",
                "send_invitation": False,
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["email"] == "newuser@ethioagri.org"
        assert data["first_name"] == "New"
        assert data["last_name"] == "User"
        assert data["is_active"] == False

    def test_create_user_duplicate_email(self, client, create_test_user, create_test_admin, get_auth_headers):
        """Test user creation with duplicate email."""
        create_test_user()
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.post(
            "/api/v1/users/",
            json={
                "email": "testuser@ethioagri.org",
                "first_name": "New",
                "last_name": "User",
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_409_CONFLICT

    def test_create_user_missing_required_fields(self, client, create_test_admin, get_auth_headers):
        """Test user creation with missing required fields."""
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.post(
            "/api/v1/users/",
            json={
                "email": "newuser@ethioagri.org",
                # Missing first_name and last_name
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_user_invalid_email(self, client, create_test_admin, get_auth_headers):
        """Test user creation with invalid email."""
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.post(
            "/api/v1/users/",
            json={
                "email": "invalid-email",
                "first_name": "New",
                "last_name": "User",
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_user_unauthorized(self, client, create_test_user, get_auth_headers):
        """Test user creation by non-admin user."""
        user = create_test_user()
        headers = get_auth_headers(user.email, "TestPassword123!")

        response = client.post(
            "/api/v1/users/",
            json={
                "email": "newuser@ethioagri.org",
                "first_name": "New",
                "last_name": "User",
            },
            headers=headers,
        )

        assert response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED]

    def test_create_user_no_auth(self, client):
        """Test user creation without authentication."""
        response = client.post(
            "/api/v1/users/",
            json={
                "email": "newuser@ethioagri.org",
                "first_name": "New",
                "last_name": "User",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # ==================== GET USER ====================

    def test_get_user_success(self, client, create_test_user, get_auth_headers):
        """Test successful user retrieval."""
        user = create_test_user()
        headers = get_auth_headers(user.email, "TestPassword123!")

        response = client.get(
            f"/api/v1/users/{user.id}",
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == user.id
        assert data["email"] == user.email
        assert data["first_name"] == user.first_name

    def test_get_user_not_found(self, client, create_test_user, get_auth_headers):
        """Test retrieving non-existent user."""
        user = create_test_user()
        headers = get_auth_headers(user.email, "TestPassword123!")

        response = client.get(
            "/api/v1/users/9999",
            headers=headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_get_user_unauthorized(self, client, create_test_user):
        """Test retrieving user without authentication."""
        user = create_test_user()

        response = client.get(f"/api/v1/users/{user.id}")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # ==================== UPDATE USER ====================

    def test_update_user_success(self, client, create_test_user, get_auth_headers):
        """Test successful user update."""
        user = create_test_user()
        headers = get_auth_headers(user.email, "TestPassword123!")

        response = client.put(
            f"/api/v1/users/{user.id}",
            json={
                "first_name": "Updated",
                "last_name": "Name",
                "phone_number": "+251922334455",
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["first_name"] == "Updated"
        assert data["last_name"] == "Name"

    def test_update_user_other_profile_forbidden(self, client, create_test_user, get_auth_headers):
        """Test cannot update other user's profile."""
        user1 = create_test_user(email="user1@ethioagri.org")
        user2 = create_test_user(email="user2@ethioagri.org")
        headers = get_auth_headers(user1.email, "TestPassword123!")

        response = client.put(
            f"/api/v1/users/{user2.id}",
            json={
                "first_name": "Hacked",
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_user_not_found(self, client, create_test_user, get_auth_headers):
        """Test updating non-existent user."""
        user = create_test_user()
        headers = get_auth_headers(user.email, "TestPassword123!")

        response = client.put(
            "/api/v1/users/9999",
            json={
                "first_name": "Updated",
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    # ==================== DELETE USER ====================

    def test_delete_user_success(self, client, create_test_user, create_test_admin, get_auth_headers):
        """Test successful user deletion."""
        user = create_test_user()
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.delete(
            f"/api/v1/users/{user.id}",
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"] == "User deleted successfully"

    def test_delete_user_self_not_allowed(self, client, create_test_admin, get_auth_headers):
        """Test cannot delete own account."""
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.delete(
            f"/api/v1/users/{admin.id}",
            headers=headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_delete_user_unauthorized(self, client, create_test_user, get_auth_headers):
        """Test user deletion by non-admin user."""
        user1 = create_test_user(email="user1@ethioagri.org")
        user2 = create_test_user(email="user2@ethioagri.org")
        headers = get_auth_headers(user1.email, "TestPassword123!")

        response = client.delete(
            f"/api/v1/users/{user2.id}",
            headers=headers,
        )

        assert response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED]

    # ==================== LIST USERS ====================

    def test_list_users_success(self, client, create_test_user, create_test_admin, get_auth_headers):
        """Test successful user listing."""
        create_test_user(email="user1@ethioagri.org")
        create_test_user(email="user2@ethioagri.org")
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.get(
            "/api/v1/users/?page=1&page_size=10",
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "total_pages" in data

    def test_list_users_with_search(self, client, create_test_user, create_test_admin, get_auth_headers):
        """Test user listing with search."""
        create_test_user(email="john@ethioagri.org", first_name="John")
        create_test_user(email="jane@ethioagri.org", first_name="Jane")
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.get(
            "/api/v1/users/?page=1&page_size=10&search=john",
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) >= 1
        # At least one item should match search
        assert any("john" in item["email"].lower() or "John" in item["first_name"] for item in data["items"])

    def test_list_users_pagination(self, client, create_test_admin, get_auth_headers, db):
        """Test user listing with pagination."""
        # Create multiple users
        from app.models.user import User
        from app.utils.security import hash_password
        
        for i in range(15):
            user = User(
                email=f"user{i}@ethioagri.org",
                hashed_password=hash_password("TestPassword123!"),
                first_name="User",
                last_name=f"Test{i}",
                is_active=True,
                is_verified=True,
            )
            db.add(user)
        db.commit()

        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.get(
            "/api/v1/users/?page=1&page_size=10",
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == 10
        assert data["has_next"] == True

    def test_list_users_unauthorized(self, client, create_test_user):
        """Test user listing by non-admin user."""
        user = create_test_user()
        headers = {"Authorization": f"Bearer invalid_token"}

        response = client.get(
            "/api/v1/users/?page=1&page_size=10",
            headers=headers,
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # ==================== ROLE MANAGEMENT ====================

    def test_assign_roles_success(self, client, create_test_user, create_test_role, create_test_admin, get_auth_headers):
        """Test successful role assignment."""
        role1 = create_test_role("user", "User")
        role2 = create_test_role("supervisor", "Supervisor")
        user = create_test_user()
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.post(
            f"/api/v1/users/{user.id}/roles",
            json={
                "role_ids": [role1.id, role2.id],
                "replace_existing": False,
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["roles"]) == 2

    def test_remove_role_success(self, client, create_test_user, create_test_role, create_test_admin, get_auth_headers, db):
        """Test successful role removal."""
        role1 = create_test_role("user", "User")
        role2 = create_test_role("supervisor", "Supervisor")
        user = create_test_user()
        user.roles.extend([role1, role2])
        db.commit()

        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.delete(
            f"/api/v1/users/{user.id}/roles/{role1.id}",
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["roles"]) == 1

    # ==================== USER STATUS ====================

    def test_update_user_status_activate(self, client, create_test_user, create_test_admin, get_auth_headers, db):
        """Test activating a user."""
        user = create_test_user(is_active=False)
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.patch(
            f"/api/v1/users/{user.id}/status",
            json={
                "is_active": True,
                "is_locked": False,
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["is_active"] == True

    def test_update_user_status_lock(self, client, create_test_user, create_test_admin, get_auth_headers):
        """Test locking a user."""
        user = create_test_user()
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.patch(
            f"/api/v1/users/{user.id}/status",
            json={
                "is_locked": True,
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["is_locked"] == True

    def test_bulk_update_status_success(self, client, create_test_user, create_test_admin, get_auth_headers, db):
        """Test bulk status update."""
        user1 = create_test_user(email="user1@ethioagri.org", is_active=True)
        user2 = create_test_user(email="user2@ethioagri.org", is_active=True)
        user3 = create_test_user(email="user3@ethioagri.org", is_active=True)
        admin = create_test_admin()
        headers = get_auth_headers(admin.email, "AdminPassword123!")

        response = client.post(
            "/api/v1/users/bulk/update-status",
            json={
                "user_ids": [user1.id, user2.id, user3.id],
                "action": "deactivate",
                "reason": "Bulk deactivation test",
            },
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total_processed"] == 3
        assert data["successful"] == 3

    # ==================== USER PERMISSIONS ====================

    def test_get_user_permissions_success(self, client, create_test_user, get_auth_headers):
        """Test retrieving user permissions."""
        user = create_test_user()
        headers = get_auth_headers(user.email, "TestPassword123!")

        response = client.get(
            f"/api/v1/users/{user.id}/permissions",
            headers=headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "user_id" in data
        assert "permissions" in data
        assert "total" in data
