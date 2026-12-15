"""
Agricultural Season Service Tests

Unit tests for season management including CRUD operations,
lifecycle management, timeline analysis, and seasonal analytics.
"""

import pytest
from datetime import date, timedelta
from app.services.season_service import SeasonService
from app.models.season import Season
from app.exceptions import (
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)


class TestSeasonCreation:
    """Test season creation."""

    def test_create_season_success(self, db):
        """Test successful season creation."""
        service = SeasonService(db)
        today = date.today()

        season = service.create_season(
            name="Belg 2024",
            code="BELG2024",
            year=2024,
            season_number=1,
            start_date=today,
            end_date=today + timedelta(days=120),
            planting_period_start=today + timedelta(days=10),
            planting_period_end=today + timedelta(days=70),
            purchasing_period_start=today - timedelta(days=30),
            purchasing_period_end=today + timedelta(days=90),
            forecast_deadline_date=today - timedelta(days=20),
            description="Main rain-fed agricultural season",
            is_primary=True,
        )

        assert season.id is not None
        assert season.name == "Belg 2024"
        assert season.code == "BELG2024"
        assert season.status == "PLANNING"
        assert season.is_active == True

    def test_create_season_duplicate_code(self, db):
        """Test season creation with duplicate code."""
        service = SeasonService(db)
        today = date.today()

        # Create first season
        service.create_season(
            name="Belg 2024",
            code="BELG2024",
            year=2024,
            season_number=1,
            start_date=today,
            end_date=today + timedelta(days=120),
            purchasing_period_start=today,
            purchasing_period_end=today + timedelta(days=100),
            forecast_deadline_date=today,
        )

        # Try to create with duplicate code
        with pytest.raises(DuplicateRecordError):
            service.create_season(
                name="Other Belg",
                code="BELG2024",
                year=2024,
                season_number=1,
                start_date=today,
                end_date=today + timedelta(days=120),
                purchasing_period_start=today,
                purchasing_period_end=today + timedelta(days=100),
                forecast_deadline_date=today,
            )

    def test_create_season_invalid_dates(self, db):
        """Test season creation with invalid date range."""
        service = SeasonService(db)
        today = date.today()

        # Start date after end date
        with pytest.raises(ValidationError):
            service.create_season(
                name="Belg 2024",
                code="BELG2024",
                year=2024,
                season_number=1,
                start_date=today + timedelta(days=120),  # End before start
                end_date=today,
                purchasing_period_start=today,
                purchasing_period_end=today + timedelta(days=100),
                forecast_deadline_date=today,
            )

    def test_create_season_invalid_season_number(self, db):
        """Test season creation with invalid season number."""
        service = SeasonService(db)
        today = date.today()

        with pytest.raises(ValidationError):
            service.create_season(
                name="Invalid",
                code="INVALID",
                year=2024,
                season_number=15,  # Invalid
                start_date=today,
                end_date=today + timedelta(days=120),
                purchasing_period_start=today,
                purchasing_period_end=today + timedelta(days=100),
                forecast_deadline_date=today,
            )

    def test_create_season_uppercase_code(self, db):
        """Test season code is stored in uppercase."""
        service = SeasonService(db)
        today = date.today()

        season = service.create_season(
            name="Belg 2024",
            code="belg2024",  # lowercase
            year=2024,
            season_number=1,
            start_date=today,
            end_date=today + timedelta(days=120),
            purchasing_period_start=today,
            purchasing_period_end=today + timedelta(days=100),
            forecast_deadline_date=today,
        )

        assert season.code == "BELG2024"


class TestSeasonRetrieval:
    """Test season retrieval."""

    def test_get_season_by_id(self, db, create_test_season):
        """Test getting season by ID."""
        season = create_test_season()
        service = SeasonService(db)

        retrieved = service.get_season_by_id(season.id)

        assert retrieved.id == season.id
        assert retrieved.name == season.name

    def test_get_season_by_id_not_found(self, db):
        """Test getting non-existent season."""
        service = SeasonService(db)

        with pytest.raises(ResourceNotFoundError):
            service.get_season_by_id(9999)

    def test_get_season_by_code(self, db, create_test_season):
        """Test getting season by code."""
        season = create_test_season(code="BELG2024")
        service = SeasonService(db)

        retrieved = service.get_season_by_code("BELG2024")

        assert retrieved.id == season.id


class TestSeasonListing:
    """Test season listing and filtering."""

    def test_list_seasons_basic(self, db, create_test_season):
        """Test basic season listing."""
        create_test_season(name="Belg 2024", code="BELG2024")
        create_test_season(name="Kiremt 2024", code="KIREMT2024")

        service = SeasonService(db)
        seasons, total = service.list_seasons()

        assert len(seasons) >= 2
        assert total >= 2

    def test_list_seasons_by_year(self, db, create_test_season):
        """Test filtering seasons by year."""
        create_test_season(name="Season 2024", code="S2024", year=2024)
        create_test_season(name="Season 2025", code="S2025", year=2025)

        service = SeasonService(db)
        seasons, total = service.list_seasons(year=2024)

        assert all(s.year == 2024 for s in seasons)
        assert total >= 1

    def test_list_seasons_by_status(self, db, create_test_season):
        """Test filtering seasons by status."""
        create_test_season(name="Active", code="ACT", status="ACTIVE")
        create_test_season(name="Planning", code="PLAN", status="PLANNING")

        service = SeasonService(db)
        seasons, total = service.list_seasons(status="ACTIVE")

        assert all(s.status == "ACTIVE" for s in seasons)

    def test_list_seasons_search(self, db, create_test_season):
        """Test searching seasons."""
        create_test_season(name="Belg 2024", code="BELG2024")
        create_test_season(name="Kiremt 2024", code="KIREMT2024")

        service = SeasonService(db)
        seasons, total = service.list_seasons(search="Belg")

        assert total >= 1


class TestSeasonUpdate:
    """Test season updates."""

    def test_update_season_success(self, db, create_test_season):
        """Test successful season update."""
        season = create_test_season()
        service = SeasonService(db)

        updated = service.update_season(
            season_id=season.id,
            name="Updated Name",
            is_primary=True,
        )

        assert updated.name == "Updated Name"
        assert updated.is_primary == True

    def test_update_season_dates(self, db, create_test_season):
        """Test updating season dates."""
        season = create_test_season()
        service = SeasonService(db)
        new_end = season.end_date + timedelta(days=10)

        updated = service.update_season(
            season_id=season.id,
            end_date=new_end,
        )

        assert updated.end_date == new_end


class TestSeasonDeletion:
    """Test season deletion."""

    def test_delete_season_success(self, db, create_test_season):
        """Test successful season deletion."""
        season = create_test_season(status="PLANNING")
        service = SeasonService(db)

        service.delete_season(season.id)

        # Verify soft delete
        deleted = db.query(Season).filter(Season.id == season.id).first()
        assert deleted.is_active == False

    def test_delete_active_season_not_allowed(self, db, create_test_season):
        """Test cannot delete active season."""
        season = create_test_season(status="ACTIVE")
        service = SeasonService(db)

        with pytest.raises(OperationNotAllowedError):
            service.delete_season(season.id)


class TestSeasonLifecycle:
    """Test season lifecycle transitions."""

    def test_transition_planning_to_active(self, db, create_test_season):
        """Test PLANNING → ACTIVE transition."""
        season = create_test_season(status="PLANNING")
        service = SeasonService(db)

        updated = service.transition_season_status(season.id, "ACTIVE")

        assert updated.status == "ACTIVE"

    def test_transition_active_to_completed(self, db, create_test_season):
        """Test ACTIVE → COMPLETED transition."""
        season = create_test_season(status="ACTIVE")
        service = SeasonService(db)

        updated = service.transition_season_status(season.id, "COMPLETED")

        assert updated.status == "COMPLETED"

    def test_transition_completed_to_archived(self, db, create_test_season):
        """Test COMPLETED → ARCHIVED transition."""
        season = create_test_season(status="COMPLETED")
        service = SeasonService(db)

        updated = service.transition_season_status(season.id, "ARCHIVED")

        assert updated.status == "ARCHIVED"

    def test_invalid_transition(self, db, create_test_season):
        """Test invalid status transition."""
        season = create_test_season(status="COMPLETED")
        service = SeasonService(db)

        with pytest.raises(ValidationError):
            service.transition_season_status(season.id, "PLANNING")


class TestSeasonQueries:
    """Test season queries."""

    def test_get_current_season(self, db, create_test_season):
        """Test getting current ongoing season."""
        today = date.today()
        create_test_season(
            name="Ongoing",
            code="ONGOING",
            start_date=today - timedelta(days=10),
            end_date=today + timedelta(days=10),
        )

        service = SeasonService(db)
        current = service.get_current_season()

        assert current is not None
        assert current.name == "Ongoing"

    def test_get_seasons_by_year(self, db, create_test_season):
        """Test getting seasons for a specific year."""
        create_test_season(name="S1", code="S1", year=2024, season_number=1)
        create_test_season(name="S2", code="S2", year=2024, season_number=2)

        service = SeasonService(db)
        seasons = service.get_seasons_by_year(2024)

        assert len(seasons) >= 2
        assert all(s.year == 2024 for s in seasons)

    def test_get_primary_season(self, db, create_test_season):
        """Test getting primary season for a year."""
        create_test_season(name="Primary", code="PRI", year=2024, is_primary=True)
        create_test_season(name="Secondary", code="SEC", year=2024, is_primary=False)

        service = SeasonService(db)
        primary = service.get_primary_season_for_year(2024)

        assert primary is not None
        assert primary.is_primary == True

    def test_get_upcoming_seasons(self, db, create_test_season):
        """Test getting upcoming seasons."""
        today = date.today()
        create_test_season(
            name="Upcoming",
            code="UP",
            start_date=today + timedelta(days=10),
            end_date=today + timedelta(days=130),
        )

        service = SeasonService(db)
        upcoming = service.get_upcoming_seasons(days_ahead=20)

        assert len(upcoming) >= 1

    def test_get_seasons_by_status(self, db, create_test_season):
        """Test getting seasons by status."""
        create_test_season(name="Active 1", code="A1", status="ACTIVE")
        create_test_season(name="Active 2", code="A2", status="ACTIVE")

        service = SeasonService(db)
        seasons = service.get_seasons_by_status("ACTIVE")

        assert all(s.status == "ACTIVE" for s in seasons)


class TestSeasonTimeline:
    """Test season timeline analysis."""

    def test_get_season_timeline(self, db, create_test_season):
        """Test getting season timeline."""
        season = create_test_season()
        service = SeasonService(db)

        timeline = service.get_season_timeline_info(season.id)

        assert timeline["season_id"] == season.id
        assert "total_days" in timeline
        assert "days_elapsed" in timeline
        assert "days_remaining" in timeline

    def test_get_forecast_status(self, db, create_test_season):
        """Test getting forecast status."""
        today = date.today()
        create_test_season(
            name="Pending",
            code="PEND",
            start_date=today - timedelta(days=10),
            end_date=today + timedelta(days=100),
            forecast_deadline_date=today + timedelta(days=50),
        )

        service = SeasonService(db)
        status = service.get_seasons_forecast_status()

        assert status["total_seasons"] >= 1
        assert len(status["pending_forecast"]) >= 1


class TestSeasonStatistics:
    """Test season statistics."""

    def test_get_season_statistics(self, db, create_test_season):
        """Test getting season statistics."""
        season = create_test_season()
        service = SeasonService(db)

        stats = service.get_season_statistics(season.id)

        assert stats["season_id"] == season.id
        assert "duration_days" in stats
        assert "progress_percentage" in stats

    def test_get_yearly_schedule(self, db, create_test_season):
        """Test getting yearly schedule."""
        create_test_season(name="S1", code="S1", year=2024, season_number=1)
        create_test_season(name="S2", code="S2", year=2024, season_number=2)

        service = SeasonService(db)
        schedule = service.get_yearly_season_schedule(2024)

        assert schedule["year"] == 2024
        assert schedule["total_seasons"] >= 2
