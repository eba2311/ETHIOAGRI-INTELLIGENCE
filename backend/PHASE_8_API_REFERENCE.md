# Phase 8 - Purchasing Management API Reference

## Overview

Comprehensive API reference for ETHIOAGRI INTELLIGENCE Phase 8: Purchasing Management. This module handles supplier management, purchase orders, payment processing, and budget allocation with full audit trails and compliance tracking.

**Base URL:** `/api/v1/purchasing`

---

## Table of Contents

1. [Supplier Management](#supplier-management)
2. [Purchase Order Management](#purchase-order-management)
3. [Payment Processing](#payment-processing)
4. [Budget Management](#budget-management)
5. [Response Models](#response-models)
6. [Error Handling](#error-handling)
7. [Status Codes](#status-codes)

---

## Supplier Management

### Create Supplier

Create a new supplier in the system.

**Endpoint:** `POST /suppliers/`

**Authentication:** Required (JWT token)

**Request Body:**
```json
{
  "name": "Addis Cereals Ltd",
  "code": "ADD-CRL",
  "contact_person": "Alemayehu Getnet",
  "email": "contact@addiscereals.com",
  "phone_number": "+251911234567",
  "address": "Addis Ababa",
  "city": "Addis Ababa",
  "region_id": 1,
  "rating": 4,
  "is_active": true
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "name": "Addis Cereals Ltd",
  "code": "ADD-CRL",
  "contact_person": "Alemayehu Getnet",
  "email": "contact@addiscereals.com",
  "phone_number": "+251911234567",
  "address": "Addis Ababa",
  "city": "Addis Ababa",
  "region_id": 1,
  "rating": 4,
  "is_active": true,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:30:00Z"
}
```

**Validation Rules:**
- `name`: Required, max 255 characters
- `code`: Required, unique, max 20 characters
- `region_id`: Optional, must reference valid region
- `rating`: Optional, 1-5 scale

**Error Responses:**
- 400 Bad Request: Validation failed or duplicate code
- 500 Internal Server Error: Database error

---

### Get Supplier

Retrieve supplier details.

**Endpoint:** `GET /suppliers/{supplier_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Response:** 200 OK
```json
{
  "id": 1,
  "name": "Addis Cereals Ltd",
  "code": "ADD-CRL",
  "contact_person": "Alemayehu Getnet",
  "email": "contact@addiscereals.com",
  "phone_number": "+251911234567",
  "address": "Addis Ababa",
  "city": "Addis Ababa",
  "region_id": 1,
  "rating": 4,
  "is_active": true,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:30:00Z"
}
```

**Error Responses:**
- 404 Not Found: Supplier does not exist
- 500 Internal Server Error: Database error

---

### List Suppliers

List all suppliers with pagination and filters.

**Endpoint:** `GET /suppliers/`

**Authentication:** Required (JWT token)

**Query Parameters:**
- `skip` (integer, default: 0): Number of records to skip
- `limit` (integer, default: 10, max: 100): Number of records to return
- `is_active` (boolean, optional): Filter by active status

**Response:** 200 OK
```json
{
  "total": 15,
  "skip": 0,
  "limit": 10,
  "suppliers": [
    {
      "id": 1,
      "name": "Addis Cereals Ltd",
      "code": "ADD-CRL",
      "contact_person": "Alemayehu Getnet",
      "email": "contact@addiscereals.com",
      "phone_number": "+251911234567",
      "address": "Addis Ababa",
      "city": "Addis Ababa",
      "region_id": 1,
      "rating": 4,
      "is_active": true,
      "created_at": "2024-02-01T10:30:00Z",
      "updated_at": "2024-02-01T10:30:00Z"
    }
  ]
}
```

**Pagination Example:**
```bash
GET /suppliers/?skip=20&limit=50&is_active=true
```

---

### Search Suppliers

Search suppliers by name or code.

**Endpoint:** `POST /suppliers/search/`

**Authentication:** Required (JWT token)

**Request Body:**
```json
{
  "keyword": "Addis",
  "skip": 0,
  "limit": 10
}
```

**Response:** 200 OK
```json
{
  "total": 2,
  "skip": 0,
  "limit": 10,
  "suppliers": [
    {
      "id": 1,
      "name": "Addis Cereals Ltd",
      "code": "ADD-CRL",
      "contact_person": "Alemayehu Getnet",
      "email": "contact@addiscereals.com",
      "phone_number": "+251911234567",
      "address": "Addis Ababa",
      "city": "Addis Ababa",
      "region_id": 1,
      "rating": 4,
      "is_active": true,
      "created_at": "2024-02-01T10:30:00Z",
      "updated_at": "2024-02-01T10:30:00Z"
    }
  ]
}
```

---

### Update Supplier

Update supplier details.

**Endpoint:** `PUT /suppliers/{supplier_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Request Body:**
```json
{
  "contact_person": "New Contact",
  "phone_number": "+251922345678",
  "email": "newemail@addiscereals.com",
  "is_active": true
}
```

**Response:** 200 OK (updated supplier object)

**Error Responses:**
- 400 Bad Request: Duplicate code or validation error
- 404 Not Found: Supplier does not exist

---

### Delete Supplier

Soft delete a supplier.

**Endpoint:** `DELETE /suppliers/{supplier_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Response:** 204 No Content

**Error Responses:**
- 404 Not Found: Supplier does not exist

---

### Add Supplier Product

Add a product to supplier's available offerings.

**Endpoint:** `POST /suppliers/{supplier_id}/products/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Request Body:**
```json
{
  "product_id": 5,
  "supplier_product_code": "SUPP-PRD-001",
  "unit_price": 150.50,
  "minimum_order_quantity": 10.0,
  "lead_time_days": 7,
  "is_available": true
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "supplier_id": 1,
  "product_id": 5,
  "supplier_product_code": "SUPP-PRD-001",
  "unit_price": 150.50,
  "minimum_order_quantity": 10.0,
  "lead_time_days": 7,
  "is_available": true,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:30:00Z"
}
```

**Validation Rules:**
- `product_id`: Required, must reference valid product
- `unit_price`: Required, must be positive
- Product cannot be added twice to same supplier

---

### Update Supplier Product

Update supplier product pricing and availability.

**Endpoint:** `PUT /suppliers/{supplier_id}/products/{product_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID
- `product_id` (integer): Product ID

**Request Body:**
```json
{
  "unit_price": 160.00,
  "is_available": false
}
```

**Response:** 200 OK (updated supplier product object)

---

### List Supplier Products

Get all products available from a supplier.

**Endpoint:** `GET /suppliers/{supplier_id}/products/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Response:** 200 OK
```json
[
  {
    "id": 1,
    "supplier_id": 1,
    "product_id": 5,
    "supplier_product_code": "SUPP-PRD-001",
    "unit_price": 150.50,
    "minimum_order_quantity": 10.0,
    "lead_time_days": 7,
    "is_available": true,
    "created_at": "2024-02-01T10:30:00Z",
    "updated_at": "2024-02-01T10:30:00Z"
  }
]
```

---

### Rate Supplier

Rate a supplier's performance (1-5 scale).

**Endpoint:** `POST /suppliers/{supplier_id}/rate/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Request Body:**
```json
{
  "rating": 4
}
```

**Response:** 200 OK (updated supplier object)

**Validation Rules:**
- `rating`: Required, must be 1-5

---

### Get Supplier Performance

Get performance metrics for a supplier.

**Endpoint:** `GET /suppliers/{supplier_id}/performance/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Response:** 200 OK
```json
{
  "id": 1,
  "supplier_id": 1,
  "total_orders": 25,
  "completed_orders": 23,
  "on_time_delivery": 92,
  "quality_rating": 4.2,
  "total_purchase_amount": 125000.00,
  "average_order_value": 5416.67,
  "last_order_date": "2024-02-01",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-02-01T10:30:00Z"
}
```

---

## Purchase Order Management

### Create Purchase Order

Create a new purchase order.

**Endpoint:** `POST /orders/`

**Authentication:** Required (JWT token)

**Request Body:**
```json
{
  "supplier_id": 1,
  "district_id": 1,
  "season_id": 1,
  "expected_delivery_date": "2024-02-15",
  "notes": "Required for spring planting"
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "order_number": "PO-2024-001",
  "supplier_id": 1,
  "district_id": 1,
  "season_id": 1,
  "status": "DRAFT",
  "total_amount": 0.0,
  "expected_delivery_date": "2024-02-15",
  "notes": "Required for spring planting",
  "created_by": 1,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:30:00Z"
}
```

**Validation Rules:**
- `supplier_id`: Required, must reference valid supplier
- `district_id`: Required, must reference valid district
- `season_id`: Required, must reference valid season

---

### Get Purchase Order

Retrieve purchase order details with items.

**Endpoint:** `GET /orders/{order_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Response:** 200 OK
```json
{
  "id": 1,
  "order_number": "PO-2024-001",
  "supplier_id": 1,
  "district_id": 1,
  "season_id": 1,
  "status": "CONFIRMED",
  "total_amount": 5000.00,
  "expected_delivery_date": "2024-02-15",
  "notes": "Required for spring planting",
  "items": [
    {
      "id": 1,
      "order_id": 1,
      "product_id": 5,
      "quantity": 50.0,
      "unit_price": 100.0,
      "total_price": 5000.00,
      "status": "PENDING",
      "created_at": "2024-02-01T10:30:00Z"
    }
  ],
  "created_by": 1,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:30:00Z"
}
```

---

### List Purchase Orders

List purchase orders with pagination and filters.

**Endpoint:** `GET /orders/`

**Authentication:** Required (JWT token)

**Query Parameters:**
- `skip` (integer, default: 0): Number of records to skip
- `limit` (integer, default: 10, max: 100): Number of records to return
- `status` (string, optional): Filter by status (DRAFT, SUBMITTED, CONFIRMED, DELIVERED, COMPLETED)
- `supplier_id` (integer, optional): Filter by supplier

**Response:** 200 OK
```json
{
  "total": 50,
  "skip": 0,
  "limit": 10,
  "orders": [
    {
      "id": 1,
      "order_number": "PO-2024-001",
      "supplier_id": 1,
      "district_id": 1,
      "season_id": 1,
      "status": "CONFIRMED",
      "total_amount": 5000.00,
      "expected_delivery_date": "2024-02-15",
      "created_at": "2024-02-01T10:30:00Z"
    }
  ]
}
```

---

### Search Purchase Orders

Search purchase orders by order number or supplier.

**Endpoint:** `POST /orders/search/`

**Authentication:** Required (JWT token)

**Request Body:**
```json
{
  "keyword": "PO-2024",
  "skip": 0,
  "limit": 10
}
```

**Response:** 200 OK (list of matching orders)

---

### Update Purchase Order

Update purchase order (only in DRAFT status).

**Endpoint:** `PUT /orders/{order_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Request Body:**
```json
{
  "expected_delivery_date": "2024-02-20",
  "notes": "Updated delivery date"
}
```

**Response:** 200 OK (updated order object)

**Restrictions:**
- Only DRAFT orders can be updated
- Cannot change supplier, district, or season

---

### Cancel Purchase Order

Cancel a purchase order.

**Endpoint:** `DELETE /orders/{order_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Response:** 204 No Content

**Restrictions:**
- Only DRAFT orders can be canceled

---

### Add Order Item

Add an item to a purchase order.

**Endpoint:** `POST /orders/{order_id}/items/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Request Body:**
```json
{
  "product_id": 5,
  "quantity": 50.0,
  "unit_price": 100.0
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "order_id": 1,
  "product_id": 5,
  "quantity": 50.0,
  "unit_price": 100.0,
  "total_price": 5000.00,
  "status": "PENDING",
  "created_at": "2024-02-01T10:30:00Z"
}
```

**Restrictions:**
- Only DRAFT orders accept items
- Quantity and unit_price must be positive

---

### Update Order Item

Update an order item.

**Endpoint:** `PUT /orders/{order_id}/items/{item_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID
- `item_id` (integer): Order item ID

**Request Body:**
```json
{
  "quantity": 75.0,
  "unit_price": 95.0
}
```

**Response:** 200 OK (updated item object)

---

### Remove Order Item

Remove an item from a purchase order.

**Endpoint:** `DELETE /orders/{order_id}/items/{item_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID
- `item_id` (integer): Order item ID

**Response:** 204 No Content

**Restrictions:**
- Only DRAFT orders allow item removal

---

### Submit Purchase Order

Submit a draft purchase order for approval.

**Endpoint:** `POST /orders/{order_id}/submit/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Response:** 200 OK
```json
{
  "id": 1,
  "order_number": "PO-2024-001",
  "status": "SUBMITTED",
  "total_amount": 5000.00,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:35:00Z"
}
```

**Requirements:**
- Order must be in DRAFT status
- Order must have at least one item

---

### Confirm Purchase Order

Confirm a submitted purchase order (approve).

**Endpoint:** `POST /orders/{order_id}/confirm/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Response:** 200 OK
```json
{
  "id": 1,
  "order_number": "PO-2024-001",
  "status": "CONFIRMED",
  "total_amount": 5000.00,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:40:00Z"
}
```

**Requirements:**
- Order must be in SUBMITTED status

---

### Mark as Received

Mark a purchase order as received.

**Endpoint:** `POST /orders/{order_id}/receive/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Response:** 200 OK (updated order with DELIVERED status)

**Requirements:**
- Order must be in CONFIRMED status

---

### Complete Purchase Order

Mark a purchase order as complete.

**Endpoint:** `POST /orders/{order_id}/complete/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Response:** 200 OK (updated order with COMPLETED status)

**Requirements:**
- Order must be in DELIVERED status

---

## Payment Processing

### Record Payment

Record a supplier payment.

**Endpoint:** `POST /payments/`

**Authentication:** Required (JWT token)

**Request Body:**
```json
{
  "order_id": 1,
  "amount": 2500.00,
  "payment_method": "BANK_TRANSFER",
  "payment_date": "2024-02-15",
  "reference_number": "TXN123456",
  "notes": "Payment for order #PO001"
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "order_id": 1,
  "supplier_id": 1,
  "amount": 2500.00,
  "payment_method": "BANK_TRANSFER",
  "payment_date": "2024-02-15",
  "reference_number": "TXN123456",
  "status": "UNPAID",
  "notes": "Payment for order #PO001",
  "created_by": 1,
  "created_at": "2024-02-15T10:30:00Z",
  "updated_at": "2024-02-15T10:30:00Z"
}
```

**Payment Methods:**
- CASH
- BANK_TRANSFER
- CHEQUE
- MOBILE_MONEY

**Validation Rules:**
- Payment amount cannot exceed order total
- Order must be CONFIRMED or later
- Reference number must be unique

---

### Get Payment

Retrieve payment details.

**Endpoint:** `GET /payments/{payment_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `payment_id` (integer): Payment ID

**Response:** 200 OK (payment object)

---

### Get Order Payment History

Get all payments for a purchase order.

**Endpoint:** `GET /orders/{order_id}/payments/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `order_id` (integer): Purchase order ID

**Response:** 200 OK
```json
{
  "order_id": 1,
  "payments": [
    {
      "id": 1,
      "order_id": 1,
      "supplier_id": 1,
      "amount": 2500.00,
      "payment_method": "BANK_TRANSFER",
      "payment_date": "2024-02-15",
      "reference_number": "TXN123456",
      "status": "UNPAID",
      "created_at": "2024-02-15T10:30:00Z"
    }
  ],
  "total_paid": 2500.00,
  "outstanding_balance": 2500.00
}
```

---

### Get Outstanding Balance

Get supplier's outstanding balance.

**Endpoint:** `GET /suppliers/{supplier_id}/balance/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `supplier_id` (integer): Supplier ID

**Response:** 200 OK
```json
{
  "supplier_id": 1,
  "outstanding_balance": 7500.00
}
```

---

### Payment Report

Generate payment report with filters.

**Endpoint:** `GET /payments/report/`

**Authentication:** Required (JWT token)

**Query Parameters:**
- `start_date` (date, optional): Report start date (YYYY-MM-DD)
- `end_date` (date, optional): Report end date (YYYY-MM-DD)
- `supplier_id` (integer, optional): Filter by supplier
- `skip` (integer, default: 0): Pagination skip
- `limit` (integer, default: 10): Pagination limit

**Response:** 200 OK
```json
{
  "payments": [
    {
      "id": 1,
      "order_id": 1,
      "supplier_id": 1,
      "amount": 2500.00,
      "payment_method": "BANK_TRANSFER",
      "payment_date": "2024-02-15",
      "created_at": "2024-02-15T10:30:00Z"
    }
  ],
  "total_amount": 25000.00,
  "average_payment": 2500.00,
  "count": 10
}
```

---

## Budget Management

### Allocate Budget

Allocate budget to a district for a season.

**Endpoint:** `POST /budgets/`

**Authentication:** Required (JWT token)

**Request Body:**
```json
{
  "district_id": 1,
  "season_id": 1,
  "category": "SEEDS",
  "allocated_amount": 50000.00,
  "notes": "Budget for spring planting"
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "district_id": 1,
  "season_id": 1,
  "category": "SEEDS",
  "allocated_amount": 50000.00,
  "status": "PLANNING",
  "notes": "Budget for spring planting",
  "created_by": 1,
  "created_at": "2024-02-01T10:30:00Z",
  "updated_at": "2024-02-01T10:30:00Z"
}
```

**Budget Categories:**
- SEEDS
- FERTILIZERS
- PESTICIDES
- EQUIPMENT
- LABOR
- OTHER

**Budget Statuses:**
- PLANNING: Initial allocation
- ACTIVE: Budget is in use
- REVIEW: Under review for adjustment
- CLOSED: Budget period ended

---

### Get Budget Allocation

Retrieve budget allocation details.

**Endpoint:** `GET /budgets/{budget_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `budget_id` (integer): Budget allocation ID

**Response:** 200 OK (budget object)

---

### List Budget Allocations

List budget allocations with pagination and filters.

**Endpoint:** `GET /budgets/`

**Authentication:** Required (JWT token)

**Query Parameters:**
- `skip` (integer, default: 0): Number of records to skip
- `limit` (integer, default: 10, max: 100): Number of records to return
- `district_id` (integer, optional): Filter by district
- `season_id` (integer, optional): Filter by season
- `status` (string, optional): Filter by status

**Response:** 200 OK
```json
{
  "total": 20,
  "skip": 0,
  "limit": 10,
  "budgets": [
    {
      "id": 1,
      "district_id": 1,
      "season_id": 1,
      "category": "SEEDS",
      "allocated_amount": 50000.00,
      "status": "ACTIVE",
      "created_at": "2024-02-01T10:30:00Z"
    }
  ]
}
```

---

### Update Budget Allocation

Update budget allocation details.

**Endpoint:** `PUT /budgets/{budget_id}`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `budget_id` (integer): Budget allocation ID

**Request Body:**
```json
{
  "allocated_amount": 60000.00,
  "status": "ACTIVE"
}
```

**Response:** 200 OK (updated budget object)

---

### Check Budget Compliance

Check if expenses comply with budget allocation.

**Endpoint:** `POST /budgets/{budget_id}/check-compliance/`

**Authentication:** Required (JWT token)

**Path Parameters:**
- `budget_id` (integer): Budget allocation ID

**Response:** 200 OK
```json
{
  "budget_id": 1,
  "allocated_amount": 50000.00,
  "used_amount": 32500.00,
  "remaining_amount": 17500.00,
  "is_compliant": true,
  "compliance_percentage": 65.0
}
```

---

### Budget Report

Generate budget report with compliance analysis.

**Endpoint:** `GET /budgets/report/`

**Authentication:** Required (JWT token)

**Query Parameters:**
- `district_id` (integer, optional): Filter by district
- `season_id` (integer, optional): Filter by season
- `skip` (integer, default: 0): Pagination skip
- `limit` (integer, default: 10): Pagination limit

**Response:** 200 OK
```json
{
  "budgets": [
    {
      "budget_id": 1,
      "allocated": 50000.00,
      "used": 32500.00,
      "remaining": 17500.00,
      "is_compliant": true
    }
  ],
  "total_allocated": 150000.00,
  "total_used": 95000.00,
  "total_remaining": 55000.00,
  "overall_compliance": 63.33
}
```

---

## Response Models

### Common Response Wrapper

All responses follow this structure:

```json
{
  "data": { },
  "error": null,
  "timestamp": "2024-02-01T10:30:00Z",
  "request_id": "req-12345"
}
```

### Error Response

```json
{
  "detail": "Error message",
  "error_code": "VALIDATION_ERROR",
  "timestamp": "2024-02-01T10:30:00Z"
}
```

---

## Error Handling

### Common Error Codes

| Code | Status | Description |
|------|--------|-------------|
| VALIDATION_ERROR | 400 | Invalid input data |
| RESOURCE_NOT_FOUND | 404 | Resource does not exist |
| DUPLICATE_RECORD | 400 | Record already exists |
| OPERATION_NOT_ALLOWED | 400 | Operation not allowed in current state |
| AUTHENTICATION_ERROR | 401 | Authentication failed |
| AUTHORIZATION_ERROR | 403 | Insufficient permissions |
| INTERNAL_ERROR | 500 | Server error |

---

## Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK - Request successful |
| 201 | Created - Resource created |
| 204 | No Content - Successful deletion |
| 400 | Bad Request - Invalid input |
| 401 | Unauthorized - Authentication required |
| 403 | Forbidden - Permission denied |
| 404 | Not Found - Resource not found |
| 409 | Conflict - Duplicate record |
| 500 | Internal Server Error |

---

## Best Practices

### 1. Pagination
Always use pagination for list endpoints:
```bash
GET /suppliers/?skip=0&limit=50
```

### 2. Status Filtering
Use status filters for efficiency:
```bash
GET /orders/?status=CONFIRMED&supplier_id=1
```

### 3. Error Handling
Always check status codes and error details:
```json
{
  "detail": "Supplier code 'ADD-CRL' already exists",
  "error_code": "DUPLICATE_RECORD"
}
```

### 4. Transaction Safety
Budget compliance and payment recording are atomic operations.

### 5. Audit Trail
All operations record user ID and timestamp for audit purposes.

---

## Rate Limits

- General endpoints: 100 requests/minute
- Bulk operations: 10 requests/minute
- Payment operations: 50 requests/minute

---

## Examples

### Complete Order Workflow

1. **Create Order**
```bash
POST /orders/
{
  "supplier_id": 1,
  "district_id": 1,
  "season_id": 1,
  "expected_delivery_date": "2024-02-15"
}
```

2. **Add Items**
```bash
POST /orders/1/items/
{
  "product_id": 5,
  "quantity": 50.0,
  "unit_price": 100.0
}
```

3. **Submit Order**
```bash
POST /orders/1/submit/
```

4. **Confirm Order**
```bash
POST /orders/1/confirm/
```

5. **Record Payment**
```bash
POST /payments/
{
  "order_id": 1,
  "amount": 2500.0,
  "payment_method": "BANK_TRANSFER",
  "payment_date": "2024-02-15",
  "reference_number": "TXN123456"
}
```

6. **Mark Received**
```bash
POST /orders/1/receive/
```

7. **Complete Order**
```bash
POST /orders/1/complete/
```

---

## Support and Documentation

For additional help:
- API Documentation: `/docs` (Swagger UI)
- Alternative Docs: `/redoc` (ReDoc)
- Status Page: `/health`

---

**Last Updated:** February 1, 2024
**Version:** 1.0
**Phase:** 8 (Purchasing Management)
