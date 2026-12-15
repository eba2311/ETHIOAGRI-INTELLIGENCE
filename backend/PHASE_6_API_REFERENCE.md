# Phase 6: Product Catalog API Reference

**API Version:** v1  
**Base URL:** `/api/v1`  
**Authentication:** JWT Bearer Token  
**Content-Type:** application/json

---

## Table of Contents

1. [Product Categories](#product-categories)
2. [Units of Measure](#units-of-measure)
3. [Products](#products)
4. [Product-Season Rules](#product-season-rules)
5. [Error Responses](#error-responses)

---

## Product Categories

### Create Product Category

**Endpoint:** `POST /products/categories/`

**Authentication:** Required (JWT)

**Description:** Create a new product category.

**Request Body:**
```json
{
  "name": "Cereals",
  "code": "CERE",
  "description": "Cereal crops and grains",
  "is_active": true
}
```

**Parameters:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|-----------|-------------|
| name | string | Yes | Min 1, Max 100 | Category name |
| code | string | Yes | Min 1, Max 20 | Unique category code |
| description | string | No | Max 500 | Category description |
| is_active | boolean | No | - | Active status (default: true) |

**Response (201 Created):**
```json
{
  "id": 1,
  "name": "Cereals",
  "code": "CERE",
  "description": "Cereal crops and grains",
  "is_active": true,
  "created_at": "2024-01-16T10:00:00Z",
  "updated_at": "2024-01-16T10:00:00Z"
}
```

**Error Responses:**
- `400 Bad Request` - Validation error or duplicate code
- `401 Unauthorized` - Invalid or missing JWT token
- `500 Internal Server Error` - Server error

---

### Get Product Category

**Endpoint:** `GET /products/categories/{category_id}/`

**Authentication:** Required (JWT)

**Description:** Retrieve a specific product category.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| category_id | integer | Category ID |

**Response (200 OK):**
```json
{
  "id": 1,
  "name": "Cereals",
  "code": "CERE",
  "description": "Cereal crops and grains",
  "is_active": true,
  "created_at": "2024-01-16T10:00:00Z",
  "updated_at": "2024-01-16T10:00:00Z"
}
```

**Error Responses:**
- `404 Not Found` - Category not found
- `401 Unauthorized` - Invalid or missing JWT token

---

### Update Product Category

**Endpoint:** `PUT /products/categories/{category_id}/`

**Authentication:** Required (JWT)

**Description:** Update a product category.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| category_id | integer | Category ID |

**Request Body:**
```json
{
  "name": "Updated Cereals",
  "code": "CERE2",
  "description": "Updated description",
  "is_active": true
}
```

**Response (200 OK):**
```json
{
  "id": 1,
  "name": "Updated Cereals",
  "code": "CERE2",
  "description": "Updated description",
  "is_active": true,
  "created_at": "2024-01-16T10:00:00Z",
  "updated_at": "2024-01-16T10:30:00Z"
}
```

---

### Delete Product Category

**Endpoint:** `DELETE /products/categories/{category_id}/`

**Authentication:** Required (JWT)

**Description:** Soft delete a product category.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| category_id | integer | Category ID |

**Response (204 No Content):** Empty response body

**Error Responses:**
- `404 Not Found` - Category not found
- `400 Bad Request` - Category has active products

---

### List Product Categories

**Endpoint:** `GET /products/categories/`

**Authentication:** Required (JWT)

**Description:** List product categories with pagination and filtering.

**Query Parameters:**
| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| skip | integer | No | 0 | Records to skip |
| limit | integer | No | 20 | Records to return (max: 100) |
| is_active | boolean | No | - | Filter by active status |

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": 1,
      "name": "Cereals",
      "code": "CERE",
      "description": "Cereal crops",
      "is_active": true,
      "created_at": "2024-01-16T10:00:00Z",
      "updated_at": "2024-01-16T10:00:00Z"
    },
    {
      "id": 2,
      "name": "Pulses",
      "code": "PULS",
      "description": "Legumes",
      "is_active": true,
      "created_at": "2024-01-16T10:05:00Z",
      "updated_at": "2024-01-16T10:05:00Z"
    }
  ],
  "total": 2,
  "skip": 0,
  "limit": 20
}
```

---

## Units of Measure

### Create Unit of Measure

**Endpoint:** `POST /products/units/`

**Authentication:** Required (JWT)

**Description:** Create a new unit of measurement.

**Request Body:**
```json
{
  "name": "Kilogram",
  "abbreviation": "KG",
  "description": "Weight measurement",
  "to_base_unit_factor": 1.0,
  "base_unit": "KILOGRAM",
  "is_active": true
}
```

**Parameters:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|-----------|-------------|
| name | string | Yes | Min 1, Max 100 | Unit name (unique) |
| abbreviation | string | Yes | Min 1, Max 10 | Unit abbreviation (unique) |
| description | string | No | Max 500 | Unit description |
| to_base_unit_factor | number | No | Positive | Conversion factor (default: 1.0) |
| base_unit | string | No | Max 20 | Base unit name |
| is_active | boolean | No | - | Active status (default: true) |

**Response (201 Created):**
```json
{
  "id": 1,
  "name": "Kilogram",
  "abbreviation": "KG",
  "description": "Weight measurement",
  "to_base_unit_factor": 1.0,
  "base_unit": "KILOGRAM",
  "is_active": true,
  "created_at": "2024-01-16T10:00:00Z",
  "updated_at": "2024-01-16T10:00:00Z"
}
```

---

### Get Unit of Measure

**Endpoint:** `GET /products/units/{unit_id}/`

**Authentication:** Required (JWT)

**Description:** Retrieve a specific unit of measurement.

**Response (200 OK):** Same as Create response

---

### Update Unit of Measure

**Endpoint:** `PUT /products/units/{unit_id}/`

**Authentication:** Required (JWT)

**Description:** Update a unit of measurement.

---

### Delete Unit of Measure

**Endpoint:** `DELETE /products/units/{unit_id}/`

**Authentication:** Required (JWT)

**Description:** Soft delete a unit of measurement.

**Response (204 No Content):** Empty response body

---

### List Units of Measure

**Endpoint:** `GET /products/units/`

**Authentication:** Required (JWT)

**Description:** List units of measurement with pagination.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| skip | integer | 0 | Records to skip |
| limit | integer | 20 | Records to return |
| is_active | boolean | - | Filter by status |

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": 1,
      "name": "Kilogram",
      "abbreviation": "KG",
      "description": "Weight measurement",
      "to_base_unit_factor": 1.0,
      "base_unit": "KILOGRAM",
      "is_active": true,
      "created_at": "2024-01-16T10:00:00Z",
      "updated_at": "2024-01-16T10:00:00Z"
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 20
}
```

---

## Products

### Create Product

**Endpoint:** `POST /products/`

**Authentication:** Required (JWT)

**Description:** Create a new product.

**Request Body:**
```json
{
  "name": "Wheat",
  "code": "WHT001",
  "description": "High quality wheat grain",
  "category_id": 1,
  "unit_of_measure_id": 1,
  "standard_quality_specs": "{\"protein\": \"14%\", \"moisture\": \"12%\"}",
  "packaging_size": 50.0,
  "minimum_order_quantity": 100.0,
  "is_active": true
}
```

**Parameters:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|-----------|-------------|
| name | string | Yes | Min 1, Max 255 | Product name |
| code | string | Yes | Min 1, Max 20 | Unique product code |
| description | string | No | Max 1000 | Product description |
| category_id | integer | Yes | - | Category ID |
| unit_of_measure_id | integer | Yes | - | Unit ID |
| standard_quality_specs | string | No | - | Quality specs (JSON) |
| packaging_size | number | No | Positive | Packaging size |
| minimum_order_quantity | number | No | Positive | Minimum order |
| is_active | boolean | No | - | Active status |

**Response (201 Created):**
```json
{
  "id": 1,
  "name": "Wheat",
  "code": "WHT001",
  "description": "High quality wheat grain",
  "category_id": 1,
  "unit_of_measure_id": 1,
  "standard_quality_specs": "{\"protein\": \"14%\", \"moisture\": \"12%\"}",
  "packaging_size": 50.0,
  "minimum_order_quantity": 100.0,
  "is_active": true,
  "created_at": "2024-01-16T10:00:00Z",
  "updated_at": "2024-01-16T10:00:00Z"
}
```

---

### Get Product

**Endpoint:** `GET /products/{product_id}/`

**Authentication:** Required (JWT)

**Description:** Retrieve a specific product.

**Response (200 OK):** Same as Create response

---

### Update Product

**Endpoint:** `PUT /products/{product_id}/`

**Authentication:** Required (JWT)

**Description:** Update a product.

---

### Delete Product

**Endpoint:** `DELETE /products/{product_id}/`

**Authentication:** Required (JWT)

**Description:** Soft delete a product.

**Response (204 No Content):** Empty response body

---

### List Products

**Endpoint:** `GET /products/`

**Authentication:** Required (JWT)

**Description:** List products with pagination and filtering.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| skip | integer | 0 | Records to skip |
| limit | integer | 20 | Records to return |
| category_id | integer | - | Filter by category |
| unit_id | integer | - | Filter by unit |
| is_active | boolean | - | Filter by status |

---

### Search Products

**Endpoint:** `POST /products/search/`

**Authentication:** Required (JWT)

**Description:** Search products by name or code.

**Request Body:**
```json
{
  "search_term": "wheat",
  "skip": 0,
  "limit": 20
}
```

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": 1,
      "name": "Wheat",
      "code": "WHT001",
      "description": "High quality wheat",
      "category_id": 1,
      "unit_of_measure_id": 1,
      "is_active": true,
      "created_at": "2024-01-16T10:00:00Z",
      "updated_at": "2024-01-16T10:00:00Z"
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 20
}
```

---

### Get Products by Category

**Endpoint:** `GET /products/category/{category_id}/`

**Authentication:** Required (JWT)

**Description:** Get all products in a specific category.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| category_id | integer | Category ID |

---

### Get Products for Season

**Endpoint:** `GET /products/season/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Get products available for a specific season.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| season_id | integer | Season ID |

---

## Product-Season Rules

### Create Product-Season Rule

**Endpoint:** `POST /products/{product_id}/seasons/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Create a rule defining product availability in a season.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| product_id | integer | Product ID |
| season_id | integer | Season ID |

**Request Body:**
```json
{
  "is_available": true,
  "minimum_purchase_quantity": 100.0,
  "maximum_purchase_quantity": 1000.0,
  "expected_average_purchase": 500.0,
  "estimated_unit_cost": 2.5,
  "estimated_total_budget": 1250.0,
  "notes": "Available during main season"
}
```

**Parameters:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|-----------|-------------|
| is_available | boolean | No | - | Availability status |
| minimum_purchase_quantity | number | No | Positive | Minimum purchase |
| maximum_purchase_quantity | number | No | Positive | Maximum purchase |
| expected_average_purchase | number | No | Positive | Expected average |
| estimated_unit_cost | number | No | Positive | Unit cost |
| estimated_total_budget | number | No | Positive | Total budget |
| notes | string | No | Max 1000 | Notes |

**Response (201 Created):**
```json
{
  "id": 1,
  "product_id": 1,
  "season_id": 1,
  "is_available": true,
  "minimum_purchase_quantity": 100.0,
  "maximum_purchase_quantity": 1000.0,
  "expected_average_purchase": 500.0,
  "estimated_unit_cost": 2.5,
  "estimated_total_budget": 1250.0,
  "notes": "Available during main season",
  "created_at": "2024-01-16T10:00:00Z",
  "updated_at": "2024-01-16T10:00:00Z"
}
```

---

### Get Product-Season Rule

**Endpoint:** `GET /products/{product_id}/seasons/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Retrieve a specific product-season rule.

---

### Update Product-Season Rule

**Endpoint:** `PUT /products/{product_id}/seasons/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Update a product-season rule.

---

### Delete Product-Season Rule

**Endpoint:** `DELETE /products/{product_id}/seasons/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Delete a product-season rule.

**Response (204 No Content):** Empty response body

---

### List Product Season Rules

**Endpoint:** `GET /products/{product_id}/seasons/`

**Authentication:** Required (JWT)

**Description:** List all season rules for a product.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| product_id | integer | Product ID |

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| skip | integer | 0 | Records to skip |
| limit | integer | 20 | Records to return |

---

### Check Product Availability

**Endpoint:** `GET /products/{product_id}/availability/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Check if a product is available in a season.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| product_id | integer | Product ID |
| season_id | integer | Season ID |

**Response (200 OK):**
```json
{
  "product_id": 1,
  "season_id": 1,
  "is_available": true,
  "status": "AVAILABLE"
}
```

---

### Validate Purchase Quantity

**Endpoint:** `POST /products/{product_id}/validate-quantity/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Validate purchase quantity against seasonal constraints.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| product_id | integer | Product ID |
| season_id | integer | Season ID |

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| quantity | number | Yes | Quantity to validate |

**Response (200 OK):**
```json
{
  "is_valid": true,
  "quantity": 500.0,
  "messages": []
}
```

**Response (200 OK - Invalid):**
```json
{
  "is_valid": false,
  "quantity": 50.0,
  "messages": [
    "Quantity below minimum of 100.0"
  ]
}
```

---

### Calculate Budget

**Endpoint:** `GET /products/{product_id}/budget/{season_id}/`

**Authentication:** Required (JWT)

**Description:** Calculate budget for product in season.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| product_id | integer | Product ID |
| season_id | integer | Season ID |

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| quantity | number | No | Quantity (uses expected average if not provided) |

**Response (200 OK):**
```json
{
  "product_id": 1,
  "season_id": 1,
  "quantity": 500.0,
  "unit_cost": 2.5,
  "calculated_total": 1250.0,
  "estimated_total_budget": 1250.0
}
```

---

## Error Responses

### Standard Error Response

All error responses follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### HTTP Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Successful GET or PUT request |
| 201 | Created | Resource successfully created |
| 204 | No Content | Successful DELETE request |
| 400 | Bad Request | Validation error or invalid input |
| 401 | Unauthorized | Missing or invalid JWT token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Duplicate record (e.g., duplicate code) |
| 422 | Unprocessable Entity | Schema validation error |
| 500 | Internal Server Error | Server error |

### Common Error Examples

**Validation Error (400):**
```json
{
  "detail": "Product name is required"
}
```

**Not Found (404):**
```json
{
  "detail": "Product 999 not found"
}
```

**Duplicate Record (409):**
```json
{
  "detail": "Product code 'WHT001' already exists"
}
```

**Unauthorized (401):**
```json
{
  "detail": "Invalid or missing JWT token"
}
```

---

## Authentication

All endpoints (except health check) require JWT authentication.

**How to authenticate:**
1. Login at `/api/v1/auth/login` to get access token
2. Include token in Authorization header:
   ```
   Authorization: Bearer <your_access_token>
   ```

**Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/products/" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

## Rate Limiting

No rate limiting is currently implemented. It is recommended for production deployment.

---

## Pagination

Endpoints that return lists support pagination:

- `skip`: Number of records to skip (default: 0)
- `limit`: Number of records to return (default: 20, max: 100)

**Example:**
```
GET /api/v1/products/?skip=20&limit=10
```

---

## Filtering

Supported filters vary by endpoint:

- **Products:** `category_id`, `unit_id`, `is_active`
- **Categories:** `is_active`
- **Units:** `is_active`

**Example:**
```
GET /api/v1/products/?category_id=1&is_active=true&skip=0&limit=20
```

---

## Sorting

Sorting is not currently supported through query parameters.

---

## Data Types

| Type | Format | Example |
|------|--------|---------|
| integer | Integer number | 1, 100, -50 |
| string | Text | "Wheat", "WHT001" |
| number | Float/Decimal | 2.5, 100.0, 0.5 |
| boolean | true/false | true, false |
| date | ISO 8601 | "2024-01-16" |
| datetime | ISO 8601 | "2024-01-16T10:00:00Z" |

---

## Versioning

API version is included in the URL: `/api/v1/`

Future versions will use different paths like `/api/v2/`

---

## Changelog

### Version 1.0.0 (Phase 6)
- Initial release
- Product category management
- Unit of measure management
- Product catalog CRUD
- Product-season rules
- Availability checking
- Budget calculations
- Quantity validation

