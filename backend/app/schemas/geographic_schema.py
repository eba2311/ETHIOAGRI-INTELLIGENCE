"""
Geographic Data Schemas

Pydantic schemas for geographic hierarchy management:
Regions, Zones, Districts with filtering and hierarchical queries.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ==================== ENUMS ====================

class ClimateZoneEnum(str, Enum):
    """Climate zone classification."""

    HIGHLAND = "HIGHLAND"
    MIDLAND = "MIDLAND"
    LOWLAND = "LOWLAND"


class SortDirectionEnum(str, Enum):
    """Sort direction."""

    ASC = "asc"
    DESC = "desc"


# ==================== REGION SCHEMAS ====================

class RegionCreateRequest(BaseModel):
    """Request to create a region."""

    name: str = Field(..., min_length=1, max_length=255, description="Region name")
    code: str = Field(..., min_length=1, max_length=10, description="Unique region code")
    name_am: Optional[str] = Field(None, max_length=255, description="Amharic name")
    latitude: Optional[float] = Field(None, description="Region latitude (-90 to 90)")
    longitude: Optional[float] = Field(None, description="Region longitude (-180 to 180)")
    area_km2: Optional[float] = Field(None, ge=0, description="Area in square kilometers")
    population_estimate: Optional[int] = Field(None, ge=0, description="Estimated population")

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v):
        """Validate latitude range."""
        if v is not None and not (-90 <= v <= 90):
            raise ValueError("Latitude must be between -90 and 90")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v):
        """Validate longitude range."""
        if v is not None and not (-180 <= v <= 180):
            raise ValueError("Longitude must be between -180 and 180")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Oromia",
                "code": "OR",
                "name_am": "ኦሮሚያ",
                "latitude": 9.5,
                "longitude": 40.5,
                "area_km2": 353573,
                "population_estimate": 50000000,
            }
        }


class RegionUpdateRequest(BaseModel):
    """Request to update a region."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    name_am: Optional[str] = Field(None, max_length=255)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_km2: Optional[float] = Field(None, ge=0)
    population_estimate: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None

    class Config:
        json_schema_extra = {
            "example": {
                "population_estimate": 52000000,
                "is_active": True,
            }
        }


class RegionListFilterRequest(BaseModel):
    """Request to list and filter regions."""

    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(10, ge=5, le=100, description="Items per page")
    search: Optional[str] = Field(None, max_length=100, description="Search by name or code")
    is_active: Optional[bool] = Field(None, description="Filter by active status")
    sort_by: str = Field("name", description="Sort field")
    sort_direction: SortDirectionEnum = Field(SortDirectionEnum.ASC, description="Sort direction")

    class Config:
        json_schema_extra = {
            "example": {
                "page": 1,
                "page_size": 10,
                "search": "Oromia",
                "is_active": True,
                "sort_by": "name",
                "sort_direction": "asc",
            }
        }


class RegionResponse(BaseModel):
    """Region response."""

    id: int
    name: str
    code: str
    name_am: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    area_km2: Optional[float]
    population_estimate: Optional[int]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class RegionListResponse(BaseModel):
    """Paginated region list response."""

    items: List[RegionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool

    class Config:
        from_attributes = True


# ==================== ZONE SCHEMAS ====================

class ZoneCreateRequest(BaseModel):
    """Request to create a zone."""

    region_id: int = Field(..., description="Parent region ID")
    name: str = Field(..., min_length=1, max_length=255, description="Zone name")
    code: str = Field(..., min_length=1, max_length=10, description="Zone code")
    name_am: Optional[str] = Field(None, max_length=255, description="Amharic name")
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_km2: Optional[float] = Field(None, ge=0)
    population_estimate: Optional[int] = Field(None, ge=0)

    class Config:
        json_schema_extra = {
            "example": {
                "region_id": 1,
                "name": "West Hararghe",
                "code": "WH",
                "name_am": "ምዕራብ ሐረርጌ",
                "latitude": 9.3,
                "longitude": 41.0,
                "area_km2": 7000,
                "population_estimate": 1500000,
            }
        }


class ZoneUpdateRequest(BaseModel):
    """Request to update a zone."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    name_am: Optional[str] = Field(None, max_length=255)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_km2: Optional[float] = Field(None, ge=0)
    population_estimate: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None


class ZoneResponse(BaseModel):
    """Zone response."""

    id: int
    region_id: int
    name: str
    code: str
    name_am: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    area_km2: Optional[float]
    population_estimate: Optional[int]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ZoneListResponse(BaseModel):
    """Paginated zone list response."""

    items: List[ZoneResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool


# ==================== DISTRICT SCHEMAS ====================

class DistrictCreateRequest(BaseModel):
    """Request to create a district."""

    zone_id: int = Field(..., description="Parent zone ID")
    name: str = Field(..., min_length=1, max_length=255, description="District name")
    code: str = Field(..., min_length=1, max_length=10, description="District code")
    name_am: Optional[str] = Field(None, max_length=255, description="Amharic name")
    alternate_names: Optional[str] = Field(None, description="Comma-separated alternative names")
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_km2: Optional[float] = Field(None, ge=0)
    population_estimate: Optional[int] = Field(None, ge=0)
    elevation_meters: Optional[int] = Field(None, ge=0)
    climate_zone: Optional[ClimateZoneEnum] = None
    boundary_geojson: Optional[Dict[str, Any]] = Field(None, description="GeoJSON boundary")

    class Config:
        json_schema_extra = {
            "example": {
                "zone_id": 1,
                "name": "Adama",
                "code": "AD",
                "name_am": "አዳማ",
                "latitude": 8.5,
                "longitude": 39.3,
                "area_km2": 1200,
                "population_estimate": 500000,
                "elevation_meters": 1600,
                "climate_zone": "MIDLAND",
                "boundary_geojson": {
                    "type": "FeatureCollection",
                    "features": []
                }
            }
        }


class DistrictUpdateRequest(BaseModel):
    """Request to update a district."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    name_am: Optional[str] = Field(None, max_length=255)
    alternate_names: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_km2: Optional[float] = Field(None, ge=0)
    population_estimate: Optional[int] = Field(None, ge=0)
    elevation_meters: Optional[int] = Field(None, ge=0)
    climate_zone: Optional[ClimateZoneEnum] = None
    boundary_geojson: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None

    class Config:
        json_schema_extra = {
            "example": {
                "population_estimate": 520000,
                "climate_zone": "MIDLAND",
                "is_active": True,
            }
        }


class DistrictListFilterRequest(BaseModel):
    """Request to filter and list districts."""

    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(10, ge=5, le=100, description="Items per page")
    search: Optional[str] = Field(None, max_length=100, description="Search by name or code")
    is_active: Optional[bool] = Field(None, description="Filter by active status")
    climate_zone: Optional[ClimateZoneEnum] = None
    sort_by: str = Field("name", description="Sort field")
    sort_direction: SortDirectionEnum = Field(SortDirectionEnum.ASC)

    class Config:
        json_schema_extra = {
            "example": {
                "page": 1,
                "page_size": 10,
                "search": "Adama",
                "is_active": True,
                "climate_zone": "MIDLAND",
            }
        }


class DistrictResponse(BaseModel):
    """District response."""

    id: int
    zone_id: int
    name: str
    code: str
    name_am: Optional[str]
    alternate_names: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    area_km2: Optional[float]
    population_estimate: Optional[int]
    elevation_meters: Optional[int]
    climate_zone: Optional[str]
    is_active: bool
    region_name: str
    zone_name: str
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class DistrictDetailResponse(DistrictResponse):
    """Detailed district response with boundary."""

    boundary_geojson: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True


class DistrictListResponse(BaseModel):
    """Paginated district list response."""

    items: List[DistrictResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool


# ==================== KEBELE / GANDA SCHEMAS ====================

class KebeleCreateRequest(BaseModel):
    district_id: int = Field(..., description="Parent woreda/district ID")
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=20)
    name_om: Optional[str] = Field(None, max_length=255, description="Oromo name")
    name_am: Optional[str] = Field(None, max_length=255, description="Amharic name")
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_km2: Optional[float] = Field(None, ge=0)
    population_estimate: Optional[int] = Field(None, ge=0)


class KebeleUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    name_om: Optional[str] = Field(None, max_length=255)
    name_am: Optional[str] = Field(None, max_length=255)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_km2: Optional[float] = Field(None, ge=0)
    population_estimate: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None


class KebeleResponse(BaseModel):
    id: int
    district_id: int
    name: str
    code: str
    name_om: Optional[str]
    name_am: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    area_km2: Optional[float]
    population_estimate: Optional[int]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class BulkKebeleImportRequest(BaseModel):
    district_id: int = Field(..., description="Parent woreda/district ID")
    kebeles: List[KebeleCreateRequest] = Field(..., min_length=1)


# ==================== HIERARCHICAL QUERIES ====================

class DistrictHierarchyItem(BaseModel):
    """District item in hierarchy."""

    id: int
    name: str
    code: str
    population: Optional[int]
    climate_zone: Optional[str]


class ZoneHierarchyItem(BaseModel):
    """Zone item in hierarchy with districts."""

    id: int
    name: str
    code: str
    districts: List[DistrictHierarchyItem]


class RegionHierarchyResponse(BaseModel):
    """Complete region hierarchy response."""

    region: Dict[str, Any]  # Contains id, name, code, zones

    class Config:
        json_schema_extra = {
            "example": {
                "region": {
                    "id": 1,
                    "name": "Oromia",
                    "code": "OR",
                    "zones": [
                        {
                            "id": 1,
                            "name": "West Hararghe",
                            "code": "WH",
                            "districts": [
                                {
                                    "id": 1,
                                    "name": "Adama",
                                    "code": "AD",
                                    "population": 500000,
                                    "climate_zone": "MIDLAND"
                                }
                            ]
                        }
                    ]
                }
            }
        }


# ==================== STATISTICS ====================

class RegionStatisticsResponse(BaseModel):
    """Region statistics response."""

    region_id: int
    region_name: str
    zone_count: int
    district_count: int
    total_population: int
    total_area_km2: float
    climate_distribution: Dict[str, int]

    class Config:
        json_schema_extra = {
            "example": {
                "region_id": 1,
                "region_name": "Oromia",
                "zone_count": 12,
                "district_count": 180,
                "total_population": 50000000,
                "total_area_km2": 353573,
                "climate_distribution": {
                    "HIGHLAND": 50,
                    "MIDLAND": 80,
                    "LOWLAND": 50
                }
            }
        }


class ZoneStatisticsResponse(BaseModel):
    """Zone statistics response."""

    zone_id: int
    zone_name: str
    region_name: Optional[str]
    district_count: int
    total_population: int
    total_area_km2: float


# ==================== BOUNDARY ====================

class BoundarySetRequest(BaseModel):
    """Request to set district boundary."""

    boundary_geojson: Dict[str, Any] = Field(..., description="GeoJSON boundary")
    source: Optional[str] = Field(None, max_length=255, description="Data source")
    notes: Optional[str] = Field(None, description="Notes about the boundary")

    class Config:
        json_schema_extra = {
            "example": {
                "boundary_geojson": {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "geometry": {
                                "type": "Polygon",
                                "coordinates": [[[8.5, 39.3], [8.6, 39.3], [8.6, 39.4], [8.5, 39.4], [8.5, 39.3]]]
                            }
                        }
                    ]
                },
                "source": "Central Statistics Agency",
                "notes": "Updated boundary from latest census"
            }
        }


class BoundaryResponse(BaseModel):
    """Boundary response."""

    district_id: int
    boundary_geojson: Dict[str, Any]
    source: Optional[str]
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== BULK OPERATIONS ====================

class BulkDistrictImportRequest(BaseModel):
    """Request to bulk import districts."""

    zone_id: int = Field(..., description="Zone ID for all districts")
    districts: List[DistrictCreateRequest] = Field(..., min_length=1, description="List of districts to import")

    class Config:
        json_schema_extra = {
            "example": {
                "zone_id": 1,
                "districts": [
                    {
                        "name": "District 1",
                        "code": "D1",
                        "latitude": 8.5,
                        "longitude": 39.3
                    },
                    {
                        "name": "District 2",
                        "code": "D2",
                        "latitude": 8.6,
                        "longitude": 39.4
                    }
                ]
            }
        }


class BulkImportResponse(BaseModel):
    """Response from bulk import."""

    total_imported: int
    successful: int
    failed: int
    errors: Optional[List[Dict[str, Any]]]

    class Config:
        json_schema_extra = {
            "example": {
                "total_imported": 180,
                "successful": 178,
                "failed": 2,
                "errors": [
                    {"index": 5, "error": "Duplicate code"},
                    {"index": 12, "error": "Invalid latitude"}
                ]
            }
        }
