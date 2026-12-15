"""
Agricultural Season Management Service

Comprehensive season management including season CRUD operations,
season configuration, timeline management, and seasonal analytics.
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.season import Season
from app.exceptions import (
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)
from app.logging_config import get_logger
from app.config import settings

logger = get_logger(__name__)


class SeasonService:
    """
    Comprehensive season management service.

    Handles:
    - Season CRUD operations (create, read, update, delete)
    - Season lifecycle management (PLANNING → ACTIVE → COMPLETED → ARCHIVED)
    - Season timeline configuration (planting, purchasing, forecasting)
    - Seasonal analytics and statistics
    - Season filtering and querying
    """

    def __init__(self, db: Session):
        """
        Initialize season service.

        Args:
            db: Database session
        """
        self.db = db

    # ==================== SEASON CRUD OPERATIONS ====================

    def create_season(
        self,
        name: str,
        code: str,
        year: int,
        season_number: int,
        start_date: date,
        end_date: date,
        planting_period_start: Optional[date] = None,
        planting_period_end: Optional[date] = None,
        purchasing_period_start: date = None,
        purchasing_period_end: date = None,
        forecast_deadline_date: date = None,
        description: Optional[str] = None,
        is_primary: bool = False,
        created_by_id: int = None,
    ) -> Season:
        """
        Create a new agricultural season.

        Args:
            name: Season name (e.g., "Belg 2024", "Kiremt 2024")
            code: Unique season code (e.g., "BELG2024", "KIREMT2024")
            year: Year of the season
            season_number: Season sequence (1=Belg, 2=Kiremt, 3=Post-harvest, etc.)
            start_date: Season start date
            end_date: Season end date
            planting_period_start: Planting period start date
            planting_period_end: Planting period end date
            purchasing_period_start: Purchasing period start date
            purchasing_period_end: Purchasing period end date
            forecast_deadline_date: Deadline for demand forecasts
            description: Season description
            is_primary: Is this the primary season for the year?
            created_by_id: User ID creating this season

        Returns:
            Created Season object

        Raises:
            DuplicateRecordError: If season code already exists
            ValidationError: If validation fails
        """
        logger.info(f"Creating season: {name} ({code})")

        # Check for duplicate code
        existing = self.db.query(Season).filter(Season.code == code).first()
        if existing:
            logger.warning(f"Season creation failed: Duplicate code - {code}")
            raise DuplicateRecordError(f"Season with code {code} already exists")

        # Validate dates
        if start_date >= end_date:
            raise ValidationError("Start date must be before end date")

        if planting_period_start and planting_period_end:
            if planting_period_start >= planting_period_end:
                raise ValidationError("Planting period start must be before end")
            if not (start_date <= planting_period_start <= end_date):
                raise ValidationError("Planting period must be within season dates")

        if purchasing_period_start and purchasing_period_end:
            if purchasing_period_start >= purchasing_period_end:
                raise ValidationError("Purchasing period start must be before end")
            if not (start_date <= purchasing_period_start <= end_date):
                raise ValidationError("Purchasing period must be within season dates")

        if forecast_deadline_date:
            if not (start_date <= forecast_deadline_date <= end_date):
                raise ValidationError("Forecast deadline must be within season dates")

        # Validate season number
        if season_number < 1 or season_number > 12:
            raise ValidationError("Season number must be between 1 and 12")

        # Create season
        season = Season(
            name=name.strip(),
            code=code.strip().upper(),
            year=year,
            season_number=season_number,
            start_date=start_date,
            end_date=end_date,
            planting_period_start=planting_period_start,
            planting_period_end=planting_period_end,
            purchasing_period_start=purchasing_period_start,
            purchasing_period_end=purchasing_period_end,
            forecast_deadline_date=forecast_deadline_date,
            description=description.strip() if description else None,
            is_primary=is_primary,
            status="PLANNING",
            is_active=True,
            created_by=created_by_id or 1,
        )

        try:
            self.db.add(season)
            self.db.commit()
            self.db.refresh(season)
            logger.info(f"Season created: {name} (ID: {season.id})")
            return season
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating season: {str(e)}")
            raise ValidationError(f"Failed to create season: {str(e)}")

    def get_season_by_id(self, season_id: int) -> Season:
        """
        Get season by ID.

        Args:
            season_id: Season ID

        Returns:
            Season object

        Raises:
            ResourceNotFoundError: If season not found
        """
        season = self.db.query(Season).filter(Season.id == season_id).first()
        if not season:
            raise ResourceNotFoundError(f"Season with ID {season_id} not found")
        return season

    def get_season_by_code(self, code: str) -> Season:
        """
        Get season by code.

        Args:
            code: Season code

        Returns:
            Season object

        Raises:
            ResourceNotFoundError: If season not found
        """
        season = self.db.query(Season).filter(Season.code == code.upper()).first()
        if not season:
            raise ResourceNotFoundError(f"Season with code {code} not found")
        return season

    def list_seasons(
        self,
        page: int = 1,
        page_size: int = 10,
        year: Optional[int] = None,
        status: Optional[str] = None,
        is_active: Optional[bool] = True,
        search: Optional[str] = None,
        sort_by: str = "start_date",
        sort_direction: str = "desc",
    ) -> Tuple[List[Season], int]:
        """
        List seasons with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            year: Filter by year
            status: Filter by status (PLANNING, ACTIVE, COMPLETED, ARCHIVED)
            is_active: Filter by active status
            search: Search by name or code
            sort_by: Field to sort by
            sort_direction: Sort direction (asc/desc)

        Returns:
            Tuple of (list of seasons, total count)

        Raises:
            ValidationError: If parameters are invalid
        """
        logger.debug(f"Listing seasons: page={page}, year={year}, status={status}")

        if page < 1:
            raise ValidationError("Page must be >= 1")
        if page_size < 5 or page_size > 100:
            raise ValidationError("Page size must be between 5 and 100")

        query = self.db.query(Season)

        # Apply filters
        if year is not None:
            query = query.filter(Season.year == year)

        if status is not None:
            valid_statuses = ["PLANNING", "ACTIVE", "COMPLETED", "ARCHIVED"]
            if status.upper() not in valid_statuses:
                raise ValidationError(f"Invalid status: {status}")
            query = query.filter(Season.status == status.upper())

        if is_active is not None:
            query = query.filter(Season.is_active == is_active)

        if search:
            search_term = f"%{search.lower()}%"
            query = query.filter(
                or_(
                    Season.name.ilike(search_term),
                    Season.code.ilike(search_term),
                )
            )

        # Get total count
        total_count = query.count()

        # Apply sorting
        sort_column = getattr(Season, sort_by, Season.start_date)
        if sort_direction.lower() == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        # Apply pagination
        offset = (page - 1) * page_size
        seasons = query.offset(offset).limit(page_size).all()

        return seasons, total_count

    def update_season(
        self,
        season_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        planting_period_start: Optional[date] = None,
        planting_period_end: Optional[date] = None,
        purchasing_period_start: Optional[date] = None,
        purchasing_period_end: Optional[date] = None,
        forecast_deadline_date: Optional[date] = None,
        status: Optional[str] = None,
        is_primary: Optional[bool] = None,
        is_active: Optional[bool] = None,
        updated_by_id: Optional[int] = None,
    ) -> Season:
        """
        Update season details.

        Args:
            season_id: Season ID
            name: Updated name
            description: Updated description
            start_date: Updated start date
            end_date: Updated end date
            planting_period_start: Updated planting start
            planting_period_end: Updated planting end
            purchasing_period_start: Updated purchasing start
            purchasing_period_end: Updated purchasing end
            forecast_deadline_date: Updated forecast deadline
            status: Updated status
            is_primary: Updated primary flag
            is_active: Updated active flag
            updated_by_id: User ID making update

        Returns:
            Updated Season object

        Raises:
            ResourceNotFoundError: If season not found
            ValidationError: If validation fails
        """
        logger.info(f"Updating season: {season_id}")

        season = self.get_season_by_id(season_id)

        # Update fields if provided
        if name is not None:
            season.name = name.strip()
        if description is not None:
            season.description = description.strip() if description else None
        
        # Validate and update dates
        new_start = start_date if start_date is not None else season.start_date
        new_end = end_date if end_date is not None else season.end_date

        if new_start >= new_end:
            raise ValidationError("Start date must be before end date")

        if start_date is not None:
            season.start_date = start_date
        if end_date is not None:
            season.end_date = end_date

        if planting_period_start is not None:
            season.planting_period_start = planting_period_start
        if planting_period_end is not None:
            season.planting_period_end = planting_period_end

        if purchasing_period_start is not None:
            season.purchasing_period_start = purchasing_period_start
        if purchasing_period_end is not None:
            season.purchasing_period_end = purchasing_period_end

        if forecast_deadline_date is not None:
            season.forecast_deadline_date = forecast_deadline_date

        if status is not None:
            valid_statuses = ["PLANNING", "ACTIVE", "COMPLETED", "ARCHIVED"]
            if status.upper() not in valid_statuses:
                raise ValidationError(f"Invalid status: {status}")
            season.status = status.upper()

        if is_primary is not None:
            season.is_primary = is_primary
        if is_active is not None:
            season.is_active = is_active

        season.updated_by = updated_by_id
        season.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            self.db.refresh(season)
            logger.info(f"Season updated: {season_id}")
            return season
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating season: {str(e)}")
            raise ValidationError(f"Failed to update season: {str(e)}")

    def delete_season(self, season_id: int) -> None:
        """
        Delete (deactivate) a season.

        Args:
            season_id: Season ID

        Raises:
            ResourceNotFoundError: If season not found
            OperationNotAllowedError: If season cannot be deleted
        """
        logger.info(f"Deleting season: {season_id}")

        season = self.get_season_by_id(season_id)

        # Prevent deletion of active seasons
        if season.status == "ACTIVE":
            raise OperationNotAllowedError("Cannot delete an active season")

        # Soft delete
        season.is_active = False
        season.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            logger.info(f"Season deleted: {season_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting season: {str(e)}")
            raise ValidationError(f"Failed to delete season: {str(e)}")

    # ==================== SEASON LIFECYCLE MANAGEMENT ====================

    def transition_season_status(
        self,
        season_id: int,
        new_status: str,
        updated_by_id: Optional[int] = None,
    ) -> Season:
        """
        Transition season to new status.

        Valid transitions:
        - PLANNING → ACTIVE (when season starts)
        - ACTIVE → COMPLETED (when season ends)
        - COMPLETED → ARCHIVED (archival)
        - Any → Any (admin override)

        Args:
            season_id: Season ID
            new_status: New status
            updated_by_id: User making transition

        Returns:
            Updated Season object

        Raises:
            ResourceNotFoundError: If season not found
            ValidationError: If transition invalid
        """
        logger.info(f"Transitioning season {season_id} to {new_status}")

        season = self.get_season_by_id(season_id)

        valid_statuses = ["PLANNING", "ACTIVE", "COMPLETED", "ARCHIVED"]
        if new_status.upper() not in valid_statuses:
            raise ValidationError(f"Invalid status: {new_status}")

        # Validate transitions
        current = season.status
        new = new_status.upper()

        valid_transitions = {
            "PLANNING": ["ACTIVE", "ARCHIVED"],
            "ACTIVE": ["COMPLETED", "ARCHIVED"],
            "COMPLETED": ["ARCHIVED"],
            "ARCHIVED": ["ARCHIVED"],
        }

        if new not in valid_transitions.get(current, []):
            raise ValidationError(
                f"Invalid transition from {current} to {new}"
            )

        season.status = new
        season.updated_by = updated_by_id
        season.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            self.db.refresh(season)
            logger.info(f"Season transitioned: {season_id} → {new_status}")
            return season
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error transitioning season: {str(e)}")
            raise ValidationError(f"Failed to transition season: {str(e)}")

    # ==================== SEASON QUERIES ====================

    def get_current_season(self) -> Optional[Season]:
        """
        Get currently ongoing season.

        Returns:
            Current Season or None if no active season
        """
        logger.debug("Fetching current season")

        today = datetime.now().date()
        season = (
            self.db.query(Season)
            .filter(
                Season.start_date <= today,
                Season.end_date >= today,
                Season.is_active == True,
            )
            .first()
        )

        return season

    def get_seasons_by_year(self, year: int) -> List[Season]:
        """
        Get all seasons for a year.

        Args:
            year: Year to fetch

        Returns:
            List of seasons for the year
        """
        logger.debug(f"Fetching seasons for year: {year}")

        seasons = (
            self.db.query(Season)
            .filter(Season.year == year, Season.is_active == True)
            .order_by(Season.season_number.asc())
            .all()
        )

        return seasons

    def get_primary_season_for_year(self, year: int) -> Optional[Season]:
        """
        Get primary season for a year.

        Args:
            year: Year to fetch

        Returns:
            Primary season or None
        """
        logger.debug(f"Fetching primary season for year: {year}")

        season = (
            self.db.query(Season)
            .filter(
                Season.year == year,
                Season.is_primary == True,
                Season.is_active == True,
            )
            .first()
        )

        return season

    def get_upcoming_seasons(self, days_ahead: int = 30) -> List[Season]:
        """
        Get seasons starting within specified days.

        Args:
            days_ahead: Number of days to look ahead

        Returns:
            List of upcoming seasons
        """
        logger.debug(f"Fetching seasons starting within {days_ahead} days")

        today = datetime.now().date()
        future_date = today + timedelta(days=days_ahead)

        seasons = (
            self.db.query(Season)
            .filter(
                Season.start_date >= today,
                Season.start_date <= future_date,
                Season.is_active == True,
            )
            .order_by(Season.start_date.asc())
            .all()
        )

        return seasons

    def get_seasons_by_status(self, status: str) -> List[Season]:
        """
        Get all seasons with specific status.

        Args:
            status: Season status

        Returns:
            List of seasons with status
        """
        logger.debug(f"Fetching seasons with status: {status}")

        valid_statuses = ["PLANNING", "ACTIVE", "COMPLETED", "ARCHIVED"]
        if status.upper() not in valid_statuses:
            raise ValidationError(f"Invalid status: {status}")

        seasons = (
            self.db.query(Season)
            .filter(Season.status == status.upper())
            .order_by(Season.start_date.desc())
            .all()
        )

        return seasons

    # ==================== SEASON TIMELINE ANALYSIS ====================

    def get_season_timeline_info(self, season_id: int) -> Dict[str, Any]:
        """
        Get detailed timeline information for a season.

        Args:
            season_id: Season ID

        Returns:
            Dictionary with timeline details

        Raises:
            ResourceNotFoundError: If season not found
        """
        logger.debug(f"Fetching timeline info for season: {season_id}")

        season = self.get_season_by_id(season_id)
        today = datetime.now().date()

        return {
            "season_id": season.id,
            "season_name": season.name,
            "status": season.status,
            "is_ongoing": season.is_ongoing,
            "has_started": season.has_started,
            "start_date": season.start_date,
            "end_date": season.end_date,
            "total_days": (season.end_date - season.start_date).days,
            "days_elapsed": max(0, (today - season.start_date).days),
            "days_remaining": max(0, (season.end_date - today).days),
            "planting_period": {
                "start": season.planting_period_start,
                "end": season.planting_period_end,
            },
            "purchasing_period": {
                "start": season.purchasing_period_start,
                "end": season.purchasing_period_end,
            },
            "forecast_deadline": season.forecast_deadline_date,
            "forecast_deadline_passed": season.forecast_deadline_passed,
            "days_until_forecast_deadline": season.days_until_forecast_deadline,
        }

    def get_seasons_forecast_status(self) -> Dict[str, Any]:
        """
        Get forecast deadline status for all active seasons.

        Returns:
            Dictionary with forecast status for each season
        """
        logger.debug("Fetching forecast status for all seasons")

        seasons = (
            self.db.query(Season)
            .filter(Season.is_active == True)
            .order_by(Season.start_date.desc())
            .all()
        )

        status = {
            "total_seasons": len(seasons),
            "pending_forecast": [],
            "forecast_deadline_passed": [],
            "not_started": [],
        }

        today = datetime.now().date()

        for season in seasons:
            info = {
                "id": season.id,
                "name": season.name,
                "code": season.code,
                "forecast_deadline": season.forecast_deadline_date,
            }

            if season.has_started and not season.forecast_deadline_passed:
                status["pending_forecast"].append(info)
            elif season.forecast_deadline_passed:
                status["forecast_deadline_passed"].append(info)
            elif not season.has_started:
                status["not_started"].append(info)

        return status

    # ==================== SEASONAL STATISTICS ====================

    def get_season_statistics(self, season_id: int) -> Dict[str, Any]:
        """
        Get statistics for a season.

        Args:
            season_id: Season ID

        Returns:
            Dictionary with season statistics

        Raises:
            ResourceNotFoundError: If season not found
        """
        logger.debug(f"Calculating statistics for season: {season_id}")

        season = self.get_season_by_id(season_id)

        timeline = self.get_season_timeline_info(season_id)

        return {
            "season_id": season.id,
            "season_name": season.name,
            "code": season.code,
            "year": season.year,
            "status": season.status,
            "is_primary": season.is_primary,
            "timeline": timeline,
            "duration_days": timeline["total_days"],
            "progress_percentage": round(
                (timeline["days_elapsed"] / timeline["total_days"] * 100)
                if timeline["total_days"] > 0
                else 0,
                2,
            ),
        }

    def get_yearly_season_schedule(self, year: int) -> Dict[str, Any]:
        """
        Get complete season schedule for a year.

        Args:
            year: Year to fetch

        Returns:
            Dictionary with yearly schedule
        """
        logger.debug(f"Fetching yearly schedule for: {year}")

        seasons = self.get_seasons_by_year(year)

        schedule = {
            "year": year,
            "total_seasons": len(seasons),
            "seasons": [],
        }

        for season in seasons:
            schedule["seasons"].append(
                {
                    "id": season.id,
                    "name": season.name,
                    "code": season.code,
                    "season_number": season.season_number,
                    "start_date": season.start_date,
                    "end_date": season.end_date,
                    "status": season.status,
                    "is_primary": season.is_primary,
                    "forecast_deadline": season.forecast_deadline_date,
                }
            )

        return schedule
