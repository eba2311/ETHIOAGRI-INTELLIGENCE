# Phase 7: Forecasting API Reference

**API Version:** v1  
**Base URL:** `/api/v1`  
**Authentication:** JWT Bearer Token  
**Content-Type:** application/json

---

## Table of Contents

1. [Historical Data](#historical-data)
2. [Forecasting Methods](#forecasting-methods)
3. [Forecast Management](#forecast-management)
4. [Accuracy Metrics](#accuracy-metrics)
5. [Error Responses](#error-responses)

---

## Historical Data

### Record Historical Data Point

**Endpoint:** `POST /forecasts/historical/`

**Authentication:** Required (JWT)

**Description:** Record a single historical demand data point.

**Request Body:**
```json
{
  "product_id": 1,
  "season_id": 1,
  "district_id": 1,
  "quantity_purchased": 500.0,
  "quantity_used": 480.0,
  "record_date": "2024-01-15",
  "data_source": "MANUAL",
  "is_verified": true
}
```

**Parameters:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|-----------|-------------|
| product_id | integer | Yes | - | Product ID |
| season_id | integer | Yes | - | Season ID |
| district_id | integer | Yes | - | District ID |
| quantity_purchased | number | Yes | > 0 | Quantity purchased |
| quantity_used | number | No | >= 0 | Quantity used |
| record_date | date | Yes | - | Record date (YYYY-MM-DD) |
| data_source | string | No | Max 100 | Data source (e.g., MANUAL, IMPORT) |
| is_verified | boolean | No | - | Data verified (default: false) |

**Response (201 Created):**
```json
{
  "id": 1,
  "product_id": 1,
  "season_id": 1,
  "district_id": 1,
  "quantity_purchased": 500.0,
  "quantity_used": 480.0,
  "record_date": "2024-01-15",
  "data_source": "MANUAL",
  "is_verified": true,
  "created_at": "2024-01-16T10:00:00Z",
  "updated_at": "2024-01-16T10:00:00Z"
}
```

---

### Bulk Import Historical Data

**Endpoint:** `POST /forecasts/historical/import/`

**Authentication:** Required (JWT)

**Description:** Import multiple historical demand records in bulk.

**Request Body:**
```json
{
  "records": [
    {
      "product_id": 1,
      "season_id": 1,
      "district_id": 1,
      "quantity_purchased": 500.0,
      "record_date": "2024-01-15"
    },
    {
      "product_id": 1,
      "season_id": 1,
      "district_id": 2,
      "quantity_purchased": 450.0,
      "record_date": "2024-01-15"
    }
  ]
}
```

**Parameters:**
| Field | Type | Required | Constraint | Description |
|-------|------|----------|-----------|-------------|
| records | array | Yes | 1-10000 | Records to import |

**Response (201 Created):**
```json
{
  "items": [
    {
      "id": 1,
      "product_id": 1,
      "quantity_purchased": 500.0,
      "record_date": "2024-01-15",
      ...
    }
  ],
  "total": 2,
  "skip": 0,
  "limit": 2
}
```

---

### Get Historical Data

**Endpoint:** `GET /forecasts/historical/product/{product_id}/`

**Authentication:** Required (JWT)

**Description:** Retrieve historical demand data for a product.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| skip | integer | 0 | Records to skip |
| limit | integer | 100 | Records to return |

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": 1,
      "product_id": 1,
      "season_id": 1,
      "district_id": 1,
      "quantity_purchased": 500.0,
      "record_date": "2024-01-15",
      "created_at": "2024-01-16T10:00:00Z"
    }
  ],
  "total": 24,
  "skip": 0,
  "limit": 100
}
```

---

### Validate Historical Data

**Endpoint:** `POST /forecasts/historical/validate/`

**Authentication:** Required (JWT)

**Description:** Validate historical data quality for a product.

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| product_id | integer | Yes | Product ID |

**Response (200 OK):**
```json
{
  "is_valid": true,
  "total_records": 24,
  "verified_records": 20,
  "unverified_records": 4,
  "data_gaps": [],
  "outliers": [],
  "messages": []
}
```

---

## Forecasting Methods

### List Available Methods

**Endpoint:** `GET /forecasts/methods/`

**Authentication:** Required (JWT)

**Description:** List available forecasting methods.

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": 1,
      "name": "Simple Average",
      "code": "SIMPLE_AVG",
      "description": "Simple average of historical data",
      "parameters": null,
      "is_active": true
    },
    {
      "id": 2,
      "name": "Exponential Smoothing",
      "code": "EXP_SMOOTH",
      "description": "Exponential smoothing with alpha parameter",
      "parameters": {"alpha": 0.3},
      "is_active": true
    }
  ],
  "total": 6
}
```

---

### Calculate Forecast

**Endpoint:** `POST /forecasts/methods/calculate/`

**Authentication:** Required (JWT)

**Description:** Calculate forecast for a product using specified method.

**Query Parameters:**
| Parameter | Type | Required | Options | Description |
|-----------|------|----------|---------|-------------|
| product_id | integer | Yes | - | Product ID |
| method | string | No | SIMPLE_AVG, EXP_SMOOTH, WEIGHTED_AVG, LINEAR_REG, AUTO | Forecasting method |

**Example Request:**
```
POST /forecasts/methods/calculate/?product_id=1&method=LINEAR_REG
```

**Response (200 OK):**
```json
{
  "product_id": 1,
  "method": "LINEAR_REG",
  "forecast_value": 525.5,
  "confidence_level": 0.87,
  "data_points": 24
}
```

---

## Forecast Management

### Create Forecast

**Endpoint:** `POST /forecasts/`

**Authentication:** Required (JWT)

**Description:** Create a new forecast record.

**Request Body:**
```json
{
  "product_id": 1,
  "season_id": 1,
  "district_id": 1,
  "forecast_method": "LINEAR_REG",
  "predicted_quantity": 550.0,
  "confidence_level": 0.85,
  "forecast_start_date": "2024-02-01",
  "forecast_end_date": "2024-04-30",
  "notes": "Based on 24 months of historical data",
  "assumptions": [
    {
      "assumption_key": "weather",
      "assumption_value": "normal_rainfall",
      "description": "Assuming normal rainfall patterns"
    }
  ]
}
```

**Parameters:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|-----------|-------------|
| product_id | integer | Yes | - | Product ID |
| season_id | integer | Yes | - | Season ID |
| district_id | integer | Yes | - | District ID |
| forecast_method | string | Yes | Valid method | Forecasting method code |
| predicted_quantity | number | Yes | > 0 | Predicted quantity |
| confidence_level | number | No | 0.0-1.0 | Confidence score |
| forecast_start_date | date | Yes | - | Forecast start date |
| forecast_end_date | date | Yes | > start_date | Forecast end date |
| notes | string | No | Max 1000 | Notes |
| assumptions | array | No | - | Forecast assumptions |

**Response (201 Created):**
```json
{
  "id": 1,
  "product_id": 1,
  "season_id": 1,
  "district_id": 1,
  "forecast_method": "LINEAR_REG",
  "predicted_quantity": 550.0,
  "confidence_level": 0.85,
  "forecast_date": "2024-02-15T14:30:00Z",
  "forecast_start_date": "2024-02-01",
  "forecast_end_date": "2024-04-30",
  "status": "DRAFT",
  "notes": "Based on 24 months of historical data",
  "created_at": "2024-02-15T14:30:00Z",
  "updated_at": "2024-02-15T14:30:00Z"
}
```

---

### Get Forecast

**Endpoint:** `GET /forecasts/{forecast_id}/`

**Authentication:** Required (JWT)

**Description:** Retrieve detailed forecast information.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| forecast_id | integer | Forecast ID |

**Response (200 OK):**
```json
{
  "id": 1,
  "product_id": 1,
  "season_id": 1,
  "district_id": 1,
  "forecast_method": "LINEAR_REG",
  "predicted_quantity": 550.0,
  "confidence_level": 0.85,
  "forecast_start_date": "2024-02-01",
  "forecast_end_date": "2024-04-30",
  "status": "DRAFT",
  "notes": "Based on 24 months of historical data",
  "assumptions": [
    {
      "id": 1,
      "forecast_id": 1,
      "assumption_key": "weather",
      "assumption_value": "normal_rainfall",
      "description": "Assuming normal rainfall patterns"
    }
  ],
  "created_at": "2024-02-15T14:30:00Z",
  "updated_at": "2024-02-15T14:30:00Z"
}
```

---

### List Forecasts

**Endpoint:** `GET /forecasts/`

**Authentication:** Required (JWT)

**Description:** List forecasts with filtering and pagination.

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| skip | integer | No | Records to skip (default: 0) |
| limit | integer | No | Records to return (default: 20, max: 100) |
| product_id | integer | No | Filter by product ID |
| season_id | integer | No | Filter by season ID |
| district_id | integer | No | Filter by district ID |
| status | string | No | Filter by status (DRAFT, APPROVED, ACTIVE, ARCHIVED) |

**Response (200 OK):**
```json
{
  "items": [
    {
      "id": 1,
      "product_id": 1,
      "season_id": 1,
      "forecast_method": "LINEAR_REG",
      "predicted_quantity": 550.0,
      "confidence_level": 0.85,
      "status": "DRAFT",
      "created_at": "2024-02-15T14:30:00Z"
    }
  ],
  "total": 15,
  "skip": 0,
  "limit": 20
}
```

---

### Update Forecast

**Endpoint:** `PUT /forecasts/{forecast_id}/`

**Authentication:** Required (JWT)

**Description:** Update forecast information.

**Request Body:**
```json
{
  "predicted_quantity": 560.0,
  "confidence_level": 0.88,
  "notes": "Updated with latest data"
}
```

**Response (200 OK):**
```json
{
  "id": 1,
  "product_id": 1,
  "predicted_quantity": 560.0,
  "confidence_level": 0.88,
  "notes": "Updated with latest data",
  "updated_at": "2024-02-15T15:00:00Z"
}
```

---

### Delete Forecast

**Endpoint:** `DELETE /forecasts/{forecast_id}/`

**Authentication:** Required (JWT)

**Description:** Soft delete a forecast.

**Response (204 No Content):** Empty response body

---

### Approve Forecast

**Endpoint:** `POST /forecasts/{forecast_id}/approve/`

**Authentication:** Required (JWT)

**Description:** Approve a forecast for use.

**Request Body (Optional):**
```json
{
  "approval_notes": "Approved by manager"
}
```

**Response (200 OK):**
```json
{
  "id": 1,
  "product_id": 1,
  "status": "APPROVED",
  "updated_at": "2024-02-15T15:30:00Z"
}
```

---

## Accuracy Metrics

### Get Forecast Accuracy

**Endpoint:** `GET /forecasts/{forecast_id}/accuracy/`

**Authentication:** Required (JWT)

**Description:** Retrieve accuracy metrics for a forecast.

**Response (200 OK):**
```json
{
  "id": 1,
  "forecast_id": 1,
  "actual_quantity": 545.0,
  "mae": 5.0,
  "rmse": 6.2,
  "mape": 0.92,
  "r_squared": 0.94,
  "calculated_at": "2024-02-28T10:00:00Z"
}
```

---

### Record Actual Quantity

**Endpoint:** `POST /forecasts/{forecast_id}/accuracy/record/`

**Authentication:** Required (JWT)

**Description:** Record actual quantity for forecast accuracy calculation.

**Request Body:**
```json
{
  "forecast_id": 1,
  "actual_quantity": 545.0
}
```

**Response (201 Created):**
```json
{
  "id": 1,
  "forecast_id": 1,
  "actual_quantity": 545.0,
  "mae": 5.0,
  "rmse": 6.2,
  "mape": 0.92,
  "r_squared": 0.94,
  "calculated_at": "2024-02-28T10:00:00Z"
}
```

---

## Error Responses

### Standard Error Format

All errors follow this format:

```json
{
  "detail": "Error description"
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
| 404 | Not Found | Resource not found |
| 500 | Internal Server Error | Server error |

### Common Errors

**Validation Error (400):**
```json
{
  "detail": "Product 1 not found"
}
```

**Not Found (404):**
```json
{
  "detail": "Forecast 999 not found"
}
```

**Invalid Method (400):**
```json
{
  "detail": "Unknown forecasting method: UNKNOWN"
}
```

---

## Forecasting Methods Reference

### Simple Average
- **Code:** SIMPLE_AVG
- **Description:** Simple average of historical data
- **Best For:** When limited historical data
- **Confidence:** Increases with data size

### Exponential Smoothing
- **Code:** EXP_SMOOTH
- **Description:** Weighted average giving more weight to recent data
- **Parameter:** alpha (0.0-1.0)
- **Best For:** Trending data

### Weighted Average
- **Code:** WEIGHTED_AVG
- **Description:** Custom weighted average
- **Best For:** When recent data more important

### Linear Regression
- **Code:** LINEAR_REG
- **Description:** Linear trend fitting
- **Best For:** Data with clear linear trends
- **Returns:** R-squared metric

### Auto Select
- **Code:** AUTO
- **Description:** Automatically selects best method
- **Best For:** When unsure which method to use

---

## Accuracy Metrics Reference

### MAE (Mean Absolute Error)
- **Formula:** `Σ|Forecast - Actual| / n`
- **Unit:** Same as data
- **Lower is Better:** Yes
- **Interpretation:** Average absolute difference

### RMSE (Root Mean Square Error)
- **Formula:** `√(Σ(Forecast - Actual)² / n)`
- **Unit:** Same as data
- **Lower is Better:** Yes
- **Interpretation:** Penalizes larger errors more

### MAPE (Mean Absolute Percentage Error)
- **Formula:** `(Σ|Forecast - Actual| / Σ|Actual|) * 100`
- **Unit:** Percentage
- **Lower is Better:** Yes
- **Interpretation:** Percentage error

### R-squared
- **Formula:** `1 - (SS_res / SS_tot)`
- **Range:** 0 to 1
- **Higher is Better:** Yes
- **Interpretation:** Fraction of variance explained

---

## Data Type Reference

| Type | Format | Example |
|------|--------|---------|
| integer | Integer | 1, 100 |
| number | Float/Decimal | 2.5, 100.0 |
| string | Text | "SIMPLE_AVG", "forecast" |
| boolean | true/false | true, false |
| date | ISO 8601 | "2024-01-16" |
| datetime | ISO 8601 | "2024-01-16T10:00:00Z" |

---

## Versioning

API version is included in the URL: `/api/v1/`

Future versions will use different paths like `/api/v2/`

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
GET /api/v1/forecasts/?skip=20&limit=10
```

---

## Changelog

### Version 1.0.0 (Phase 7)
- Initial release
- Historical data management
- 5 forecasting methods
- 4 accuracy metrics
- Forecast lifecycle management
- 40+ API endpoints

