# Phase 3: User Management - API Reference

**Base URL:** `http://localhost:8000/api/v1`  
**Authentication:** JWT Bearer token in Authorization header  
**Content-Type:** application/json

---

## Table of Contents

1. [User CRUD Operations](#user-crud-operations)
2. [User Listing & Filtering](#user-listing--filtering)
3. [Role Management](#role-management)
4. [Account Status](#account-status)
5. [User Permissions](#user-permissions)
6. [Error Responses](#error-responses)
7. [Status Codes](#status-codes)

---

## User CRUD Operations

### POST /users - Create User

Create a new user account.

**Required Role:** Admin, System Admin

**Request:**
```http
POST /users HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
    "email": "john.doe@ethioagri.org",
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "+251911234567",
    "organization_id": 1,
    "role_ids": [2, 3],
    "send_invitation": true
}
```

**Response:** `201 Created`
```json
{
    "id": 5,
    "email": "john.doe@ethioagri.org",
    "first_name": "John",
    "last_name": "Doe",
    "is_active": false,
    "created_at": "2024-01-15T10:30:00Z",
    "message": "User created successfully"
}
```

**Parameters:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| email | string | Yes | Valid email address (must be unique) |
| first_name | string | Yes | 1-100 characters |
| last_name | string | Yes | 1-100 characters |
| phone_number | string | No | Max 20 characters |
| organization_id | integer | No | For multi-tenancy scoping |
| role_ids | array | No | List of role IDs to assign |
| send_invitation | boolean | No | Default: true |

**Validation:**
- Email must be valid format and unique
- Names must contain only letters, spaces, hyphens
- If role_ids provided, all must exist

**Errors:**
- `400 Bad Request`: Validation failed
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: User not admin
- `409 Conflict`: Email already exists
- `422 Unprocessable Entity`: Invalid schema

---

### GET /users/{id} - Get User

Retrieve user details by ID.

**Authorization:** Self or Admin

**Request:**
```http
GET /users/5 HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Response:** `200 OK`
```json
{
    "id": 5,
    "email": "john.doe@ethioagri.org",
    "first_name": "John",
    "last_name": "Doe",
    "full_name": "John Doe",
    "phone_number": "+251911234567",
    "is_active": true,
    "is_verified": true,
    "is_locked": false,
    "last_login": "2024-01-15T14:20:00Z",
    "last_password_change": "2024-01-10T08:00:00Z",
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T11:00:00Z",
    "roles": [
        {
            "id": 2,
            "name": "user",
            "description": "Regular User"
        },
        {
            "id": 3,
            "name": "supervisor",
            "description": "Supervisor"
        }
    ],
    "organization_id": 1
}
```

**Errors:**
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: Cannot view other user's profile
- `404 Not Found`: User not found

---

### PUT /users/{id} - Update User

Update user profile information.

**Authorization:** Self or Admin

**Request:**
```http
PUT /users/5 HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
    "first_name": "Jane",
    "last_name": "Smith",
    "phone_number": "+251922334455",
    "organization_id": 2
}
```

**Response:** `200 OK`
```json
{
    "id": 5,
    "email": "john.doe@ethioagri.org",
    "first_name": "Jane",
    "last_name": "Smith",
    "updated_at": "2024-01-15T15:45:00Z",
    "message": "User updated successfully"
}
```

**Parameters:**
All fields are optional (partial updates supported)

| Field | Type | Description |
|-------|------|-------------|
| first_name | string | 1-100 characters |
| last_name | string | 1-100 characters |
| phone_number | string | Max 20 characters |
| organization_id | integer | Organization ID |

**Errors:**
- `400 Bad Request`: Validation failed
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: Cannot update other user's profile
- `404 Not Found`: User not found

---

### DELETE /users/{id} - Delete User

Delete (soft delete) a user account.

**Required Role:** Admin, System Admin

**Request:**
```http
DELETE /users/5 HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Response:** `200 OK`
```json
{
    "message": "User deleted successfully",
    "user_id": 5,
    "email": "john.doe@ethioagri.org"
}
```

**Notes:**
- Performs soft delete (deactivates and locks account)
- User records remain in database for audit trail
- Cannot delete own account

**Errors:**
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: User not admin or trying to delete self
- `404 Not Found`: User not found

---

## User Listing & Filtering

### GET /users - List Users

List users with filtering, search, and pagination.

**Required Role:** Admin, System Admin

**Request:**
```http
GET /users/?page=1&page_size=10&search=john&status=active&sort_by=created_at&sort_direction=desc HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Response:** `200 OK`
```json
{
    "items": [
        {
            "id": 5,
            "email": "john.doe@ethioagri.org",
            "first_name": "John",
            "last_name": "Doe",
            "full_name": "John Doe",
            "phone_number": "+251911234567",
            "is_active": true,
            "is_verified": true,
            "is_locked": false,
            "last_login": "2024-01-15T14:20:00Z",
            "last_password_change": "2024-01-10T08:00:00Z",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T11:00:00Z",
            "roles": [
                {"id": 2, "name": "user", "description": "Regular User"}
            ],
            "organization_id": 1
        }
    ],
    "total": 25,
    "page": 1,
    "page_size": 10,
    "total_pages": 3,
    "has_next": true,
    "has_previous": false
}
```

**Query Parameters:**

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| page | integer | 1 | >= 1 | Page number |
| page_size | integer | 10 | 5-100 | Items per page |
| search | string | - | max 100 | Search by email, first name, last name |
| status | string | - | - | active, inactive, locked, pending |
| role_id | integer | - | - | Filter by role ID |
| organization_id | integer | - | - | Filter by organization |
| sort_by | string | created_at | - | Field to sort by |
| sort_direction | string | desc | asc, desc | Sort direction |

**Status Values:**
- `active`: is_active=true AND is_locked=false
- `inactive`: is_active=false
- `locked`: is_locked=true
- `pending`: is_active=false AND is_verified=false

**Errors:**
- `400 Bad Request`: Invalid parameters
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: User not admin

---

## Role Management

### POST /users/{id}/roles - Assign Roles

Assign one or more roles to a user.

**Required Role:** Admin, System Admin

**Request:**
```http
POST /users/5/roles HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
    "role_ids": [2, 3, 4],
    "replace_existing": true
}
```

**Response:** `200 OK`
```json
{
    "id": 5,
    "email": "john.doe@ethioagri.org",
    "full_name": "John Doe",
    "roles": [
        {"id": 2, "name": "user", "description": "Regular User"},
        {"id": 3, "name": "supervisor", "description": "Supervisor"},
        {"id": 4, "name": "analyst", "description": "Data Analyst"}
    ],
    "message": "Roles assigned successfully"
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| role_ids | array | Yes | List of role IDs (at least 1) |
| replace_existing | boolean | No | Default: false (adds to existing) |

**Behavior:**
- If `replace_existing=true`: Replaces all existing roles
- If `replace_existing=false`: Adds new roles to existing ones

**Errors:**
- `400 Bad Request`: Invalid role IDs or empty list
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: User not admin
- `404 Not Found`: User or role not found

---

### DELETE /users/{id}/roles/{role_id} - Remove Role

Remove a specific role from a user.

**Required Role:** Admin, System Admin

**Request:**
```http
DELETE /users/5/roles/2 HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Response:** `200 OK`
```json
{
    "id": 5,
    "email": "john.doe@ethioagri.org",
    "full_name": "John Doe",
    "roles": [
        {"id": 3, "name": "supervisor", "description": "Supervisor"},
        {"id": 4, "name": "analyst", "description": "Data Analyst"}
    ],
    "message": "Roles assigned successfully"
}
```

**Notes:**
- Cannot remove last role (user must have at least one)
- Returns updated user with remaining roles

**Errors:**
- `400 Bad Request`: Cannot remove last role
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: User not admin
- `404 Not Found`: User or role not found

---

## Account Status

### PATCH /users/{id}/status - Update User Status

Update user account status (activate/deactivate/lock/unlock).

**Required Role:** Admin, System Admin

**Request:**
```http
PATCH /users/5/status HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
    "is_active": true,
    "is_locked": false,
    "reason": "Account reactivated per request"
}
```

**Response:** `200 OK`
```json
{
    "id": 5,
    "email": "john.doe@ethioagri.org",
    "is_active": true,
    "is_locked": false,
    "message": "User status updated successfully"
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| is_active | boolean | No | true=activate, false=deactivate |
| is_locked | boolean | No | true=lock, false=unlock |
| reason | string | No | Max 500 chars, reason for change |

**Notes:**
- Both flags can be updated independently
- Omitted fields remain unchanged

**Errors:**
- `400 Bad Request`: Validation failed
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: User not admin
- `404 Not Found`: User not found

---

### POST /users/bulk/update-status - Bulk Status Update

Perform bulk status update on multiple users.

**Required Role:** Admin, System Admin

**Request:**
```http
POST /users/bulk/update-status HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
    "user_ids": [5, 6, 7],
    "action": "deactivate",
    "reason": "Team restructuring"
}
```

**Response:** `200 OK`
```json
{
    "total_processed": 3,
    "successful": 3,
    "failed": 0,
    "message": "Bulk action 'deactivate' completed: 3 successful, 0 failed"
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| user_ids | array | Yes | List of user IDs |
| action | string | Yes | activate, deactivate, lock, unlock |
| reason | string | No | Max 500 chars, reason for action |

**Actions:**
- `activate`: Sets is_active=true, is_locked=false
- `deactivate`: Sets is_active=false
- `lock`: Sets is_locked=true
- `unlock`: Sets is_locked=false

**Response Fields:**
- `total_processed`: Total users attempted
- `successful`: Number successfully updated
- `failed`: Number that failed
- `message`: Operation summary

**Errors:**
- `400 Bad Request`: Invalid action or empty user list
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: User not admin

---

## User Permissions

### GET /users/{id}/permissions - Get User Permissions

Get all permissions for a user (from all assigned roles).

**Authorization:** Self or Admin

**Request:**
```http
GET /users/5/permissions HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Response:** `200 OK`
```json
{
    "user_id": 5,
    "permissions": [
        "user_read",
        "user_create",
        "user_update",
        "user_delete",
        "data_read",
        "data_write",
        "report_read",
        "report_generate"
    ],
    "total": 8
}
```

**Notes:**
- Permissions are aggregated from all assigned roles
- Duplicates are automatically removed
- Returns permission names (not IDs)

**Errors:**
- `401 Unauthorized`: No/invalid token
- `403 Forbidden`: Cannot view other user's permissions
- `404 Not Found`: User not found

---

## Error Responses

### Standard Error Format

```json
{
    "detail": "Error message here",
    "status_code": 400,
    "error_type": "ValidationError"
}
```

### Common Error Messages

| Error | Message | Status |
|-------|---------|--------|
| Missing token | "Missing authorization header" | 401 |
| Invalid token | "Invalid token: ..." | 401 |
| Token expired | "Token has expired" | 401 |
| Wrong format | "Invalid authorization header format" | 401 |
| Not admin | "Admin access required" | 403 |
| Self operation | "Cannot delete your own account" | 403 |
| Not found | "User with ID X not found" | 404 |
| Duplicate email | "User with email X already exists" | 409 |
| Invalid schema | "Validation error" | 422 |
| Server error | "Internal server error" | 500 |

---

## Status Codes

| Code | Meaning | Usage |
|------|---------|-------|
| 200 | OK | Successful GET, PUT, PATCH, DELETE |
| 201 | Created | Successful POST (user creation) |
| 400 | Bad Request | Validation error |
| 401 | Unauthorized | Missing/invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Duplicate email |
| 422 | Unprocessable Entity | Schema validation failed |
| 500 | Server Error | Internal server error |

---

## Authentication

All endpoints (except health check) require JWT authentication.

**Header Format:**
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1IiwiZXhwIjoxNjM2NDczNjAwfQ.signature
```

**Token Components:**
- Acquired via `/auth/login` endpoint (Phase 2)
- Includes user ID (`sub`) and expiration (`exp`)
- Valid for access and operations during session

---

## Pagination

Pagination is used for list endpoints to prevent loading large datasets.

**Request:**
```
GET /users/?page=2&page_size=20
```

**Response Metadata:**
```json
{
    "page": 2,
    "page_size": 20,
    "total": 150,
    "total_pages": 8,
    "has_next": true,
    "has_previous": true
}
```

**Guidelines:**
- Page numbering starts at 1
- page_size range: 5-100 (default: 10)
- has_next: true if more pages available
- has_previous: true if not on first page

---

## Rate Limiting (Future)

Future versions may implement rate limiting. Watch for:
- `X-RateLimit-Limit`: Max requests per period
- `X-RateLimit-Remaining`: Requests remaining
- `X-RateLimit-Reset`: Unix timestamp of reset time
- `429 Too Many Requests`: Rate limit exceeded

---

**End of API Reference**
