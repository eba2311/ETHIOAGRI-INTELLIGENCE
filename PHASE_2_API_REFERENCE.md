# PHASE 2 API REFERENCE - Authentication Endpoints

## Quick Reference for All Authentication Endpoints

---

## 1. LOGIN

**Endpoint:** `POST /api/v1/auth/login`

**Authentication:** None (public)

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@ethioagri.org",
    "password": "TestPassword123!"
  }'
```

**Response (200):**
```json
{
  "user": {
    "id": 1,
    "email": "user@ethioagri.org",
    "first_name": "John",
    "last_name": "Doe",
    "is_active": true,
    "is_verified": true,
    "phone_number": "+251912345678",
    "created_at": "2026-12-01T10:00:00",
    "last_login": "2026-12-01T14:30:00",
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
```

**Errors:**
- 401: Invalid credentials
- 400: Account locked or inactive
- 422: Validation error

---

## 2. REFRESH TOKEN

**Endpoint:** `POST /api/v1/auth/refresh-token`

**Authentication:** None (public)

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/refresh-token \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
  }'
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

---

## 3. CHANGE PASSWORD

**Endpoint:** `POST /api/v1/auth/change-password`

**Authentication:** Required

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/change-password \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "current_password": "OldPassword123!",
    "new_password": "NewPassword456!",
    "confirm_password": "NewPassword456!"
  }'
```

**Response (200):**
```json
{
  "success": true,
  "message": "Password changed successfully.",
  "data": null
}
```

**Errors:**
- 401: Unauthorized or invalid current password
- 422: Passwords don't match or new password doesn't meet requirements

---

## 4. FORGOT PASSWORD

**Endpoint:** `POST /api/v1/auth/forgot-password`

**Authentication:** None (public)

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/forgot-password \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@ethioagri.org"
  }'
```

**Response (200):**
```json
{
  "success": true,
  "message": "If an account exists with that email, a password reset link will be sent.",
  "data": null
}
```

**Note:** Always returns success (security best practice - doesn't reveal if email exists)

---

## 5. RESET PASSWORD

**Endpoint:** `POST /api/v1/auth/reset-password`

**Authentication:** None (uses token from email)

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/reset-password \
  -H "Content-Type: application/json" \
  -d '{
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "new_password": "NewPassword456!",
    "confirm_password": "NewPassword456!"
  }'
```

**Response (200):**
```json
{
  "success": true,
  "message": "Password reset successful. Please login with your new password.",
  "data": null
}
```

**Errors:**
- 401: Invalid or expired token
- 422: Passwords don't match or new password doesn't meet requirements

---

## 6. REGISTER USER (Admin Only)

**Endpoint:** `POST /api/v1/auth/register`

**Authentication:** Required (must be admin)

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@ethioagri.org",
    "first_name": "New",
    "last_name": "User",
    "phone_number": "+251912345678",
    "roles": ["DATA_ANALYST"],
    "organization_id": 1
  }'
```

**Response (201):**
```json
{
  "id": 2,
  "email": "newuser@ethioagri.org",
  "first_name": "New",
  "last_name": "User",
  "is_active": true,
  "is_verified": false,
  "phone_number": "+251912345678",
  "created_at": "2026-12-01T15:00:00",
  "last_login": null,
  "roles": [{"id": 2, "name": "DATA_ANALYST"}],
  "permissions": ["DATA_READ", "DATA_IMPORT"],
  "organization_id": 1
}
```

**Errors:**
- 401: Unauthorized (not admin)
- 409: Email already exists
- 422: Validation error

---

## 7. VALIDATE PASSWORD

**Endpoint:** `GET /api/v1/auth/validate-password`

**Authentication:** None (public)

**Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/auth/validate-password?password=TestPassword123!"
```

**Response (200):**
```json
{
  "valid": true,
  "has_min_length": true,
  "has_uppercase": true,
  "has_lowercase": true,
  "has_numbers": true,
  "has_special_chars": true,
  "errors": []
}
```

**Weak Password Response:**
```json
{
  "valid": false,
  "has_min_length": false,
  "has_uppercase": false,
  "has_lowercase": true,
  "has_numbers": false,
  "has_special_chars": false,
  "errors": [
    "Password must be at least 12 characters",
    "Password must contain uppercase letters",
    "Password must contain numbers",
    "Password must contain special characters"
  ]
}
```

---

## 8. GET CURRENT USER

**Endpoint:** `GET /api/v1/auth/me`

**Authentication:** Required

**Request:**
```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

**Response (200):**
```json
{
  "id": 1,
  "email": "user@ethioagri.org",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "is_verified": true,
  "phone_number": "+251912345678",
  "created_at": "2026-12-01T10:00:00",
  "last_login": "2026-12-01T14:30:00",
  "roles": [{"id": 1, "name": "DATA_ANALYST"}],
  "permissions": ["DATA_READ", "DATA_IMPORT"],
  "organization_id": 1,
  "is_locked": false,
  "last_password_change": "2026-11-25T10:00:00"
}
```

**Errors:**
- 401: Unauthorized
- 404: User not found

---

## 9. LOGOUT

**Endpoint:** `POST /api/v1/auth/logout`

**Authentication:** Required

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/logout \
  -H "Authorization: Bearer <access_token>"
```

**Response (200):**
```json
{
  "success": true,
  "message": "Logged out successfully. Please clear your tokens and session.",
  "data": null
}
```

**Note:** Client should delete stored tokens and clear session storage

---

## AUTHENTICATION HEADER FORMAT

For all protected endpoints, include:

```
Authorization: Bearer <access_token>
```

**Example:**
```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOjEsImV4cCI6MTcwMjU2MzYwMH0..."
```

---

## ERROR RESPONSES

### 401 Unauthorized
```json
{
  "detail": "Invalid or expired token"
}
```

### 403 Forbidden
```json
{
  "detail": "Only administrators can register users"
}
```

### 404 Not Found
```json
{
  "detail": "User not found: 999"
}
```

### 409 Conflict
```json
{
  "detail": "User already exists: user@ethioagri.org"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "password"],
      "msg": "ensure this value has at least 12 characters",
      "type": "value_error.string.min_length"
    }
  ]
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## TESTING WITH POSTMAN

### Import Collection

1. Open Postman
2. Create new Collection "ETHIOAGRI Auth"
3. Add requests (see above)
4. Use environment variables for token:
   ```
   {{access_token}}
   {{refresh_token}}
   ```
5. Set Authorization to "Bearer Token" using `{{access_token}}`

### Environment Setup

Variables to set:
- `base_url`: http://localhost:8000
- `api_prefix`: /api/v1
- `access_token`: (set after login)
- `refresh_token`: (set after login)
- `test_email`: user@ethioagri.org
- `test_password`: TestPassword123!

---

## PYTHON CLIENT EXAMPLE

```python
import requests
import json

# Configuration
BASE_URL = "http://localhost:8000/api/v1"

# Login
login_response = requests.post(
    f"{BASE_URL}/auth/login",
    json={
        "email": "user@ethioagri.org",
        "password": "TestPassword123!"
    }
)

tokens = login_response.json()["tokens"]
headers = {"Authorization": f"Bearer {tokens['access_token']}"}

# Get current user
user_response = requests.get(
    f"{BASE_URL}/auth/me",
    headers=headers
)

print(json.dumps(user_response.json(), indent=2))

# Change password
change_response = requests.post(
    f"{BASE_URL}/auth/change-password",
    headers=headers,
    json={
        "current_password": "TestPassword123!",
        "new_password": "NewPassword456!",
        "confirm_password": "NewPassword456!"
    }
)

print(change_response.json())
```

---

## JAVASCRIPT/TYPESCRIPT CLIENT EXAMPLE

```typescript
// Authentication client
class AuthClient {
  private baseUrl = "http://localhost:8000/api/v1";
  private accessToken: string | null = null;
  private refreshToken: string | null = null;

  async login(email: string, password: string) {
    const response = await fetch(`${this.baseUrl}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });

    const data = await response.json();
    this.accessToken = data.tokens.access_token;
    this.refreshToken = data.tokens.refresh_token;
    return data;
  }

  async getCurrentUser() {
    const response = await fetch(`${this.baseUrl}/auth/me`, {
      headers: {
        Authorization: `Bearer ${this.accessToken}`,
      },
    });

    return response.json();
  }

  async changePassword(
    currentPassword: string,
    newPassword: string
  ) {
    const response = await fetch(`${this.baseUrl}/auth/change-password`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${this.accessToken}`,
      },
      body: JSON.stringify({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: newPassword,
      }),
    });

    return response.json();
  }

  async refreshAccessToken() {
    const response = await fetch(`${this.baseUrl}/auth/refresh-token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: this.refreshToken }),
    });

    const data = await response.json();
    this.accessToken = data.access_token;
    this.refreshToken = data.refresh_token;
    return data;
  }
}

// Usage
const auth = new AuthClient();
await auth.login("user@ethioagri.org", "TestPassword123!");
const user = await auth.getCurrentUser();
console.log(user);
```

---

## TESTING CHECKLIST

- [ ] Login with valid credentials
- [ ] Login with invalid credentials
- [ ] Login with locked account
- [ ] Login with inactive account
- [ ] Refresh token successfully
- [ ] Refresh with invalid token
- [ ] Change password successfully
- [ ] Change password with wrong current
- [ ] Request password reset
- [ ] Reset password with token
- [ ] Reset password with invalid token
- [ ] Register new user (admin)
- [ ] Try register without admin role
- [ ] Validate strong password
- [ ] Validate weak password
- [ ] Get current user info
- [ ] Get current user without auth
- [ ] Logout successfully
- [ ] Access protected route without token
- [ ] Access protected route with valid token

---

**Last Updated:** December 2026  
**Version:** 1.0.0
