# Phase 10 - Reporting & Analytics API Reference

## Base URL
```
http://localhost:8000/api/v1/reports
```

## Authentication
All endpoints require JWT authentication via Bearer token:
```
Authorization: Bearer {jwt_token}
```

---

## Report Template Endpoints

### 1. Create Report Template
```http
POST /templates/
Content-Type: application/json

{
  "name": "Monthly Sales Report",
  "code": "SALES_MONTHLY",
  "description": "Monthly sales analysis and trends",
  "report_type": "OPERATIONAL",
  "category": "SALES",
  "template_config": {
    "data_sources": ["sales", "products"],
    "aggregation": "MONTHLY",
    "include_charts": true
  },
  "default_filters": {
    "include_archived": false
  },
  "columns_to_display": ["date", "total_sales", "quantity", "region"],
  "sort_by": [
    {
      "field": "date",
      "order": "DESC"
    }
  ]
}
```

**Response (201):**
```json
{
  "id": 1,
  "name": "Monthly Sales Report",
  "code": "SALES_MONTHLY",
  "description": "Monthly sales analysis and trends",
  "report_type": "OPERATIONAL",
  "category": "SALES",
  "template_config": {...},
  "columns_to_display": [...],
  "is_active": true,
  "created_at": "2024-12-15T10:30:00",
  "updated_at": "2024-12-15T10:30:00"
}
```

### 2. List Report Templates
```http
GET /templates/?skip=0&limit=10&category=SALES&is_active=true
```

**Query Parameters:**
- `skip`: Number of records to skip (default: 0)
- `limit`: Records per page (default: 10, max: 100)
- `category`: Filter by category (optional)
- `is_active`: Filter by active status (optional)

**Response (200):**
```json
[
  {
    "id": 1,
    "name": "Monthly Sales Report",
    "code": "SALES_MONTHLY",
    ...
  },
  {
    "id": 2,
    "name": "Weekly Report",
    "code": "SALES_WEEKLY",
    ...
  }
]
```

### 3. Get Report Template
```http
GET /templates/{template_id}
```

**Response (200):**
```json
{
  "id": 1,
  "name": "Monthly Sales Report",
  "code": "SALES_MONTHLY",
  ...
}
```

### 4. Update Report Template
```http
PUT /templates/{template_id}
Content-Type: application/json

{
  "name": "Updated Sales Report",
  "is_active": true,
  "columns_to_display": ["date", "total_sales", "quantity"]
}
```

**Response (200):**
```json
{
  "id": 1,
  "name": "Updated Sales Report",
  ...
}
```

### 5. Delete Report Template
```http
DELETE /templates/{template_id}
```

**Response (204):** No content

---

## Report Generation Endpoints

### 1. Generate Report
```http
POST /generate/
Content-Type: application/json

{
  "template_id": 1,
  "filters": {
    "start_date": "2024-01-01",
    "end_date": "2024-12-31",
    "product_ids": [1, 2, 3],
    "region_id": 1,
    "min_amount": 1000
  },
  "include_attachments": true
}
```

**Response (201):**
```json
{
  "id": 42,
  "name": "Monthly Sales Report - 2024-12-15 10:30",
  "description": null,
  "report_template_id": 1,
  "report_data": {
    "report_type": "SALES",
    "period": "2024-01-01 to 2024-12-31",
    "total_revenue": 1000000,
    "total_orders": 500,
    "average_order_value": 2000,
    "orders_detail": [...]
  },
  "summary": {
    "total_revenue_total": 1000000
  },
  "filters_applied": {...},
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "generated_at": "2024-12-15T10:30:00",
  "generation_time": 2.456
}
```

### 2. List Generated Reports
```http
GET /?skip=0&limit=10&template_id=1&start_date=2024-01-01&end_date=2024-12-31
```

**Response (200):**
```json
{
  "items": [
    {
      "id": 42,
      "name": "Monthly Sales Report - 2024-12-15",
      "report_template_id": 1,
      "template_name": "Monthly Sales Report",
      "start_date": "2024-01-01",
      "end_date": "2024-12-31",
      "generated_by_id": 1,
      "generated_at": "2024-12-15T10:30:00",
      "generation_time": 2.456,
      "file_size": null
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 10,
  "total_pages": 15,
  "has_more": true
}
```

### 3. Get Report Details
```http
GET /{report_id}
```

**Response (200):**
```json
{
  "id": 42,
  "name": "Monthly Sales Report - 2024-12-15",
  "description": null,
  "report_template_id": 1,
  "report_data": {...},
  "summary": {...},
  "filters_applied": {...},
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "generated_by_id": 1,
  "generated_at": "2024-12-15T10:30:00",
  "generation_time": 2.456,
  "file_size": null
}
```

### 4. Delete Report
```http
DELETE /{report_id}
```

**Response (204):** No content

### 5. Export Report
```http
POST /{report_id}/export/
Content-Type: application/json

{
  "report_id": 42,
  "format": "PDF",
  "include_summary": true,
  "include_charts": true
}
```

**Response (200):** File content
- `Content-Type`: application/pdf (or appropriate type)
- `Content-Disposition`: attachment; filename=report_42.pdf

---

## Report Scheduling Endpoints

### 1. Create Schedule
```http
POST /schedule/
Content-Type: application/json

{
  "template_id": 1,
  "name": "Weekly Sales Report",
  "description": "Sent every Monday morning",
  "frequency": "WEEKLY",
  "scheduled_time": "08:00",
  "day_of_week": 1,
  "email_recipients": [
    "manager@example.com",
    "analytics@example.com"
  ],
  "include_attachments": true,
  "attachment_format": "PDF",
  "report_filters": {
    "start_date": "RELATIVE:-7",
    "end_date": "TODAY"
  },
  "is_active": true
}
```

**Response (201):**
```json
{
  "id": 5,
  "report_template_id": 1,
  "template_name": "Monthly Sales Report",
  "name": "Weekly Sales Report",
  "description": "Sent every Monday morning",
  "frequency": "WEEKLY",
  "scheduled_time": "08:00",
  "email_recipients": ["manager@example.com", "analytics@example.com"],
  "is_active": true,
  "last_run_at": null,
  "next_run_at": "2024-12-16T08:00:00",
  "created_at": "2024-12-15T10:30:00"
}
```

### 2. List Schedules
```http
GET /scheduled/?skip=0&limit=10&template_id=1&is_active=true
```

**Response (200):**
```json
[
  {
    "id": 5,
    "report_template_id": 1,
    "template_name": "Monthly Sales Report",
    "name": "Weekly Sales Report",
    "frequency": "WEEKLY",
    "scheduled_time": "08:00",
    "email_recipients": [...],
    "is_active": true,
    "last_run_at": null,
    "next_run_at": "2024-12-16T08:00:00",
    "created_at": "2024-12-15T10:30:00"
  }
]
```

### 3. Update Schedule
```http
PUT /scheduled/{schedule_id}
Content-Type: application/json

{
  "name": "Bi-weekly Sales Report",
  "frequency": "WEEKLY",
  "is_active": true,
  "email_recipients": ["newemail@example.com"]
}
```

**Response (200):**
```json
{
  "id": 5,
  "name": "Bi-weekly Sales Report",
  ...
}
```

### 4. Delete Schedule
```http
DELETE /scheduled/{schedule_id}
```

**Response (204):** No content

---

## Sales Analytics Endpoints

### 1. Sales Summary
```http
GET /sales/summary/?start_date=2024-01-01&end_date=2024-12-31&region_id=1
```

**Response (200):**
```json
{
  "period": "2024-01-01 to 2024-12-31",
  "total_revenue": 1000000,
  "total_orders": 500,
  "average_order_value": 2000,
  "top_product": {
    "id": 1,
    "name": "Ethiopian Teff",
    "revenue": 250000
  },
  "top_region": {
    "id": 1,
    "name": "Addis Ababa",
    "revenue": 400000
  },
  "growth_rate": 15.5
}
```

### 2. Sales by Region
```http
GET /sales/by-region/?start_date=2024-01-01&end_date=2024-12-31
```

**Response (200):**
```json
[
  {
    "region_id": 1,
    "region_name": "Addis Ababa",
    "total_sales": 400000,
    "num_orders": 200,
    "average_order": 2000
  },
  {
    "region_id": 2,
    "region_name": "Oromia",
    "total_sales": 300000,
    "num_orders": 150,
    "average_order": 2000
  }
]
```

### 3. Sales Trend
```http
GET /sales/trend/?start_date=2024-01-01&end_date=2024-12-31&interval=MONTHLY
```

**Parameters:**
- `interval`: DAILY, WEEKLY, or MONTHLY

**Response (200):**
```json
[
  {
    "date": "2024-01-01",
    "total_sales": 85000,
    "num_orders": 42
  },
  {
    "date": "2024-02-01",
    "total_sales": 92000,
    "num_orders": 46
  }
]
```

### 4. Top Products
```http
GET /sales/top-products/?start_date=2024-01-01&end_date=2024-12-31&limit=10
```

**Response (200):**
```json
[
  {
    "product_id": 1,
    "product_name": "Ethiopian Teff",
    "total_sales": 250000,
    "num_units": 5000
  },
  {
    "product_id": 2,
    "product_name": "Sesame",
    "total_sales": 200000,
    "num_units": 3000
  }
]
```

---

## Supplier Analytics Endpoints

### 1. Supplier Performance
```http
GET /suppliers/performance/?skip=0&limit=10&min_rating=3.5
```

**Response (200):**
```json
[
  {
    "supplier_id": 1,
    "supplier_name": "Agricultural Imports Co.",
    "supplier_code": "AGRI_IMP_001",
    "rating": 4.5,
    "total_orders": 150,
    "total_spent": 500000,
    "on_time_delivery_rate": 95.5,
    "quality_score": 4.3,
    "response_time_avg": 2.5
  }
]
```

---

## Inventory Analytics Endpoints

### 1. ABC Analysis
```http
POST /inventory/abc-analysis/
Content-Type: application/json

{
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "warehouse_ids": [1, 2]
}
```

**Response (201):**
```json
{
  "analysis_date": "2024-12-15T10:30:00",
  "period": "2024-01-01 to 2024-12-31",
  "total_items": 100,
  "total_value": 196050,
  "items_a": 20,
  "items_b": 30,
  "items_c": 50,
  "value_a": 157200,
  "value_b": 31605,
  "value_c": 7245,
  "items": [
    {
      "stock_id": 1,
      "product_id": 1,
      "product_name": "Ethiopian Teff",
      "value": 50000,
      "percentage_of_total": 25.5,
      "cumulative_percentage": 25.5,
      "classification": "A",
      "quantity_in_stock": 1000,
      "unit_price": 50
    }
  ]
}
```

### 2. Inventory Valuation
```http
GET /inventory/valuation/
```

**Response (200):**
```json
{
  "report_type": "INVENTORY",
  "total_warehouses": 5,
  "total_stock_value": 2500000,
  "warehouses": [
    {
      "warehouse_id": 1,
      "name": "Main Warehouse",
      "products": 150,
      "total_stock_value": 1200000,
      "capacity_used": 800,
      "capacity_total": 1000
    }
  ]
}
```

---

## Financial Analytics Endpoints

### 1. Financial Health
```http
GET /financial/health/?start_date=2024-01-01&end_date=2024-12-31
```

**Response (200):**
```json
{
  "period": "Q4 2024",
  "total_revenue": 2000000,
  "total_expenses": 1500000,
  "net_profit": 500000,
  "profit_margin": 25.0,
  "cost_of_goods_sold": 1200000,
  "operational_efficiency": 85.5,
  "cash_conversion_cycle": 45
}
```

---

## Dashboard Widget Endpoints

### 1. Create Widget
```http
POST /widgets/
Content-Type: application/json

{
  "name": "Sales Trend Chart",
  "code": "SALES_TREND_WIDGET",
  "description": "Visual representation of sales trends",
  "widget_type": "CHART",
  "data_source": "/api/v1/reports/sales/trend",
  "refresh_interval": 300,
  "display_config": {
    "chart_type": "line",
    "colors": ["#FF6B6B", "#4ECDC4", "#45B7D1"],
    "show_legend": true,
    "responsive": true
  },
  "filters": {
    "interval": ["DAILY", "WEEKLY", "MONTHLY"],
    "date_range": true
  },
  "is_active": true
}
```

**Response (201):**
```json
{
  "id": 1,
  "name": "Sales Trend Chart",
  "code": "SALES_TREND_WIDGET",
  "description": "Visual representation of sales trends",
  "widget_type": "CHART",
  "data_source": "/api/v1/reports/sales/trend",
  "refresh_interval": 300,
  "display_config": {...},
  "is_active": true,
  "created_at": "2024-12-15T10:30:00"
}
```

### 2. List Widgets
```http
GET /widgets/?skip=0&limit=10&is_active=true
```

**Response (200):**
```json
[
  {
    "id": 1,
    "name": "Sales Trend Chart",
    "code": "SALES_TREND_WIDGET",
    "widget_type": "CHART",
    "data_source": "/api/v1/reports/sales/trend",
    "refresh_interval": 300,
    "is_active": true,
    "created_at": "2024-12-15T10:30:00"
  }
]
```

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Duplicate template code already exists"
}
```

### 404 Not Found
```json
{
  "detail": "Report template 999 not found"
}
```

### 422 Unprocessable Entity
```json
{
  "detail": [
    {
      "loc": ["body", "frequency"],
      "msg": "Invalid frequency value",
      "type": "value_error"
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

## Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success - GET, PUT |
| 201 | Created - POST |
| 204 | No Content - DELETE |
| 400 | Bad Request |
| 401 | Unauthorized |
| 404 | Not Found |
| 422 | Validation Error |
| 500 | Server Error |

---

## Rate Limiting

- Default: 1000 requests per hour per user
- Peak: 100 requests per minute per user
- Report generation: 50 concurrent jobs

---

## Example Workflows

### Workflow 1: Generate & Export Report
```bash
# 1. Create template
curl -X POST http://localhost:8000/api/v1/reports/templates/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @template.json

# 2. Generate report
curl -X POST http://localhost:8000/api/v1/reports/generate/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"template_id": 1, "filters": {...}}'

# 3. Export report
curl -X POST http://localhost:8000/api/v1/reports/42/export/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"report_id": 42, "format": "PDF"}' \
  -o report.pdf
```

### Workflow 2: Schedule Recurring Report
```bash
# 1. Create schedule
curl -X POST http://localhost:8000/api/v1/reports/schedule/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @schedule.json

# 2. List schedules
curl -X GET http://localhost:8000/api/v1/reports/scheduled/ \
  -H "Authorization: Bearer {token}"

# 3. Update if needed
curl -X PUT http://localhost:8000/api/v1/reports/scheduled/5 \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"name": "Updated Name", "is_active": true}'
```

---

## Pagination

All list endpoints support pagination with standard parameters:

```http
GET /endpoint/?skip=0&limit=10
```

Response includes pagination metadata:
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "page_size": 10,
  "total_pages": 10,
  "has_more": true
}
```

---

## Filtering & Searching

**Common filter parameters:**
- `start_date`: ISO 8601 format (YYYY-MM-DD)
- `end_date`: ISO 8601 format (YYYY-MM-DD)
- `skip`: Integer, default 0
- `limit`: Integer, default 10, max 100
- `is_active`: Boolean

**Example:**
```http
GET /reports/?skip=0&limit=20&start_date=2024-01-01&end_date=2024-12-31
```
