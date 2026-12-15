"""
Agricultural Season Routes

API endpoints for season CRUD operations, season configuration,
timeline management, and seasonal analytics.
"""

from fastapi import APIRouter, Depends, status, Header, Query, Path
from sqlalchemy.orm import Session
from typing import Optional
from math import ceil

from app.database import get_db
from app.services.season_service import SeasonService
from app.schemas.season_schema import (
    SeasonCreateRequest,
    SeasonUpdateRequest,
    SeasonListFilterRequest,
    SeasonTransitionRequest,
    SeasonResponse,
    SeasonDetailResponse,
    SeasonListResponse,
    TimelineInfo,
    SeasonTimelineResponse,
    SeasonStatisticsResponse,
    SeasonsForecastStatusResponse,
    YearlyScheduleResponse,
    SeasonTransitionResponse,
    BulkSeasonImportRequest,
    BulkImportResponse,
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

logger = get_logger(__name__)

# Create router
router = APIRouter(
    prefix="/seasons",
    tags=["Seasons"],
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


# ==================== SEASON CRUD ENDPOINTS ====================

@router.post(
    "/",
    response_model=SeasonResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create season",
    description="Create a new agricultural season.",
)
def create_season(
    request: SeasonCreateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Create a new agricultural season."""
    logger.info(f"Creating season: {request.name} by user {current_user_id}")
    service = SeasonService(db)

    try:
        season = service.create_season(
            name=request.name,
            code=request.code,
            year=request.year,
            season_number=request.season_number,
            start_date=request.start_date,
            end_date=request.end_date,
            planting_period_start=request.planting_period_start,
            planting_period_end=request.planting_period_end,
            purchasing_period_start=request.purchasing_period_start,
            purchasing_period_end=request.purchasing_period_end,
            forecast_deadline_date=request.forecast_deadline_date,
            description=request.description,
            is_primary=request.is_primary,
            created_by_id=current_user_id,
        )
        return SeasonResponse.from_orm(season)
    except (DuplicateRecordError, ValidationError) as e:
        logger.warning(f"Season creation failed: {str(e)}")
        raise


@router.get(
    "/{season_id}",
    response_model=SeasonDetailResponse,
    summary="Get season",
)
def get_season(
    season_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get season by ID."""
    service = SeasonService(db)
    try:
        season = service.get_season_by_id(season_id)
        return SeasonDetailResponse.from_orm(season)
    except ResourceNotFoundError as e:
        logger.warning(f"Season not found: {season_id}")
        raise


@router.get(
    "/",
    response_model=SeasonListResponse,
    summary="List seasons",
)
def list_seasons(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=5, le=100),
    year: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None, max_length=100),
    sort_by: str = Query("start_date"),
    sort_direction: str = Query("desc"),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """List seasons with filtering and pagination."""
    service = SeasonService(db)

    try:
        seasons, total = service.list_seasons(
            page=page,
            page_size=page_size,
            year=year,
            status=status,
            is_active=is_active,
            search=search,
            sort_by=sort_by,
            sort_direction=sort_direction,
        )

        total_pages = ceil(total / page_size) if total > 0 else 1

        return SeasonListResponse(
            items=[SeasonResponse.from_orm(s) for s in seasons],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )
    except ValidationError as e:
        logger.warning(f"Season listing failed: {str(e)}")
        raise


@router.put(
    "/{season_id}",
    response_model=SeasonResponse,
    summary="Update season",
)
def update_season(
    season_id: int,
    request: SeasonUpdateRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update season details."""
    logger.info(f"Updating season: {season_id}")
    service = SeasonService(db)

    try:
        season = service.update_season(
            season_id=season_id,
            name=request.name,
            description=request.description,
            start_date=request.start_date,
            end_date=request.end_date,
            planting_period_start=request.planting_period_start,
            planting_period_end=request.planting_period_end,
            purchasing_period_start=request.purchasing_period_start,
            purchasing_period_end=request.purchasing_period_end,
            forecast_deadline_date=request.forecast_deadline_date,
            status=request.status.value if request.status else None,
            is_primary=request.is_primary,
            is_active=request.is_active,
            updated_by_id=current_user_id,
        )
        return SeasonResponse.from_orm(season)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Season update failed: {str(e)}")
        raise


@router.delete(
    "/{season_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete season",
)
def delete_season(
    season_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Delete (deactivate) a season."""
    logger.info(f"Deleting season: {season_id}")
    service = SeasonService(db)

    try:
        service.delete_season(season_id)
    except (ResourceNotFoundError, OperationNotAllowedError) as e:
        logger.warning(f"Season deletion failed: {str(e)}")
        raise


# ==================== SEASON LIFECYCLE ====================

@router.post(
    "/{season_id}/transition/",
    response_model=SeasonResponse,
    summary="Transition season status",
    description="Transition season to new status (PLANNING → ACTIVE → COMPLETED → ARCHIVED).",
)
def transition_season_status(
    season_id: int,
    request: SeasonTransitionRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Transition season to new status."""
    logger.info(f"Transitioning season {season_id} to {request.new_status}")
    service = SeasonService(db)

    try:
        season = service.transition_season_status(
            season_id=season_id,
            new_status=request.new_status.value,
            updated_by_id=current_user_id,
        )
        return SeasonResponse.from_orm(season)
    except (ResourceNotFoundError, ValidationError) as e:
        logger.warning(f"Season transition failed: {str(e)}")
        raise


# ==================== SEASON QUERIES ====================

@router.get(
    "/current/",
    response_model=Optional[SeasonDetailResponse],
    summary="Get current season",
    description="Get the currently ongoing agricultural season.",
)
def get_current_season(
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get current ongoing season."""
    service = SeasonService(db)
    season = service.get_current_season()
    if season:
        return SeasonDetailResponse.from_orm(season)
    return None


@router.get(
    "/year/{year}/",
    response_model=list,
    summary="Get seasons by year",
    description="Get all seasons for a specific year.",
)
def get_seasons_by_year(
    year: int = Path(..., ge=2000, le=2100),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get seasons for a specific year."""
    service = SeasonService(db)
    seasons = service.get_seasons_by_year(year)
    return [SeasonResponse.from_orm(s) for s in seasons]


@router.get(
    "/year/{year}/primary/",
    response_model=Optional[SeasonDetailResponse],
    summary="Get primary season",
    description="Get the primary season for a specific year.",
)
def get_primary_season_for_year(
    year: int = Path(..., ge=2000, le=2100),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get primary season for a year."""
    service = SeasonService(db)
    season = service.get_primary_season_for_year(year)
    if season:
        return SeasonDetailResponse.from_orm(season)
    return None


@router.get(
    "/upcoming/",
    response_model=list,
    summary="Get upcoming seasons",
    description="Get seasons starting within specified days.",
)
def get_upcoming_seasons(
    days_ahead: int = Query(30, ge=1, le=365, description="Days to look ahead"),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get upcoming seasons."""
    service = SeasonService(db)
    seasons = service.get_upcoming_seasons(days_ahead)
    return [SeasonResponse.from_orm(s) for s in seasons]


@router.get(
    "/status/{status}/",
    response_model=list,
    summary="Get seasons by status",
)
def get_seasons_by_status(
    status: str = Path(..., description="Season status"),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get all seasons with specific status."""
    service = SeasonService(db)
    try:
        seasons = service.get_seasons_by_status(status)
        return [SeasonResponse.from_orm(s) for s in seasons]
    except ValidationError as e:
        logger.warning(f"Status filter failed: {str(e)}")
        raise


# ==================== SEASON TIMELINE & ANALYTICS ====================

@router.get(
    "/{season_id}/timeline/",
    response_model=TimelineInfo,
    summary="Get season timeline",
)
def get_season_timeline(
    season_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get detailed timeline information for a season."""
    service = SeasonService(db)
    try:
        timeline = service.get_season_timeline_info(season_id)
        return TimelineInfo(**timeline)
    except ResourceNotFoundError as e:
        logger.warning(f"Timeline fetch failed: {str(e)}")
        raise


@router.get(
    "/{season_id}/statistics/",
    response_model=SeasonStatisticsResponse,
    summary="Get season statistics",
)
def get_season_statistics(
    season_id: int,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get statistics for a season."""
    service = SeasonService(db)
    try:
        stats = service.get_season_statistics(season_id)
        timeline = TimelineInfo(**stats["timeline"])
        stats["timeline"] = timeline
        return SeasonStatisticsResponse(**stats)
    except ResourceNotFoundError as e:
        logger.warning(f"Statistics fetch failed: {str(e)}")
        raise


@router.get(
    "/forecast/status/",
    response_model=SeasonsForecastStatusResponse,
    summary="Get forecast status",
    description="Get forecast deadline status for all active seasons.",
)
def get_seasons_forecast_status(
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get forecast status for all seasons."""
    service = SeasonService(db)
    status = service.get_seasons_forecast_status()
    return SeasonsForecastStatusResponse(**status)


@router.get(
    "/year/{year}/schedule/",
    response_model=YearlyScheduleResponse,
    summary="Get yearly schedule",
    description="Get complete season schedule for a year.",
)
def get_yearly_schedule(
    year: int = Path(..., ge=2000, le=2100),
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get complete season schedule for a year."""
    service = SeasonService(db)
    schedule = service.get_yearly_season_schedule(year)
    return YearlyScheduleResponse(**schedule)


# ==================== BULK OPERATIONS ====================

@router.post(
    "/bulk/import/",
    response_model=BulkImportResponse,
    summary="Bulk import seasons",
    description="Import multiple seasons at once.",
)
def bulk_import_seasons(
    request: BulkSeasonImportRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Bulk import seasons."""
    logger.info(f"Bulk importing {len(request.seasons)} seasons")
    service = SeasonService(db)

    successful = 0
    failed = 0
    errors = []

    for index, season_req in enumerate(request.seasons):
        try:
            service.create_season(
                name=season_req.name,
                code=season_req.code,
                year=request.year,
                season_number=season_req.season_number,
                start_date=season_req.start_date,
                end_date=season_req.end_date,
                planting_period_start=season_req.planting_period_start,
                planting_period_end=season_req.planting_period_end,
                purchasing_period_start=season_req.purchasing_period_start,
                purchasing_period_end=season_req.purchasing_period_end,
                forecast_deadline_date=season_req.forecast_deadline_date,
                description=season_req.description,
                is_primary=season_req.is_primary,
                created_by_id=current_user_id,
            )
            successful += 1
        except Exception as e:
            failed += 1
            errors.append({
                "index": index,
                "code": season_req.code,
                "error": str(e),
            })
            logger.warning(f"Failed to import season {season_req.code}: {str(e)}")

    return BulkImportResponse(
        total_imported=len(request.seasons),
        successful=successful,
        failed=failed,
        errors=errors if errors else None,
    )
