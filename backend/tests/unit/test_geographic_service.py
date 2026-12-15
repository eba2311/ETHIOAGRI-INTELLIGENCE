"""
Geographic Service Tests

Unit tests for geographic data management including regions, zones,
districts, hierarchies, and statistics.
"""

import pytest
from app.services.geographic_service import GeographicService
from app.models.geographic import Region, Zone, District, Kebele
from app.exceptions import (
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
)


class TestRegionCreation:
    """Test region creation."""

    def test_create_region_success(self, db):
        """Test successful region creation."""
        service = GeographicService(db)

        region = service.create_region(
            name="Oromia",
            code="OR",
            name_am="ኦሮሚያ",
            latitude=9.5,
            longitude=40.5,
            area_km2=353573,
            population_estimate=50000000,
        )

        assert region.id is not None
        assert region.name == "Oromia"
        assert region.code == "OR"
        assert region.name_am == "ኦሮሚያ"
        assert region.is_active == True

    def test_create_region_duplicate_code(self, db):
        """Test region creation with duplicate code."""
        service = GeographicService(db)

        # Create first region
        service.create_region(name="Oromia", code="OR")

        # Try to create with duplicate code
        with pytest.raises(DuplicateRecordError):
            service.create_region(name="Other", code="OR")

    def test_create_region_invalid_latitude(self, db):
        """Test region creation with invalid latitude."""
        service = GeographicService(db)

        with pytest.raises(ValidationError):
            service.create_region(
                name="Test",
                code="T1",
                latitude=95,  # Invalid
            )

    def test_create_region_invalid_longitude(self, db):
        """Test region creation with invalid longitude."""
        service = GeographicService(db)

        with pytest.raises(ValidationError):
            service.create_region(
                name="Test",
                code="T1",
                longitude=200,  # Invalid
            )

    def test_create_region_case_insensitive_code(self, db):
        """Test that region code is stored in uppercase."""
        service = GeographicService(db)

        region = service.create_region(
            name="Test",
            code="or",  # lowercase
        )

        assert region.code == "OR"


class TestRegionRetrieval:
    """Test region retrieval."""

    def test_get_region_by_id_success(self, db, create_test_region):
        """Test getting region by ID."""
        region = create_test_region()
        service = GeographicService(db)

        retrieved = service.get_region_by_id(region.id)

        assert retrieved.id == region.id
        assert retrieved.name == region.name

    def test_get_region_by_id_not_found(self, db):
        """Test getting non-existent region."""
        service = GeographicService(db)

        with pytest.raises(ResourceNotFoundError):
            service.get_region_by_id(9999)

    def test_get_region_by_code_success(self, db, create_test_region):
        """Test getting region by code."""
        region = create_test_region(code="OR")
        service = GeographicService(db)

        retrieved = service.get_region_by_code("OR")

        assert retrieved.id == region.id

    def test_get_region_by_code_case_insensitive(self, db, create_test_region):
        """Test region code lookup is case-insensitive."""
        region = create_test_region(code="OR")
        service = GeographicService(db)

        retrieved = service.get_region_by_code("or")

        assert retrieved.id == region.id


class TestRegionListing:
    """Test region listing and filtering."""

    def test_list_regions_basic(self, db, create_test_region):
        """Test basic region listing."""
        create_test_region(name="Oromia", code="OR")
        create_test_region(name="SNNPR", code="SN")
        create_test_region(name="Amhara", code="AM")

        service = GeographicService(db)
        regions, total = service.list_regions()

        assert len(regions) == 3
        assert total == 3

    def test_list_regions_pagination(self, db, create_test_region):
        """Test region listing with pagination."""
        for i in range(25):
            create_test_region(name=f"Region {i}", code=f"R{i}")

        service = GeographicService(db)

        # Page 1
        regions_p1, total = service.list_regions(page=1, page_size=10)
        assert len(regions_p1) == 10
        assert total == 25

        # Page 2
        regions_p2, _ = service.list_regions(page=2, page_size=10)
        assert len(regions_p2) == 10

        # Page 3
        regions_p3, _ = service.list_regions(page=3, page_size=10)
        assert len(regions_p3) == 5

    def test_list_regions_search(self, db, create_test_region):
        """Test region search."""
        create_test_region(name="Oromia", code="OR")
        create_test_region(name="SNNPR", code="SN")

        service = GeographicService(db)
        regions, total = service.list_regions(search="Oromia")

        assert total == 1
        assert regions[0].name == "Oromia"

    def test_list_regions_filter_inactive(self, db, create_test_region):
        """Test filtering inactive regions."""
        active = create_test_region(name="Active", code="AC", is_active=True)
        inactive = create_test_region(name="Inactive", code="IN", is_active=False)

        service = GeographicService(db)
        regions, total = service.list_regions(is_active=False)

        assert total == 1
        assert regions[0].name == "Inactive"


class TestZoneCreation:
    """Test zone creation."""

    def test_create_zone_success(self, db, create_test_region):
        """Test successful zone creation."""
        region = create_test_region()
        service = GeographicService(db)

        zone = service.create_zone(
            region_id=region.id,
            name="West Hararghe",
            code="WH",
            name_am="ምዕራብ ሐረርጌ",
            latitude=9.3,
            longitude=41.0,
            area_km2=7000,
            population_estimate=1500000,
        )

        assert zone.id is not None
        assert zone.region_id == region.id
        assert zone.name == "West Hararghe"

    def test_create_zone_nonexistent_region(self, db):
        """Test zone creation with invalid region."""
        service = GeographicService(db)

        with pytest.raises(ResourceNotFoundError):
            service.create_zone(
                region_id=9999,
                name="Test",
                code="T1",
            )


class TestDistrictCreation:
    """Test district creation."""

    def test_create_district_success(self, db, create_test_zone):
        """Test successful district creation."""
        zone = create_test_zone()
        service = GeographicService(db)

        district = service.create_district(
            zone_id=zone.id,
            name="Adama",
            code="AD",
            name_am="አዳማ",
            latitude=8.5,
            longitude=39.3,
            area_km2=1200,
            population_estimate=500000,
            elevation_meters=1600,
            climate_zone="MIDLAND",
        )

        assert district.id is not None
        assert district.zone_id == zone.id
        assert district.name == "Adama"
        assert district.climate_zone == "MIDLAND"

    def test_create_district_invalid_climate_zone(self, db, create_test_zone):
        """Test district creation with invalid climate zone."""
        zone = create_test_zone()
        service = GeographicService(db)

        with pytest.raises(ValidationError):
            service.create_district(
                zone_id=zone.id,
                name="Test",
                code="T1",
                climate_zone="INVALID",
            )

    def test_create_district_valid_climate_zones(self, db, create_test_zone):
        """Test all valid climate zones."""
        zone = create_test_zone()
        service = GeographicService(db)

        for climate in ["HIGHLAND", "MIDLAND", "LOWLAND"]:
            district = service.create_district(
                zone_id=zone.id,
                name=f"District {climate}",
                code=f"D{climate[:2]}",
                climate_zone=climate,
            )
            assert district.climate_zone == climate


class TestDistrictRetrieval:
    """Test district retrieval."""

    def test_get_district_by_id(self, db, create_test_district):
        """Test getting district by ID."""
        district = create_test_district()
        service = GeographicService(db)

        retrieved = service.get_district_by_id(district.id)

        assert retrieved.id == district.id
        assert retrieved.name == district.name

    def test_get_district_by_code(self, db, create_test_district):
        """Test getting district by code."""
        district = create_test_district(code="AD")
        service = GeographicService(db)

        retrieved = service.get_district_by_code("AD")

        assert retrieved.id == district.id


class TestDistrictListing:
    """Test district listing."""

    def test_list_districts_by_zone(self, db, create_test_zone, create_test_district):
        """Test listing districts in a zone."""
        zone = create_test_zone()

        # Create multiple districts
        for i in range(5):
            create_test_district(
                zone_id=zone.id,
                name=f"District {i}",
                code=f"D{i}",
            )

        service = GeographicService(db)
        districts, total = service.list_districts_by_zone(zone.id)

        assert len(districts) == 5
        assert total == 5

    def test_list_districts_by_region(self, db, create_test_region, create_test_zone, create_test_district):
        """Test listing all districts in a region."""
        region = create_test_region()
        zone1 = create_test_zone(region_id=region.id)
        zone2 = create_test_zone(region_id=region.id, code="Z2")

        # Create districts in both zones
        create_test_district(zone_id=zone1.id)
        create_test_district(zone_id=zone1.id, code="D2")
        create_test_district(zone_id=zone2.id, code="D3")

        service = GeographicService(db)
        districts, total = service.list_districts_by_region(region.id)

        assert len(districts) == 3
        assert total == 3


class TestDistrictUpdate:
    """Test district updates."""

    def test_update_district_success(self, db, create_test_district):
        """Test successful district update."""
        district = create_test_district()
        service = GeographicService(db)

        updated = service.update_district(
            district_id=district.id,
            name="Updated Name",
            population_estimate=600000,
            climate_zone="HIGHLAND",
        )

        assert updated.name == "Updated Name"
        assert updated.population_estimate == 600000
        assert updated.climate_zone == "HIGHLAND"

    def test_update_district_partial(self, db, create_test_district):
        """Test partial district update."""
        district = create_test_district(name="Original")
        service = GeographicService(db)

        updated = service.update_district(
            district_id=district.id,
            population_estimate=600000,
        )

        assert updated.name == "Original"  # Unchanged
        assert updated.population_estimate == 600000


class TestHierarchy:
    """Test hierarchical queries."""

    def test_get_full_hierarchy(self, db, create_test_region, create_test_zone, create_test_district):
        """Test getting complete region hierarchy."""
        region = create_test_region(name="Oromia")
        zone = create_test_zone(region_id=region.id, name="West Hararghe")
        district = create_test_district(zone_id=zone.id, name="Adama")

        service = GeographicService(db)
        hierarchy = service.get_full_hierarchy(region.id)

        assert hierarchy["region"]["name"] == "Oromia"
        assert len(hierarchy["region"]["zones"]) == 1
        assert hierarchy["region"]["zones"][0]["name"] == "West Hararghe"
        assert len(hierarchy["region"]["zones"][0]["districts"]) == 1

    def test_get_active_districts(self, db, create_test_district):
        """Test getting all active districts."""
        create_test_district(name="Active 1", is_active=True)
        create_test_district(name="Active 2", is_active=True)
        create_test_district(name="Inactive", is_active=False)

        service = GeographicService(db)
        districts = service.get_active_districts()

        assert len(districts) == 2

    def test_get_districts_by_climate(self, db, create_test_district):
        """Test getting districts by climate zone."""
        create_test_district(name="Highland", climate_zone="HIGHLAND")
        create_test_district(name="Midland", code="MD", climate_zone="MIDLAND")
        create_test_district(name="Lowland", code="LD", climate_zone="LOWLAND")

        service = GeographicService(db)
        
        highland = service.get_districts_by_climate("HIGHLAND")
        assert len(highland) == 1
        assert highland[0].climate_zone == "HIGHLAND"

        midland = service.get_districts_by_climate("MIDLAND")
        assert len(midland) == 1
        assert midland[0].climate_zone == "MIDLAND"


class TestStatistics:
    """Test geographic statistics."""

    def test_region_statistics(self, db, create_test_region, create_test_zone, create_test_district):
        """Test region statistics calculation."""
        region = create_test_region(name="Oromia")
        zone1 = create_test_zone(region_id=region.id)
        zone2 = create_test_zone(region_id=region.id, code="Z2")

        create_test_district(zone_id=zone1.id, population_estimate=500000, climate_zone="MIDLAND")
        create_test_district(zone_id=zone2.id, code="D2", population_estimate=300000, climate_zone="HIGHLAND")

        service = GeographicService(db)
        stats = service.get_region_statistics(region.id)

        assert stats["region_name"] == "Oromia"
        assert stats["zone_count"] == 2
        assert stats["district_count"] == 2
        assert stats["total_population"] == 800000


class TestKebeleManagement:
    def test_create_and_list_kebele(self, db, create_test_district):
        district = create_test_district(name="Haramaya")
        service = GeographicService(db)

        kebele = service.create_kebele(
            district_id=district.id,
            name="Ganda One",
            code="G1",
            name_om="Gaandaa Tokko",
            population_estimate=12000,
        )

        assert kebele.id is not None
        assert kebele.district_id == district.id
        assert kebele.code == "G1"

        items, total = service.list_kebeles_by_district(district.id)
        assert total == 1
        assert items[0].name == "Ganda One"

    def test_duplicate_kebele_code_in_district(self, db, create_test_district):
        district = create_test_district(name="Fedis")
        service = GeographicService(db)
        service.create_kebele(district.id, "Ganda One", "G1")

        with pytest.raises(DuplicateRecordError):
            service.create_kebele(district.id, "Ganda Two", "G1")

    def test_bulk_create_kebeles(self, db, create_test_district):
        district = create_test_district(name="Haramaya")
        service = GeographicService(db)

        result = service.bulk_create_kebeles(
            district.id,
            [
                {"name": "Ganda One", "code": "G1", "name_om": "Gaandaa Tokko"},
                {"name": "Ganda Two", "code": "G2", "population_estimate": 9000},
            ],
        )

        assert result["successful"] == 2
        assert result["failed"] == 0

    def test_zone_statistics(self, db, create_test_zone, create_test_district):
        """Test zone statistics calculation."""
        zone = create_test_zone()
        create_test_district(zone_id=zone.id, population_estimate=500000)
        create_test_district(zone_id=zone.id, code="D2", population_estimate=300000)

        service = GeographicService(db)
        stats = service.get_zone_statistics(zone.id)

        assert stats["zone_name"] == zone.name
        assert stats["district_count"] == 2
        assert stats["total_population"] == 800000


class TestBoundary:
    """Test geographic boundary handling."""

    def test_set_district_boundary_success(self, db, create_test_district):
        """Test setting district boundary."""
        district = create_test_district()
        service = GeographicService(db)

        boundary_geojson = {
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
        }

        boundary = service.set_district_boundary(
            district_id=district.id,
            boundary_geojson=boundary_geojson,
            source="CSA",
            notes="Test boundary",
        )

        assert boundary.district_id == district.id
        assert boundary.source == "CSA"

    def test_get_district_boundary(self, db, create_test_district):
        """Test retrieving district boundary."""
        district = create_test_district()
        service = GeographicService(db)

        boundary_geojson = {"type": "FeatureCollection", "features": []}

        service.set_district_boundary(
            district_id=district.id,
            boundary_geojson=boundary_geojson,
        )

        retrieved = service.get_district_boundary(district.id)

        assert retrieved["type"] == "FeatureCollection"
