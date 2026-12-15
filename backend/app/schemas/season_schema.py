"""
Agricultural Season Schemas

Pydantic schemas for season CRUD operations, season configuration,
timeline management, and seasonal analytics.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import date, datetime
from enum import Enum


# ==================== ENUMS ====================

class SeasonStatusEnum(str, Enum):
    """Season status enumeration."""

    PLANNING = "PLANNING"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"


class SortDirectionEnum(str, Enum):
    """Sort direction."""

    ASC = "asc"
    DESC = "desc"


# ==================== REQUEST SCHEMAS ====================

class SeasonCreateRequest(BaseModel):
    """Request to create a season."""

    name: str = Field(..., min_length=1, max_length=100, description="Season name")
    code: str = Field(..., min_length=1, max_length=20, description="Unique season code")
    year: int = Field(..., ge=2000, le=2100, description="Year of the season")
    season_number: int = Field(..., ge=1, le=12, description="Season sequence number")
    start_date: date = Field(..., description="Season start date")
    end_date: date = Field(..., description="Season end date")
    planting_period_start: Optional[date] = Field(None, description="Planting period start")
    planting_period_end: Optional[date] = Field(None, description="Planting period end")
    purchasing_period_start: date = Field(..., description="Purchasing period start")
    purchasing_period_end: date = Field(..., description="Purchasing period end")
    forecast_deadline_date: date = Field(..., description="Forecast deadline date")
    description: Optional[str] = Field(None, max_length=500, description="Season description")
    is_primary: bool = Field(False, description="Is this the primary season for the year?")

    @field_validator("start_date", "end_date", "forecast_deadline_date")
    @classmethod
    def validate_dates_are_dates(cls, v):
        """Ensure dates are valid."""
        if not isinstance(v, date):
            raise ValueError("Must be a valid date")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Belg 2024",
                "code": "BELG2024",
                "year": 2024,
                "season_number": 1,
                "start_date": "2024-02-01",
                "end_date": "2024-05-31",
                "planting_period_start": "2024-02-15",
                "planting_period_end": "2024-04-30",
                "purchasing_period_start": "2024-01-01",
                "purchasing_period_end": "2024-05-15",
                "forecast_deadline_date": "2024-01-20",
                "description": "Main rain-fed agricultural season",
                "is_primary": True,
            }
        }


class SeasonUpdateRequest(BaseModel):
    """Request to update a season."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    planting_period_start: Optional[date] = None
    planting_period_end: Optional[date] = None
    purchasing_period_start: Optional[date] = None
    purchasing_period_end: Optional[date] = None
    forecast_deadline_date: Optional[date] = None
    status: Optional[SeasonStatusEnum] = None
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None

    class Config:
        json_schema_extra = {
            "example": {
                "forecast_deadline_date": "2024-01-25",
                "is_primary": True,
                "is_active": True,
            }
        }


class SeasonListFilterRequest(BaseModel):
    """Request to list and filter seasons."""

    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(10, ge=5, le=100, description="Items per page")
    year: Optional[int] = Field(None, description="Filter by year")
    status: Optional[SeasonStatusEnum] = Field(None, description="Filter by status")
    is_active: Optional[bool] = Field(None, description="Filter by active status")
    search: Optional[str] = Field(None, max_length=100, description="Search by name or code")
    sort_by: str = Field("start_date", description="Sort field")
    sort_direction: SortDirectionEnum = Field(SortDirectionEnum.DESC)

    class Config:
        json_schema_extra = {
            "example": {
                "page": 1,
                "page_size": 10,
                "year": 2024,
                "status": "ACTIVE",
                "search": "Belg",
                "sort_by": "start_date",
                "sort_direction": "desc",
            }
        }


class SeasonTransitionRequest(BaseModel):
    """Request to transition season status."""

    new_status: SeasonStatusEnum = Field(..., description="Target status")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for transition")

    class Config:
        json_schema_extra = {
            "example": {
                "new_status": "ACTIVE",
                "reason": "Season has started on schedule"
            }
        }


# ==================== RESPONSE SCHEMAS ====================

class SeasonResponse(BaseModel):
    """Season response."""

    id: int
    name: str
    code: str
    year: int
    season_number: int
    start_date: date
    end_date: date
    planting_period_start: Optional[date]
    planting_period_end: Optional[date]
    purchasing_period_start: date
    purchasing_period_end: date
    forecast_deadline_date: date
    status: str
    is_primary: bool
    is_active: bool
    description: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class SeasonDetailResponse(SeasonResponse):
    """Detailed season response with computed properties."""

    is_ongoing: bool
    has_started: bool
    days_until_forecast_deadline: int
    forecast_deadline_passed: bool

    class Config:
        from_attributes = True


class SeasonListResponse(BaseModel):
    """Paginated season list response."""

    items: List[SeasonResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool


class TimelineInfo(BaseModel):
    """Season timeline information."""

    season_id: int
    season_name: str
    status: str
    is_ongoing: bool
    has_started: bool
    start_date: date
    end_date: date
    total_days: int
    days_elapsed: int
    days_remaining: int
    planting_period: Dict[str, Optional[date]]
    purchasing_period: Dict[str, date]
    forecast_deadline: date
    forecast_deadline_passed: bool
    days_until_forecast_deadline: int


class SeasonTimelineResponse(BaseModel):
    """Response with detailed timeline information."""

    timeline: TimelineInfo


class SeasonStatisticsResponse(BaseModel):
    """Season statistics response."""

    season_id: int
    season_name: str
    code: str
    year: int
    status: str
    is_primary: bool
    duration_days: int
    progress_percentage: float
    timeline: TimelineInfo

    class Config:
        json_schema_extra = {
            "example": {
                "season_id": 1,
                "season_name": "Belg 2024",
                "code": "BELG2024",
                "year": 2024,
                "status": "ACTIVE",
                "is_primary": True,
                "duration_days": 120,
                "progress_percentage": 45.5,
                "timeline": {
                    "season_id": 1,
                    "season_name": "Belg 2024",
                    "status": "ACTIVE",
                    "is_ongoing": True,
                    "has_started": True,
                    "start_date": "2024-02-01",
                    "end_date": "2024-05-31",
                    "total_days": 120,
                    "days_elapsed": 55,
                    "days_remaining": 65,
                }
            }
        }


class ForecastStatusInfo(BaseModel):
    """Forecast status for a season."""

    id: int
    name: str
    code: str
    forecast_deadline: date


class SeasonsForecastStatusResponse(BaseModel):
    """Forecast status for all seasons."""

    total_seasons: int
    pending_forecast: List[ForecastStatusInfo]
    forecast_deadline_passed: List[ForecastStatusInfo]
    not_started: List[ForecastStatusInfo]

    class Config:
        json_schema_extra = {
            "example": {
                "total_seasons": 3,
                "pending_forecast": [
                    {
                        "id": 1,
                        "name": "Belg 2024",
                        "code": "BELG2024",
                        "forecast_deadline": "2024-01-20"
                    }
                ],
                "forecast_deadline_passed": [],
                "not_started": [
                    {
                        "id": 2,
                        "name": "Kiremt 2024",
                        "code": "KIREMT2024",
                        "forecast_deadline": "2024-05-15"
                    }
                ]
            }
        }


class YearlySeason(BaseModel):
    """Season in yearly schedule."""

    id: int
    name: str
    code: str
    season_number: int
    start_date: date
    end_date: date
    status: str
    is_primary: bool
    forecast_deadline: date


class YearlyScheduleResponse(BaseModel):
    """Yearly season schedule response."""

    year: int
    total_seasons: int
    seasons: List[YearlySeason]

    class Config:
        json_schema_extra = {
            "example": {
                "year": 2024,
                "total_seasons": 2,
                "seasons": [
                    {
                        "id": 1,
                        "name": "Belg 2024",
                        "code": "BELG2024",
                        "season_number": 1,
                        "start_date": "2024-02-01",
                        "end_date": "2024-05-31",
                        "status": "PLANNING",
                        "is_primary": True,
                        "forecast_deadline": "2024-01-20"
                    },
                    {
                        "id": 2,
                        "name": "Kiremt 2024",
                        "code": "KIREMT2024",
                        "season_number": 2,
                        "start_date": "2024-06-01",
                        "end_date": "2024-09-30",
                        "status": "PLANNING",
                        "is_primary": False,
                        "forecast_deadline": "2024-05-15"
                    }
                ]
            }
        }


class SeasonTransitionResponse(BaseModel):
    """Response after season status transition."""

    id: int
    name: str
    code: str
    old_status: str
    new_status: str
    message: str = "Season status transitioned successfully"

    class Config:
        from_attributes = True


class BulkSeasonImportRequest(BaseModel):
    """Request to bulk import seasons."""

    year: int = Field(..., ge=2000, le=2100, description="Year for all seasons")
    seasons: List[SeasonCreateRequest] = Field(..., min_length=1, description="List of seasons")


class BulkImportResponse(BaseModel):
    """Response from bulk import."""

    total_imported: int
    successful: int
    failed: int
    errors: Optional[List[Dict[str, Any]]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "total_imported": 3,
                "successful": 3,
                "failed": 0,
                "errors": None
            }
        }
