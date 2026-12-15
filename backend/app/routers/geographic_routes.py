"""
Geographic Data Routes

API endpoints for geographic hierarchy management:
Regions, Zones, Districts with filtering, hierarchical queries,
and geographic statistics.
"""

from fastapi import APIRouter, Depends, status, Header, Query
from sqlalchemy.orm import Session
from typing import Optional
from math import ceil

from app.database import get_db
from app.services.geographic_service import GeographicService
from app.schemas.geographic_schema import (
    RegionCreateRequest,
    RegionUpdateRequest,
    RegionListFilterRequest,
    RegionResponse,
    RegionListResponse,
    ZoneCreateRequest,
    ZoneUpdateRequest,
    ZoneResponse,
    ZoneListResponse,
    DistrictCreateRequest,
    DistrictUpdateRequest,
    DistrictListFilterRequest,
    DistrictResponse,
    DistrictDetailResponse,
    DistrictListResponse,
    RegionHierarchyResponse,
    RegionStatisticsResponse,
    ZoneStatisticsResponse,
    BoundarySetRequest,
    BoundaryResponse,
    BulkDistrictImportRequest,
    BulkImportResponse,
    KebeleCreateRequest,
    KebeleUpdateRequest,
    KebeleResponse,
    BulkKebeleImportRequest,
)
from app.exceptions import (
    AuthenticationError,
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
    OperationNotAllowedError,
)
from app.utils.security import decode_token
from app.logging_config import get_logger
from app.models.geographic import District

logger = get_logger(__name__)

# Create router
router = APIRouter(
    prefix="/geographic",
    tags=["Geographic Data"],
    responses={
        401: {"description": "Unauthorized"},
        404: {"description": "Not Found"},
        422: {"description": "Validation Error"},
        500: {"description": "Internal Server Error"},
    },
)


# ==================== DEPENDENCY INJECTION ====================

def get_current_user_id(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> int:
    """Extract and validate current user ID from JWT token."""
    if not authorization:
        raise AuthenticationError("Missing authorization header")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError("Invalid authorization header format")

    token = parts[1]

    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid token: missing user ID")
        return int(user_id)
    except Exception as e:
        logger.warning(f"Token validation failed: {str(e)}")
        raise AuthenticationError(f"Invalid token: {str(e)}")


# ==================== REGION ENDPOINTS ====================

@router.post(
    "/regions/",
    response_model=RegionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create region",
    description="Create a new geographic region.",
)
def create_region(
    request: RegionCreateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new region."""
    logger.info(f"Creating region: {request.name} by user {current_user_id}")
    service = GeographicService(db)

    try:
        region = service.create_region(
            name=request.name,
            code=request.code,
            name_am=request.name_am,
            latitude=request.latitude,
            longitude=request.longitude,
            area_km2=request.area_km2,
            population_estimate=request.population_estimate,
        )
        return RegionResponse.from_orm(region)
    except (DuplicateRecordError, ValidationError) as e:
        logger.warning(f"Region creation failed: {str(e)}")
        raise


@router.get(
    "/regions/{region_id}",
    response_model=RegionResponse,
    summary="Get region",
)
def get_region(
    region_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get region by ID."""
    service = GeographicService(db)
    try:
        region = service.get_region_by_id(region_id)
        return RegionResponse.from_orm(region)
    except ResourceNotFoundError as e:
        logger.warning(f"Region not found: {region_id}")
        raise


@router.get(
    "/regions/",
    response_model=RegionListResponse,
    summary="List regions",
)
def list_regions(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=5, le=100),
    search: Optional[str] = Query(None, max_length=100),
    is_active: Optional[bool] = Query(True),
    sort_by: str = Query("name"),
    sort_direction: str = Query("asc"),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List regions with filtering and pagination."""
    service = GeographicService(db)

    try:
        regions, total = service.list_regions(
            page=page,
            page_size=page_size,
            search=search,
            is_active=is_active,
            sort_by=sort_by,
            sort_direction=sort_direction,
        )

        total_pages = ceil(total / page_size) if total > 0 else 1

        return RegionListResponse(
            items=[RegionResponse.from_orm(r) for r in regions],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
    except ValidationError as e:
        logger.warning(f"Region listing failed: {str(e)}")
        raise


@router.put(
    "/regions/{region_id}",
    response_model=RegionResponse,
    summary="Update region",
)
def update_region(
    region_id: int,
    request: RegionUpdateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update region details."""
    logger.info(f"Updating region: {region_id}")
    service = GeographicService(db)

    try:
        region = service.update_region(
            region_id=region_id,
            name=request.name,
            name_am=request.name_am,
            latitude=request.latitude,
            longitude=request.longitude,
            area_km2=request.area_km2,
            population_estimate=request.population_estimate,
            is_active=request.is_active,
        )
        return RegionResponse.from_orm(region)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Region update failed: {str(e)}")
        raise


# ==================== ZONE ENDPOINTS ====================

@router.post(
    "/zones/",
    response_model=ZoneResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create zone",
)
def create_zone(
    request: ZoneCreateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new zone within a region."""
    logger.info(f"Creating zone: {request.name} in region {request.region_id}")
    service = GeographicService(db)

    try:
        zone = service.create_zone(
            region_id=request.region_id,
            name=request.name,
            code=request.code,
            name_am=request.name_am,
            latitude=request.latitude,
            longitude=request.longitude,
            area_km2=request.area_km2,
            population_estimate=request.population_estimate,
        )
        return ZoneResponse.from_orm(zone)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Zone creation failed: {str(e)}")
        raise


@router.get(
    "/zones/{zone_id}",
    response_model=ZoneResponse,
    summary="Get zone",
)
def get_zone(
    zone_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get zone by ID."""
    service = GeographicService(db)
    try:
        zone = service.get_zone_by_id(zone_id)
        return ZoneResponse.from_orm(zone)
    except ResourceNotFoundError as e:
        logger.warning(f"Zone not found: {zone_id}")
        raise


@router.get(
    "/regions/{region_id}/zones/",
    response_model=ZoneListResponse,
    summary="List zones by region",
)
def list_zones_by_region(
    region_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=5, le=100),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List all zones within a region."""
    service = GeographicService(db)

    try:
        zones, total = service.list_zones_by_region(
            region_id=region_id,
            page=page,
            page_size=page_size,
        )

        total_pages = ceil(total / page_size) if total > 0 else 1

        return ZoneListResponse(
            items=[ZoneResponse.from_orm(z) for z in zones],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
    except ResourceNotFoundError as e:
        logger.warning(f"Zone listing failed: {str(e)}")
        raise


@router.put(
    "/zones/{zone_id}",
    response_model=ZoneResponse,
    summary="Update zone",
)
def update_zone(
    zone_id: int,
    request: ZoneUpdateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update zone details."""
    service = GeographicService(db)

    try:
        zone = service.update_zone(
            zone_id=zone_id,
            name=request.name,
            name_am=request.name_am,
            latitude=request.latitude,
            longitude=request.longitude,
            area_km2=request.area_km2,
            population_estimate=request.population_estimate,
            is_active=request.is_active,
        )
        return ZoneResponse.from_orm(zone)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Zone update failed: {str(e)}")
        raise


# ==================== DISTRICT ENDPOINTS ====================

@router.get(
    "/districts/",
    response_model=DistrictListResponse,
    summary="List all districts",
)
def list_all_districts(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=5, le=100),
    search: Optional[str] = Query(None, max_length=100),
    is_active: Optional[bool] = Query(True),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List districts across all zones for forecasting and operations."""
    query = db.query(District).filter(District.deleted_at.is_(None))
    if is_active is not None:
        query = query.filter(District.is_active == is_active)
    if search:
        query = query.filter(District.name.ilike(f"%{search}%"))

    total = query.count()
    districts = query.order_by(District.name).offset((page - 1) * page_size).limit(page_size).all()
    total_pages = ceil(total / page_size) if total > 0 else 1
    return DistrictListResponse(
        items=[DistrictResponse.from_orm(district) for district in districts],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_previous=page > 1,
    )

@router.post(
    "/districts/",
    response_model=DistrictResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create district",
    description="Create a new district (woreda) - PRIMARY PREDICTION UNIT.",
)
def create_district(
    request: DistrictCreateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new district within a zone."""
    logger.info(f"Creating district: {request.name} in zone {request.zone_id}")
    service = GeographicService(db)

    try:
        district = service.create_district(
            zone_id=request.zone_id,
            name=request.name,
            code=request.code,
            name_am=request.name_am,
            alternate_names=request.alternate_names,
            latitude=request.latitude,
            longitude=request.longitude,
            area_km2=request.area_km2,
            population_estimate=request.population_estimate,
            elevation_meters=request.elevation_meters,
            climate_zone=request.climate_zone.value if request.climate_zone else None,
            boundary_geojson=request.boundary_geojson,
            created_by_id=current_user_id,
        )
        return DistrictResponse.from_orm(district)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"District creation failed: {str(e)}")
        raise


@router.get(
    "/districts/{district_id}",
    response_model=DistrictDetailResponse,
    summary="Get district",
)
def get_district(
    district_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get district details with boundary."""
    service = GeographicService(db)
    try:
        district = service.get_district_by_id(district_id)
        return DistrictDetailResponse.from_orm(district)
    except ResourceNotFoundError as e:
        logger.warning(f"District not found: {district_id}")
        raise


@router.get(
    "/zones/{zone_id}/districts/",
    response_model=DistrictListResponse,
    summary="List districts by zone",
)
def list_districts_by_zone(
    zone_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=5, le=100),
    search: Optional[str] = Query(None, max_length=100),
    is_active: Optional[bool] = Query(True),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List districts within a zone."""
    service = GeographicService(db)

    try:
        districts, total = service.list_districts_by_zone(
            zone_id=zone_id,
            page=page,
            page_size=page_size,
            search=search,
            is_active=is_active,
        )

        total_pages = ceil(total / page_size) if total > 0 else 1

        return DistrictListResponse(
            items=[DistrictResponse.from_orm(d) for d in districts],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
    except ResourceNotFoundError as e:
        logger.warning(f"District listing failed: {str(e)}")
        raise


@router.get(
    "/regions/{region_id}/districts/",
    response_model=DistrictListResponse,
    summary="List all districts by region",
)
def list_districts_by_region(
    region_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=5, le=100),
    is_active: Optional[bool] = Query(True),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List all districts within a region (across all zones)."""
    service = GeographicService(db)

    try:
        districts, total = service.list_districts_by_region(
            region_id=region_id,
            page=page,
            page_size=page_size,
            is_active=is_active,
        )

        total_pages = ceil(total / page_size) if total > 0 else 1

        return DistrictListResponse(
            items=[DistrictResponse.from_orm(d) for d in districts],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
    except ResourceNotFoundError as e:
        logger.warning(f"District listing failed: {str(e)}")
        raise


@router.put(
    "/districts/{district_id}",
    response_model=DistrictResponse,
    summary="Update district",
)
def update_district(
    district_id: int,
    request: DistrictUpdateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update district details."""
    logger.info(f"Updating district: {district_id}")
    service = GeographicService(db)

    try:
        district = service.update_district(
            district_id=district_id,
            name=request.name,
            name_am=request.name_am,
            alternate_names=request.alternate_names,
            latitude=request.latitude,
            longitude=request.longitude,
            area_km2=request.area_km2,
            population_estimate=request.population_estimate,
            elevation_meters=request.elevation_meters,
            climate_zone=request.climate_zone.value if request.climate_zone else None,
            boundary_geojson=request.boundary_geojson,
            is_active=request.is_active,
        )
        return DistrictResponse.from_orm(district)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"District update failed: {str(e)}")
        raise


@router.delete(
    "/districts/{district_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete district",
)
def delete_district(
    district_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Delete (deactivate) a district."""
    logger.info(f"Deleting district: {district_id}")
    service = GeographicService(db)

    try:
        service.delete_district(district_id)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"District deletion failed: {str(e)}")
        raise


# ==================== KEBELE / GANDA ENDPOINTS ====================

@router.post(
    "/kebeles/",
    response_model=KebeleResponse,
    summary="Create a kebele/ganda",
)
def create_kebele(
    request: KebeleCreateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    return KebeleResponse.from_orm(
        GeographicService(db).create_kebele(
            district_id=request.district_id,
            name=request.name,
            code=request.code,
            name_om=request.name_om,
            name_am=request.name_am,
            latitude=request.latitude,
            longitude=request.longitude,
            area_km2=request.area_km2,
            population_estimate=request.population_estimate,
        )
    )


@router.get(
    "/districts/{district_id}/kebeles/",
    response_model=dict,
)
def list_kebeles_by_district(
    district_id: int,
    page: int = 1,
    page_size: int = 10,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    items, total = GeographicService(db).list_kebeles_by_district(
        district_id=district_id,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
    )
    total_pages = ceil(total / page_size) if total else 0
    return {
        "items": [KebeleResponse.from_orm(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_previous": page > 1,
    }


@router.put(
    "/kebeles/{kebele_id}/",
    response_model=KebeleResponse,
)
def update_kebele(
    kebele_id: int,
    request: KebeleUpdateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    kebele = GeographicService(db).update_kebele(
        kebele_id,
        **request.model_dump(exclude_unset=True),
    )
    return KebeleResponse.from_orm(kebele)


@router.post(
    "/kebeles/bulk/",
)
def bulk_import_kebeles(
    request: BulkKebeleImportRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    result = GeographicService(db).bulk_create_kebeles(
        district_id=request.district_id,
        kebeles=[item.model_dump(exclude={"district_id"}) for item in request.kebeles],
    )
    return result


@router.delete(
    "/kebeles/{kebele_id}/",
)
def delete_kebele(
    kebele_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    GeographicService(db).delete_kebele(kebele_id)
    return {"success": True, "kebele_id": kebele_id}


# ==================== HIERARCHICAL QUERIES ====================

@router.get(
    "/regions/{region_id}/hierarchy/",
    response_model=RegionHierarchyResponse,
    summary="Get region hierarchy",
    description="Get complete geographic hierarchy for a region.",
)
def get_region_hierarchy(
    region_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get complete region hierarchy with zones and districts."""
    logger.info(f"Fetching hierarchy for region: {region_id}")
    service = GeographicService(db)

    try:
        hierarchy = service.get_full_hierarchy(region_id)
        return RegionHierarchyResponse(region=hierarchy["region"])
    except ResourceNotFoundError as e:
        logger.warning(f"Hierarchy fetch failed: {str(e)}")
        raise


@router.get(
    "/districts/active/",
    response_model=list,
    summary="Get all active districts",
    description="Get all active districts (prediction units).",
)
def get_active_districts(
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get all active districts."""
    service = GeographicService(db)
    districts = service.get_active_districts()
    return [DistrictResponse.from_orm(d) for d in districts]


@router.get(
    "/districts/climate/{climate_zone}/",
    response_model=list,
    summary="Get districts by climate",
)
def get_districts_by_climate(
    climate_zone: str,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get districts by climate zone (HIGHLAND, MIDLAND, LOWLAND)."""
    service = GeographicService(db)

    try:
        districts = service.get_districts_by_climate(climate_zone)
        return [DistrictResponse.from_orm(d) for d in districts]
    except ValidationError as e:
        logger.warning(f"Climate filter failed: {str(e)}")
        raise


# ==================== STATISTICS ====================

@router.get(
    "/regions/{region_id}/statistics/",
    response_model=RegionStatisticsResponse,
    summary="Get region statistics",
)
def get_region_statistics(
    region_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get statistics for a region."""
    service = GeographicService(db)

    try:
        stats = service.get_region_statistics(region_id)
        return RegionStatisticsResponse(**stats)
    except ResourceNotFoundError as e:
        logger.warning(f"Statistics fetch failed: {str(e)}")
        raise


@router.get(
    "/zones/{zone_id}/statistics/",
    response_model=ZoneStatisticsResponse,
    summary="Get zone statistics",
)
def get_zone_statistics(
    zone_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get statistics for a zone."""
    service = GeographicService(db)

    try:
        stats = service.get_zone_statistics(zone_id)
        return ZoneStatisticsResponse(**stats)
    except ResourceNotFoundError as e:
        logger.warning(f"Statistics fetch failed: {str(e)}")
        raise


# ==================== BOUNDARY MANAGEMENT ====================

@router.post(
    "/districts/{district_id}/boundary/",
    response_model=BoundaryResponse,
    summary="Set district boundary",
)
def set_district_boundary(
    district_id: int,
    request: BoundarySetRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Set or update district boundary."""
    logger.info(f"Setting boundary for district: {district_id}")
    service = GeographicService(db)

    try:
        boundary = service.set_district_boundary(
            district_id=district_id,
            boundary_geojson=request.boundary_geojson,
            source=request.source,
            notes=request.notes,
            created_by_id=current_user_id,
        )
        return BoundaryResponse.from_orm(boundary)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Boundary setting failed: {str(e)}")
        raise


@router.get(
    "/districts/{district_id}/boundary/",
    summary="Get district boundary",
)
def get_district_boundary(
    district_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get district boundary as GeoJSON."""
    service = GeographicService(db)

    try:
        boundary = service.get_district_boundary(district_id)
        return {"boundary_geojson": boundary}
    except ResourceNotFoundError as e:
        logger.warning(f"Boundary fetch failed: {str(e)}")
        raise
