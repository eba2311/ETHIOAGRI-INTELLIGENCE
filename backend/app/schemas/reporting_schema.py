"""
Reporting & Analytics Schemas

Request and response schemas for report generation, scheduling, and analytics endpoints.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date, time
from enum import Enum


# ==================== ENUMS ====================

class ReportTypeEnum(str, Enum):
    """Report type classification."""
    OPERATIONAL = "OPERATIONAL"
    FINANCIAL = "FINANCIAL"
    AGRICULTURAL = "AGRICULTURAL"
    EXECUTIVE = "EXECUTIVE"
    TACTICAL = "TACTICAL"


class ReportCategoryEnum(str, Enum):
    """Report category classification."""
    SALES = "SALES"
    SUPPLIER = "SUPPLIER"
    INVENTORY = "INVENTORY"
    FINANCIAL = "FINANCIAL"
    FORECASTING = "FORECASTING"
    GEOGRAPHIC = "GEOGRAPHIC"
    SEASONAL = "SEASONAL"
    PERFORMANCE = "PERFORMANCE"


class ReportFrequencyEnum(str, Enum):
    """Report scheduling frequency."""
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"
    YEARLY = "YEARLY"


class WidgetTypeEnum(str, Enum):
    """Dashboard widget types."""
    CHART = "CHART"
    TABLE = "TABLE"
    KPI = "KPI"
    MAP = "MAP"
    GAUGE = "GAUGE"
    TIMELINE = "TIMELINE"
    HEATMAP = "HEATMAP"


class ExportFormatEnum(str, Enum):
    """Export format options."""
    PDF = "PDF"
    EXCEL = "EXCEL"
    CSV = "CSV"
    JSON = "JSON"


class ReportExecutionStatusEnum(str, Enum):
    """Report execution status."""
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"


# ==================== FILTER SCHEMAS ====================

class DateRangeFilterSchema(BaseModel):
    """Date range filter."""
    start_date: Optional[date] = Field(None, description="Start date for filtering")
    end_date: Optional[date] = Field(None, description="End date for filtering")

    class Config:
        json_schema_extra = {
            "example": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
            }
        }


class ProductFilterSchema(BaseModel):
    """Product filter."""
    product_ids: Optional[List[int]] = Field(None, description="Product IDs to include")
    category_id: Optional[int] = Field(None, description="Product category ID")
    exclude_discontinued: bool = Field(True, description="Exclude discontinued products")

    class Config:
        json_schema_extra = {
            "example": {
                "product_ids": [1, 2, 3],
                "category_id": 1,
                "exclude_discontinued": True,
            }
        }


class SupplierFilterSchema(BaseModel):
    """Supplier filter."""
    supplier_ids: Optional[List[int]] = Field(None, description="Supplier IDs to include")
    min_rating: float = Field(0, ge=0, le=5, description="Minimum supplier rating")
    is_active: Optional[bool] = Field(True, description="Filter by active status")

    class Config:
        json_schema_extra = {
            "example": {
                "supplier_ids": [1, 2],
                "min_rating": 3.5,
                "is_active": True,
            }
        }


class LocationFilterSchema(BaseModel):
    """Location filter."""
    district_ids: Optional[List[int]] = Field(None, description="District IDs")
    region_ids: Optional[List[int]] = Field(None, description="Region IDs")
    warehouse_ids: Optional[List[int]] = Field(None, description="Warehouse IDs")

    class Config:
        json_schema_extra = {
            "example": {
                "district_ids": [1, 2, 3],
                "region_ids": [1],
                "warehouse_ids": [1, 2],
            }
        }


# ==================== REQUEST SCHEMAS ====================

class ReportTemplateCreateSchema(BaseModel):
    """Create report template request."""
    name: str = Field(..., min_length=1, max_length=255, description="Template name")
    code: str = Field(..., min_length=1, max_length=50, description="Unique template code")
    description: Optional[str] = Field(None, max_length=1000, description="Template description")
    report_type: ReportTypeEnum = Field(..., description="Report type")
    category: ReportCategoryEnum = Field(..., description="Report category")
    template_config: Dict[str, Any] = Field(..., description="Template configuration")
    default_filters: Optional[Dict[str, Any]] = Field(None, description="Default filter values")
    columns_to_display: List[str] = Field(..., min_items=1, description="Columns to display")
    sort_by: Optional[List[Dict[str, str]]] = Field(None, description="Sort configuration")

    @validator("code")
    def code_alphanumeric(cls, v):
        """Validate code is alphanumeric with underscores."""
        if not v.replace("_", "").isalnum():
            raise ValueError("Code must be alphanumeric with underscores only")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Monthly Sales Report",
                "code": "SALES_MONTHLY",
                "description": "Monthly sales analysis and trends",
                "report_type": "OPERATIONAL",
                "category": "SALES",
                "template_config": {
                    "data_sources": ["sales", "products"],
                    "aggregation": "MONTHLY",
                },
                "columns_to_display": ["date", "total_sales", "quantity", "region"],
                "sort_by": [{"field": "date", "order": "DESC"}],
            }
        }


class ReportTemplateUpdateSchema(BaseModel):
    """Update report template request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    template_config: Optional[Dict[str, Any]] = None
    default_filters: Optional[Dict[str, Any]] = None
    columns_to_display: Optional[List[str]] = None
    sort_by: Optional[List[Dict[str, str]]] = None
    is_active: Optional[bool] = None

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Updated Monthly Sales Report",
                "is_active": True,
            }
        }


class GenerateReportRequestSchema(BaseModel):
    """Generate report request."""
    template_id: int = Field(..., gt=0, description="Report template ID")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Report filters")
    include_attachments: bool = Field(True, description="Include attachments in export")

    class Config:
        json_schema_extra = {
            "example": {
                "template_id": 1,
                "filters": {
                    "start_date": "2024-01-01",
                    "end_date": "2024-12-31",
                    "product_ids": [1, 2, 3],
                },
                "include_attachments": True,
            }
        }


class ExportReportRequestSchema(BaseModel):
    """Export report request."""
    report_id: int = Field(..., gt=0, description="Saved report ID")
    format: ExportFormatEnum = Field(..., description="Export format")
    include_summary: bool = Field(True, description="Include summary in export")
    include_charts: bool = Field(True, description="Include charts in PDF export")

    class Config:
        json_schema_extra = {
            "example": {
                "report_id": 1,
                "format": "PDF",
                "include_summary": True,
                "include_charts": True,
            }
        }


class ReportScheduleCreateSchema(BaseModel):
    """Create report schedule request."""
    template_id: int = Field(..., gt=0, description="Report template ID")
    name: str = Field(..., min_length=1, max_length=255, description="Schedule name")
    description: Optional[str] = Field(None, max_length=1000)
    frequency: ReportFrequencyEnum = Field(..., description="Schedule frequency")
    scheduled_time: time = Field(..., description="Time to run (HH:MM)")
    day_of_week: Optional[int] = Field(None, ge=0, le=6, description="Day of week (0-6) for WEEKLY")
    day_of_month: Optional[int] = Field(None, ge=1, le=31, description="Day of month (1-31) for MONTHLY")
    email_recipients: List[str] = Field(..., min_items=1, description="Email recipients")
    include_attachments: bool = Field(True)
    attachment_format: Optional[ExportFormatEnum] = None
    report_filters: Optional[Dict[str, Any]] = None
    is_active: bool = Field(True)

    @validator("email_recipients")
    def validate_emails(cls, v):
        """Validate email format."""
        for email in v:
            if "@" not in email or "." not in email.split("@")[1]:
                raise ValueError(f"Invalid email format: {email}")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "template_id": 1,
                "name": "Weekly Sales Report",
                "frequency": "WEEKLY",
                "scheduled_time": "08:00",
                "day_of_week": 1,
                "email_recipients": ["manager@example.com", "analytics@example.com"],
                "include_attachments": True,
                "attachment_format": "PDF",
            }
        }


class ReportScheduleUpdateSchema(BaseModel):
    """Update report schedule request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    scheduled_time: Optional[time] = None
    email_recipients: Optional[List[str]] = None
    is_active: Optional[bool] = None
    report_filters: Optional[Dict[str, Any]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "is_active": False,
                "email_recipients": ["newemail@example.com"],
            }
        }


class DashboardWidgetCreateSchema(BaseModel):
    """Create dashboard widget request."""
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    widget_type: WidgetTypeEnum = Field(...)
    data_source: str = Field(..., min_length=1, max_length=255)
    refresh_interval: Optional[int] = Field(None, gt=0, description="Seconds between refreshes")
    display_config: Dict[str, Any] = Field(...)
    filters: Optional[Dict[str, Any]] = None
    is_active: bool = Field(True)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Sales Trend Chart",
                "code": "SALES_TREND",
                "widget_type": "CHART",
                "data_source": "/api/reports/sales/trend",
                "refresh_interval": 300,
                "display_config": {
                    "chart_type": "line",
                    "colors": ["#FF6B6B", "#4ECDC4"],
                },
            }
        }


class ABCAnalysisRequestSchema(BaseModel):
    """ABC Analysis request."""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    warehouse_ids: Optional[List[int]] = None
    product_category_ids: Optional[List[int]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
            }
        }


class XYZAnalysisRequestSchema(BaseModel):
    """XYZ Analysis request."""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    warehouse_ids: Optional[List[int]] = None
    min_transactions: int = Field(5, ge=1, description="Minimum transactions to analyze")

    class Config:
        json_schema_extra = {
            "example": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "min_transactions": 5,
            }
        }


class VarianceAnalysisRequestSchema(BaseModel):
    """Variance Analysis request."""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    budget_vs_actual: bool = Field(True)
    supplier_ids: Optional[List[int]] = None
    product_ids: Optional[List[int]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "budget_vs_actual": True,
            }
        }


# ==================== RESPONSE SCHEMAS ====================

class ReportTemplateResponseSchema(BaseModel):
    """Report template response."""
    id: int
    name: str
    code: str
    description: Optional[str]
    report_type: str
    category: str
    template_config: Dict[str, Any]
    columns_to_display: List[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "name": "Monthly Sales Report",
                "code": "SALES_MONTHLY",
                "report_type": "OPERATIONAL",
                "category": "SALES",
                "is_active": True,
                "created_at": "2024-01-15T10:30:00",
                "updated_at": "2024-01-15T10:30:00",
            }
        }


class SavedReportSummarySchema(BaseModel):
    """Saved report summary response."""
    id: int
    name: str
    report_template_id: int
    template_name: str
    start_date: Optional[date]
    end_date: Optional[date]
    generated_by_id: int
    generated_at: datetime
    generation_time: Optional[float]
    file_size: Optional[int]

    class Config:
        from_attributes = True


class SavedReportDetailSchema(BaseModel):
    """Saved report detailed response."""
    id: int
    name: str
    description: Optional[str]
    report_template_id: int
    report_data: Dict[str, Any]
    summary: Optional[Dict[str, Any]]
    filters_applied: Dict[str, Any]
    start_date: Optional[date]
    end_date: Optional[date]
    generated_by_id: int
    generated_at: datetime
    generation_time: Optional[float]
    file_size: Optional[int]

    class Config:
        from_attributes = True


class ReportScheduleResponseSchema(BaseModel):
    """Report schedule response."""
    id: int
    report_template_id: int
    template_name: str
    name: str
    description: Optional[str]
    frequency: str
    scheduled_time: time
    email_recipients: List[str]
    is_active: bool
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ReportExecutionLogSchema(BaseModel):
    """Report execution log response."""
    id: int
    report_template_id: int
    schedule_id: Optional[int]
    status: str
    start_time: datetime
    end_time: Optional[datetime]
    execution_time: Optional[float]
    rows_processed: Optional[int]
    error_message: Optional[str]
    output_format: Optional[str]
    file_path: Optional[str]

    class Config:
        from_attributes = True


class DashboardWidgetResponseSchema(BaseModel):
    """Dashboard widget response."""
    id: int
    name: str
    code: str
    description: Optional[str]
    widget_type: str
    data_source: str
    refresh_interval: Optional[int]
    display_config: Dict[str, Any]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ABCClassificationItemSchema(BaseModel):
    """ABC Classification item."""
    stock_id: int
    product_id: int
    product_name: str
    value: float
    percentage_of_total: float
    cumulative_percentage: float
    classification: str  # A, B, or C
    quantity_in_stock: int
    unit_price: float

    class Config:
        json_schema_extra = {
            "example": {
                "stock_id": 1,
                "product_id": 1,
                "product_name": "Ethiopian Teff",
                "value": 50000,
                "percentage_of_total": 25.5,
                "cumulative_percentage": 25.5,
                "classification": "A",
                "quantity_in_stock": 1000,
                "unit_price": 50,
            }
        }


class ABCAnalysisResponseSchema(BaseModel):
    """ABC Analysis response."""
    analysis_date: datetime
    period: str
    total_items: int
    total_value: float
    items_a: int
    items_b: int
    items_c: int
    value_a: float
    value_b: float
    value_c: float
    items: List[ABCClassificationItemSchema]

    class Config:
        json_schema_extra = {
            "example": {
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
            }
        }


class SalesReportSummarySchema(BaseModel):
    """Sales report summary."""
    period: str
    total_revenue: float
    total_orders: int
    average_order_value: float
    top_product: Optional[Dict[str, Any]]
    top_region: Optional[Dict[str, Any]]
    growth_rate: Optional[float]

    class Config:
        json_schema_extra = {
            "example": {
                "period": "2024-01-01 to 2024-12-31",
                "total_revenue": 1000000,
                "total_orders": 500,
                "average_order_value": 2000,
                "growth_rate": 15.5,
            }
        }


class SupplierPerformanceSchema(BaseModel):
    """Supplier performance metrics."""
    supplier_id: int
    supplier_name: str
    supplier_code: str
    rating: float
    total_orders: int
    total_spent: float
    on_time_delivery_rate: Optional[float]
    quality_score: Optional[float]
    response_time_avg: Optional[float]

    class Config:
        json_schema_extra = {
            "example": {
                "supplier_id": 1,
                "supplier_name": "Agricultural Imports Co.",
                "supplier_code": "AGRI_IMP_001",
                "rating": 4.5,
                "total_orders": 150,
                "total_spent": 500000,
            }
        }


class InventoryHealthSchema(BaseModel):
    """Inventory health metrics."""
    total_warehouses: int
    total_products: int
    total_stock_value: float
    stock_coverage_days: float
    low_stock_items: int
    overstock_items: int
    expiration_risk_items: int
    average_turnover_rate: float

    class Config:
        json_schema_extra = {
            "example": {
                "total_warehouses": 5,
                "total_products": 150,
                "total_stock_value": 2500000,
                "stock_coverage_days": 45,
                "low_stock_items": 12,
                "overstock_items": 5,
                "expiration_risk_items": 3,
                "average_turnover_rate": 2.5,
            }
        }


class FinancialHealthSchema(BaseModel):
    """Financial health metrics."""
    period: str
    total_revenue: float
    total_expenses: float
    net_profit: float
    profit_margin: float
    cost_of_goods_sold: float
    operational_efficiency: float
    cash_conversion_cycle: Optional[int]

    class Config:
        json_schema_extra = {
            "example": {
                "period": "Q4 2024",
                "total_revenue": 2000000,
                "total_expenses": 1500000,
                "net_profit": 500000,
                "profit_margin": 25.0,
                "cost_of_goods_sold": 1200000,
            }
        }


class PaginatedReportResponseSchema(BaseModel):
    """Paginated report list response."""
    items: List[SavedReportSummarySchema]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_more: bool

    class Config:
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 100,
                "page": 1,
                "page_size": 10,
                "total_pages": 10,
                "has_more": True,
            }
        }
