"""
Forecasting Schemas

Pydantic schemas for forecast API endpoints.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime, date


# ===== Enums =====

class ForecastMethodEnum(str, Enum):
    """Forecasting method enumeration."""

    SIMPLE_AVG = "SIMPLE_AVG"
    EXP_SMOOTH = "EXP_SMOOTH"
    WEIGHTED_AVG = "WEIGHTED_AVG"
    LINEAR_REG = "LINEAR_REG"
    ARIMA = "ARIMA"
    AUTO = "AUTO"


class ForecastStatusEnum(str, Enum):
    """Forecast status enumeration."""

    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


class DataQualityEnum(str, Enum):
    """Data quality enumeration."""

    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"


class TrendDirectionEnum(str, Enum):
    """Trend direction enumeration."""

    INCREASING = "INCREASING"
    DECREASING = "DECREASING"
    STABLE = "STABLE"


# ===== Historical Data Schemas =====

class HistoricalDataRecordRequest(BaseModel):
    """Request schema for recording historical data point."""

    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    district_id: int = Field(..., description="District ID")
    quantity_purchased: float = Field(..., gt=0, description="Quantity purchased")
    quantity_used: Optional[float] = Field(None, ge=0, description="Quantity used")
    record_date: date = Field(..., description="Record date")
    data_source: Optional[str] = Field(None, max_length=100, description="Data source")
    is_verified: Optional[bool] = Field(False, description="Data verified")


class HistoricalDataImportRequest(BaseModel):
    """Request schema for bulk historical data import."""

    records: List[HistoricalDataRecordRequest] = Field(..., description="Records to import")

    @validator("records")
    def validate_records(cls, v):
        """Validate records list."""
        if not v or len(v) == 0:
            raise ValueError("At least one record required")
        if len(v) > 10000:
            raise ValueError("Maximum 10000 records per import")
        return v


class HistoricalDataResponse(BaseModel):
    """Response schema for historical data."""

    id: int = Field(..., description="Record ID")
    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    district_id: int = Field(..., description="District ID")
    quantity_purchased: float = Field(..., description="Quantity purchased")
    quantity_used: Optional[float] = Field(None, description="Quantity used")
    record_date: date = Field(..., description="Record date")
    data_source: Optional[str] = Field(None, description="Data source")
    is_verified: bool = Field(..., description="Verified status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class HistoricalDataListResponse(BaseModel):
    """Response schema for listing historical data."""

    items: List[HistoricalDataResponse] = Field(..., description="Historical records")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


# ===== Forecast Assumption Schemas =====

class ForecastAssumptionRequest(BaseModel):
    """Request schema for forecast assumption."""

    assumption_key: str = Field(..., max_length=100, description="Assumption key")
    assumption_value: str = Field(..., max_length=500, description="Assumption value")
    description: Optional[str] = Field(None, max_length=1000, description="Description")


class ForecastAssumptionResponse(BaseModel):
    """Response schema for forecast assumption."""

    id: int = Field(..., description="Assumption ID")
    forecast_id: int = Field(..., description="Forecast ID")
    assumption_key: str = Field(..., description="Assumption key")
    assumption_value: str = Field(..., description="Assumption value")
    description: Optional[str] = Field(None, description="Description")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


# ===== Forecast Schemas =====

class ForecastCreateRequest(BaseModel):
    """Request schema for creating forecast."""

    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    district_id: int = Field(..., description="District ID")
    forecast_method: ForecastMethodEnum = Field(..., description="Forecasting method")
    predicted_quantity: float = Field(..., gt=0, description="Predicted quantity")
    confidence_level: Optional[float] = Field(0.5, ge=0.0, le=1.0, description="Confidence (0-1)")
    forecast_start_date: date = Field(..., description="Forecast start date")
    forecast_end_date: date = Field(..., description="Forecast end date")
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")
    assumptions: Optional[List[ForecastAssumptionRequest]] = Field(None, description="Assumptions")

    @validator("forecast_end_date")
    def validate_dates(cls, v, values):
        """Validate date range."""
        if "forecast_start_date" in values:
            if v <= values["forecast_start_date"]:
                raise ValueError("End date must be after start date")
        return v


class ForecastUpdateRequest(BaseModel):
    """Request schema for updating forecast."""

    predicted_quantity: Optional[float] = Field(None, gt=0, description="Predicted quantity")
    confidence_level: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence")
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")


class ForecastApprovalRequest(BaseModel):
    """Request schema for forecast approval."""

    approval_notes: Optional[str] = Field(None, max_length=1000, description="Approval notes")


class ForecastSearchRequest(BaseModel):
    """Request schema for searching forecasts."""

    search_term: Optional[str] = Field(None, max_length=100, description="Search term")
    product_id: Optional[int] = Field(None, description="Filter by product")
    season_id: Optional[int] = Field(None, description="Filter by season")
    district_id: Optional[int] = Field(None, description="Filter by district")
    status: Optional[ForecastStatusEnum] = Field(None, description="Filter by status")
    skip: int = Field(0, ge=0, description="Records to skip")
    limit: int = Field(20, ge=1, le=100, description="Records to return")


class ForecastResponse(BaseModel):
    """Response schema for forecast."""

    id: int = Field(..., description="Forecast ID")
    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    district_id: int = Field(..., description="District ID")
    forecast_method: str = Field(..., description="Forecasting method")
    predicted_quantity: float = Field(..., description="Predicted quantity")
    confidence_level: float = Field(..., description="Confidence level")
    forecast_date: datetime = Field(..., description="Forecast creation date")
    forecast_start_date: date = Field(..., description="Forecast start date")
    forecast_end_date: date = Field(..., description="Forecast end date")
    status: ForecastStatusEnum = Field(..., description="Forecast status")
    notes: Optional[str] = Field(None, description="Notes")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class ForecastDetailResponse(BaseModel):
    """Detailed response schema for forecast."""

    id: int = Field(..., description="Forecast ID")
    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    district_id: int = Field(..., description="District ID")
    forecast_method: str = Field(..., description="Forecasting method")
    predicted_quantity: float = Field(..., description="Predicted quantity")
    confidence_level: float = Field(..., description="Confidence level")
    forecast_date: datetime = Field(..., description="Forecast creation date")
    forecast_start_date: date = Field(..., description="Forecast start date")
    forecast_end_date: date = Field(..., description="Forecast end date")
    status: ForecastStatusEnum = Field(..., description="Forecast status")
    notes: Optional[str] = Field(None, description="Notes")
    assumptions: List[ForecastAssumptionResponse] = Field(..., description="Assumptions")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class ForecastListResponse(BaseModel):
    """Response schema for listing forecasts."""

    items: List[ForecastResponse] = Field(..., description="Forecasts")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


# ===== Method Schemas =====

class ForecastMethodResponse(BaseModel):
    """Response schema for forecast method."""

    id: int = Field(..., description="Method ID")
    name: str = Field(..., description="Method name")
    code: str = Field(..., description="Method code")
    description: Optional[str] = Field(None, description="Description")
    parameters: Optional[Dict[str, Any]] = Field(None, description="Method parameters")
    is_active: bool = Field(..., description="Active status")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class ForecastMethodListResponse(BaseModel):
    """Response schema for listing methods."""

    items: List[ForecastMethodResponse] = Field(..., description="Methods")
    total: int = Field(..., description="Total count")


# ===== Accuracy Schemas =====

class ForecastAccuracyResponse(BaseModel):
    """Response schema for forecast accuracy."""

    id: int = Field(..., description="Accuracy record ID")
    forecast_id: int = Field(..., description="Forecast ID")
    actual_quantity: Optional[float] = Field(None, description="Actual quantity")
    mae: Optional[float] = Field(None, description="Mean Absolute Error")
    rmse: Optional[float] = Field(None, description="Root Mean Square Error")
    mape: Optional[float] = Field(None, description="Mean Absolute Percentage Error")
    r_squared: Optional[float] = Field(None, description="R-squared metric")
    calculated_at: datetime = Field(..., description="Calculation timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class AccuracyMetricsResponse(BaseModel):
    """Response schema for accuracy metrics."""

    mae: float = Field(..., description="Mean Absolute Error")
    rmse: float = Field(..., description="Root Mean Square Error")
    mape: float = Field(..., description="Mean Absolute Percentage Error (%)")
    r_squared: float = Field(..., description="R-squared metric")
    data_quality: DataQualityEnum = Field(..., description="Data quality assessment")
    sample_size: int = Field(..., description="Number of samples")


class ForecastAccuracyRecordRequest(BaseModel):
    """Request schema for recording actual vs forecast."""

    forecast_id: int = Field(..., description="Forecast ID")
    actual_quantity: float = Field(..., gt=0, description="Actual quantity")


# ===== Analytics Schemas =====

class ForecastTrendResponse(BaseModel):
    """Response schema for trend analysis."""

    period: str = Field(..., description="Time period")
    average_forecast: float = Field(..., description="Average forecast")
    actual_quantity: Optional[float] = Field(None, description="Actual quantity")
    trend_direction: TrendDirectionEnum = Field(..., description="Trend direction")
    growth_rate: float = Field(..., description="Growth rate (%)")


class SeasonalityAnalysisResponse(BaseModel):
    """Response schema for seasonality analysis."""

    month: int = Field(..., ge=1, le=12, description="Month")
    seasonal_factor: float = Field(..., description="Seasonal factor")
    average_demand: float = Field(..., description="Average demand for month")
    historical_records: int = Field(..., description="Number of historical records")


class GeographicPatternResponse(BaseModel):
    """Response schema for geographic patterns."""

    district_id: int = Field(..., description="District ID")
    district_name: str = Field(..., description="District name")
    average_forecast: float = Field(..., description="Average forecast")
    forecast_count: int = Field(..., description="Number of forecasts")
    performance_score: float = Field(..., description="Performance score (0-1)")


class ForecastComparisonResponse(BaseModel):
    """Response schema for comparing forecasts."""

    method1: str = Field(..., description="First method")
    method2: str = Field(..., description="Second method")
    method1_forecast: float = Field(..., description="Method 1 forecast")
    method2_forecast: float = Field(..., description="Method 2 forecast")
    difference: float = Field(..., description="Absolute difference")
    difference_percent: float = Field(..., description="Percentage difference")
    better_method: str = Field(..., description="Method with better historical accuracy")


class ForecastSummaryResponse(BaseModel):
    """Response schema for forecast summary."""

    total_forecasts: int = Field(..., description="Total forecasts")
    draft_count: int = Field(..., description="Draft forecasts")
    approved_count: int = Field(..., description="Approved forecasts")
    active_count: int = Field(..., description="Active forecasts")
    average_confidence: float = Field(..., description="Average confidence level")
    forecast_range: tuple = Field(..., description="Min and max forecast values")
    update_date: datetime = Field(..., description="Last update date")


class BulkGenerationResultResponse(BaseModel):
    """Response schema for bulk forecast generation."""

    total_requested: int = Field(..., description="Total forecasts requested")
    successful: int = Field(..., description="Successfully generated")
    failed: int = Field(..., description="Failed generation")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="Detailed errors")
    generation_time_seconds: float = Field(..., description="Time taken")


# ===== Filter Schemas =====

class DateRangeFilterRequest(BaseModel):
    """Request schema for date range filtering."""

    start_date: date = Field(..., description="Start date")
    end_date: date = Field(..., description="End date")

    @validator("end_date")
    def validate_date_range(cls, v, values):
        """Validate date range."""
        if "start_date" in values:
            if v <= values["start_date"]:
                raise ValueError("End date must be after start date")
        return v


class ForecastFilterRequest(BaseModel):
    """Request schema for forecast filtering."""

    product_ids: Optional[List[int]] = Field(None, description="Filter by product IDs")
    season_ids: Optional[List[int]] = Field(None, description="Filter by season IDs")
    district_ids: Optional[List[int]] = Field(None, description="Filter by district IDs")
    status: Optional[ForecastStatusEnum] = Field(None, description="Filter by status")
    methods: Optional[List[ForecastMethodEnum]] = Field(None, description="Filter by methods")
    min_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Minimum confidence")
    date_range: Optional[DateRangeFilterRequest] = Field(None, description="Date range filter")
    skip: int = Field(0, ge=0, description="Records to skip")
    limit: int = Field(20, ge=1, le=100, description="Records to return")

