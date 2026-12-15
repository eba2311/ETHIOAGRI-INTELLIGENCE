"""
Geographic Data Management Service

Comprehensive geographic data handling for Ethiopian regional hierarchy:
Region → Zone → District with support for filtering, hierarchical queries,
and geographic metadata management.
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.geographic import Region, Zone, District, Kebele, GeographicBoundary, Organization
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
    OperationNotAllowedError,
)
from app.logging_config import get_logger
from app.config import settings

logger = get_logger(__name__)


class GeographicService:
    """
    Comprehensive geographic data service.

    Handles:
    - Region management (create, read, update, delete)
    - Zone management within regions
    - District management within zones (PRIMARY PREDICTION UNIT)
    - Hierarchical queries and filtering
    - Geographic boundary management
    - Regional statistics and aggregations
    """

    def __init__(self, db: Session):
        """
        Initialize geographic service.

        Args:
            db: Database session
        """
        self.db = db

    # ==================== REGION MANAGEMENT ====================

    def create_region(
        self,
        name: str,
        code: str,
        name_am: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        area_km2: Optional[float] = None,
        population_estimate: Optional[int] = None,
    ) -> Region:
        """
        Create a new region.

        Args:
            name: Region name in English
            code: Unique region code
            name_am: Region name in Amharic (optional)
            latitude: Region latitude coordinate
            longitude: Region longitude coordinate
            area_km2: Region area in square kilometers
            population_estimate: Estimated population

        Returns:
            Created Region object

        Raises:
            DuplicateRecordError: If region code already exists
            ValidationError: If validation fails
        """
        logger.info(f"Creating region: {name} ({code})")

        # Check for duplicate code
        existing = self.db.query(Region).filter(Region.code == code).first()
        if existing:
            logger.warning(f"Region creation failed: Duplicate code - {code}")
            raise DuplicateRecordError(f"Region with code {code} already exists")

        # Validate required fields
        if not name or not code:
            raise ValidationError("Region name and code are required")

        # Validate coordinates if provided
        if latitude is not None and not (-90 <= latitude <= 90):
            raise ValidationError("Invalid latitude: must be between -90 and 90")
        if longitude is not None and not (-180 <= longitude <= 180):
            raise ValidationError("Invalid longitude: must be between -180 and 180")

        region = Region(
            name=name.strip(),
            code=code.strip().upper(),
            name_am=name_am.strip() if name_am else None,
            latitude=latitude,
            longitude=longitude,
            area_km2=area_km2,
            population_estimate=population_estimate,
            is_active=True,
        )

        try:
            self.db.add(region)
            self.db.commit()
            self.db.refresh(region)
            logger.info(f"Region created: {name} (ID: {region.id})")
            return region
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating region: {str(e)}")
            raise ValidationError(f"Failed to create region: {str(e)}")

    def get_region_by_id(self, region_id: int) -> Region:
        """
        Get region by ID.

        Args:
            region_id: Region ID

        Returns:
            Region object

        Raises:
            ResourceNotFoundError: If region not found
        """
        region = self.db.query(Region).filter(Region.id == region_id).first()
        if not region:
            raise ResourceNotFoundError(f"Region with ID {region_id} not found")
        return region

    def get_region_by_code(self, code: str) -> Region:
        """
        Get region by code.

        Args:
            code: Region code

        Returns:
            Region object

        Raises:
            ResourceNotFoundError: If region not found
        """
        region = self.db.query(Region).filter(Region.code == code.upper()).first()
        if not region:
            raise ResourceNotFoundError(f"Region with code {code} not found")
        return region

    def list_regions(
        self,
        page: int = 1,
        page_size: int = 10,
        search: Optional[str] = None,
        is_active: Optional[bool] = True,
        sort_by: str = "name",
        sort_direction: str = "asc",
    ) -> Tuple[List[Region], int]:
        """
        List regions with optional filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            search: Search by name or code
            is_active: Filter by active status
            sort_by: Field to sort by
            sort_direction: Sort direction (asc/desc)

        Returns:
            Tuple of (list of regions, total count)

        Raises:
            ValidationError: If parameters are invalid
        """
        logger.debug(f"Listing regions: page={page}, search={search}")

        if page < 1:
            raise ValidationError("Page must be >= 1")
        if page_size < 5 or page_size > 100:
            raise ValidationError("Page size must be between 5 and 100")

        query = self.db.query(Region)

        # Apply search filter
        if search:
            search_term = f"%{search.lower()}%"
            query = query.filter(
                or_(
                    Region.name.ilike(search_term),
                    Region.code.ilike(search_term),
                )
            )

        # Apply active filter
        if is_active is not None:
            query = query.filter(Region.is_active == is_active)

        # Get total count
        total_count = query.count()

        # Apply sorting
        sort_column = getattr(Region, sort_by, Region.name)
        if sort_direction.lower() == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        # Apply pagination
        offset = (page - 1) * page_size
        regions = query.offset(offset).limit(page_size).all()

        return regions, total_count

    def update_region(
        self,
        region_id: int,
        name: Optional[str] = None,
        name_am: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        area_km2: Optional[float] = None,
        population_estimate: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Region:
        """
        Update region details.

        Args:
            region_id: Region ID
            name: Updated name
            name_am: Updated Amharic name
            latitude: Updated latitude
            longitude: Updated longitude
            area_km2: Updated area
            population_estimate: Updated population
            is_active: Updated active status

        Returns:
            Updated Region object

        Raises:
            ResourceNotFoundError: If region not found
            ValidationError: If validation fails
        """
        logger.info(f"Updating region: {region_id}")

        region = self.get_region_by_id(region_id)

        # Update fields
        if name is not None:
            region.name = name.strip()
        if name_am is not None:
            region.name_am = name_am.strip() if name_am else None
        if latitude is not None:
            if not (-90 <= latitude <= 90):
                raise ValidationError("Invalid latitude")
            region.latitude = latitude
        if longitude is not None:
            if not (-180 <= longitude <= 180):
                raise ValidationError("Invalid longitude")
            region.longitude = longitude
        if area_km2 is not None:
            if area_km2 < 0:
                raise ValidationError("Area cannot be negative")
            region.area_km2 = area_km2
        if population_estimate is not None:
            if population_estimate < 0:
                raise ValidationError("Population cannot be negative")
            region.population_estimate = population_estimate
        if is_active is not None:
            region.is_active = is_active

        region.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            self.db.refresh(region)
            logger.info(f"Region updated: {region_id}")
            return region
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating region: {str(e)}")
            raise ValidationError(f"Failed to update region: {str(e)}")

    # ==================== ZONE MANAGEMENT ====================

    def create_zone(
        self,
        region_id: int,
        name: str,
        code: str,
        name_am: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        area_km2: Optional[float] = None,
        population_estimate: Optional[int] = None,
    ) -> Zone:
        """
        Create a new zone within a region.

        Args:
            region_id: Parent region ID
            name: Zone name
            code: Unique zone code
            name_am: Amharic name
            latitude: Zone latitude
            longitude: Zone longitude
            area_km2: Zone area
            population_estimate: Zone population

        Returns:
            Created Zone object

        Raises:
            ResourceNotFoundError: If region not found
            ValidationError: If validation fails
        """
        logger.info(f"Creating zone: {name} in region {region_id}")

        # Verify region exists
        region = self.get_region_by_id(region_id)

        zone = Zone(
            region_id=region_id,
            name=name.strip(),
            code=code.strip().upper(),
            name_am=name_am.strip() if name_am else None,
            latitude=latitude,
            longitude=longitude,
            area_km2=area_km2,
            population_estimate=population_estimate,
            is_active=True,
        )

        try:
            self.db.add(zone)
            self.db.commit()
            self.db.refresh(zone)
            logger.info(f"Zone created: {name} (ID: {zone.id})")
            return zone
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating zone: {str(e)}")
            raise ValidationError(f"Failed to create zone: {str(e)}")

    def get_zone_by_id(self, zone_id: int) -> Zone:
        """Get zone by ID."""
        zone = self.db.query(Zone).filter(Zone.id == zone_id).first()
        if not zone:
            raise ResourceNotFoundError(f"Zone with ID {zone_id} not found")
        return zone

    def list_zones_by_region(
        self,
        region_id: int,
        page: int = 1,
        page_size: int = 10,
    ) -> Tuple[List[Zone], int]:
        """
        List zones within a region.

        Args:
            region_id: Region ID
            page: Page number
            page_size: Items per page

        Returns:
            Tuple of (zones, total count)
        """
        # Verify region exists
        self.get_region_by_id(region_id)

        query = self.db.query(Zone).filter(Zone.region_id == region_id)
        total_count = query.count()

        offset = (page - 1) * page_size
        zones = query.offset(offset).limit(page_size).all()

        return zones, total_count

    def update_zone(
        self,
        zone_id: int,
        name: Optional[str] = None,
        name_am: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        area_km2: Optional[float] = None,
        population_estimate: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Zone:
        """Update zone details."""
        logger.info(f"Updating zone: {zone_id}")

        zone = self.get_zone_by_id(zone_id)

        if name is not None:
            zone.name = name.strip()
        if name_am is not None:
            zone.name_am = name_am.strip() if name_am else None
        if latitude is not None:
            zone.latitude = latitude
        if longitude is not None:
            zone.longitude = longitude
        if area_km2 is not None:
            zone.area_km2 = area_km2
        if population_estimate is not None:
            zone.population_estimate = population_estimate
        if is_active is not None:
            zone.is_active = is_active

        zone.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            self.db.refresh(zone)
            logger.info(f"Zone updated: {zone_id}")
            return zone
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating zone: {str(e)}")
            raise ValidationError(f"Failed to update zone: {str(e)}")

    # ==================== DISTRICT MANAGEMENT ====================
    # (PRIMARY PREDICTION UNIT)

    def create_district(
        self,
        zone_id: int,
        name: str,
        code: str,
        name_am: Optional[str] = None,
        alternate_names: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        area_km2: Optional[float] = None,
        population_estimate: Optional[int] = None,
        elevation_meters: Optional[int] = None,
        climate_zone: Optional[str] = None,
        boundary_geojson: Optional[Dict[str, Any]] = None,
        created_by_id: Optional[int] = None,
    ) -> District:
        """
        Create a new district (woreda).

        Args:
            zone_id: Parent zone ID
            name: District name
            code: Unique district code
            name_am: Amharic name
            alternate_names: Comma-separated alternative names
            latitude: District latitude
            longitude: District longitude
            area_km2: District area
            population_estimate: Population estimate
            elevation_meters: Average elevation
            climate_zone: Climate classification (HIGHLAND, MIDLAND, LOWLAND)
            boundary_geojson: GeoJSON boundary
            created_by_id: User ID creating this district

        Returns:
            Created District object

        Raises:
            ResourceNotFoundError: If zone not found
            ValidationError: If validation fails
        """
        logger.info(f"Creating district: {name} in zone {zone_id}")

        # Verify zone exists
        zone = self.get_zone_by_id(zone_id)

        # Validate climate zone if provided
        valid_climate_zones = ["HIGHLAND", "MIDLAND", "LOWLAND"]
        if climate_zone and climate_zone.upper() not in valid_climate_zones:
            raise ValidationError(
                f"Invalid climate zone. Must be one of: {', '.join(valid_climate_zones)}"
            )

        district = District(
            zone_id=zone_id,
            name=name.strip(),
            code=code.strip().upper(),
            name_am=name_am.strip() if name_am else None,
            alternate_names=alternate_names,
            latitude=latitude,
            longitude=longitude,
            area_km2=area_km2,
            population_estimate=population_estimate,
            elevation_meters=elevation_meters,
            climate_zone=climate_zone.upper() if climate_zone else None,
            created_by=created_by_id,
            is_active=True,
        )

        # Set boundary if provided
        if boundary_geojson:
            district.set_boundary_geojson(boundary_geojson)

        try:
            self.db.add(district)
            self.db.commit()
            self.db.refresh(district)
            logger.info(f"District created: {name} (ID: {district.id})")
            return district
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating district: {str(e)}")
            raise ValidationError(f"Failed to create district: {str(e)}")

    def get_district_by_id(self, district_id: int) -> District:
        """Get district by ID."""
        district = self.db.query(District).filter(District.id == district_id).first()
        if not district:
            raise ResourceNotFoundError(f"District with ID {district_id} not found")
        return district

    def get_district_by_code(self, code: str) -> District:
        """Get district by code."""
        district = self.db.query(District).filter(District.code == code.upper()).first()
        if not district:
            raise ResourceNotFoundError(f"District with code {code} not found")
        return district

    def list_districts_by_zone(
        self,
        zone_id: int,
        page: int = 1,
        page_size: int = 10,
        search: Optional[str] = None,
        is_active: Optional[bool] = True,
    ) -> Tuple[List[District], int]:
        """
        List districts within a zone.

        Args:
            zone_id: Zone ID
            page: Page number
            page_size: Items per page
            search: Search by name or code
            is_active: Filter by active status

        Returns:
            Tuple of (districts, total count)
        """
        # Verify zone exists
        self.get_zone_by_id(zone_id)

        query = self.db.query(District).filter(District.zone_id == zone_id)

        if search:
            search_term = f"%{search.lower()}%"
            query = query.filter(
                or_(
                    District.name.ilike(search_term),
                    District.code.ilike(search_term),
                )
            )

        if is_active is not None:
            query = query.filter(District.is_active == is_active)

        total_count = query.count()

        offset = (page - 1) * page_size
        districts = query.offset(offset).limit(page_size).all()

        return districts, total_count

    def list_districts_by_region(
        self,
        region_id: int,
        page: int = 1,
        page_size: int = 10,
        is_active: Optional[bool] = True,
    ) -> Tuple[List[District], int]:
        """
        List all districts within a region (across all zones).

        Args:
            region_id: Region ID
            page: Page number
            page_size: Items per page
            is_active: Filter by active status

        Returns:
            Tuple of (districts, total count)
        """
        # Verify region exists
        self.get_region_by_id(region_id)

        query = (
            self.db.query(District)
            .join(Zone)
            .filter(Zone.region_id == region_id)
        )

        if is_active is not None:
            query = query.filter(District.is_active == is_active)

        total_count = query.count()

        offset = (page - 1) * page_size
        districts = query.offset(offset).limit(page_size).all()

        return districts, total_count

    def update_district(
        self,
        district_id: int,
        name: Optional[str] = None,
        name_am: Optional[str] = None,
        alternate_names: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        area_km2: Optional[float] = None,
        population_estimate: Optional[int] = None,
        elevation_meters: Optional[int] = None,
        climate_zone: Optional[str] = None,
        boundary_geojson: Optional[Dict[str, Any]] = None,
        is_active: Optional[bool] = None,
    ) -> District:
        """Update district details."""
        logger.info(f"Updating district: {district_id}")

        district = self.get_district_by_id(district_id)

        if name is not None:
            district.name = name.strip()
        if name_am is not None:
            district.name_am = name_am.strip() if name_am else None
        if alternate_names is not None:
            district.alternate_names = alternate_names
        if latitude is not None:
            district.latitude = latitude
        if longitude is not None:
            district.longitude = longitude
        if area_km2 is not None:
            district.area_km2 = area_km2
        if population_estimate is not None:
            district.population_estimate = population_estimate
        if elevation_meters is not None:
            district.elevation_meters = elevation_meters
        if climate_zone is not None:
            valid_zones = ["HIGHLAND", "MIDLAND", "LOWLAND"]
            if climate_zone.upper() not in valid_zones:
                raise ValidationError("Invalid climate zone")
            district.climate_zone = climate_zone.upper()
        if boundary_geojson is not None:
            district.set_boundary_geojson(boundary_geojson)
        if is_active is not None:
            district.is_active = is_active

        district.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            self.db.refresh(district)
            logger.info(f"District updated: {district_id}")
            return district
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating district: {str(e)}")
            raise ValidationError(f"Failed to update district: {str(e)}")

    def delete_district(self, district_id: int) -> None:
        """
        Delete district (soft delete - deactivate).

        Args:
            district_id: District ID

        Raises:
            ResourceNotFoundError: If district not found
        """
        logger.info(f"Deleting district: {district_id}")

        district = self.get_district_by_id(district_id)
        district.is_active = False
        district.updated_at = datetime.utcnow()

        try:
            self.db.commit()
            logger.info(f"District deleted: {district_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting district: {str(e)}")
            raise ValidationError(f"Failed to delete district: {str(e)}")

    # ==================== KEBELE / GANDA MANAGEMENT ====================

    def create_kebele(
        self,
        district_id: int,
        name: str,
        code: str,
        name_om: Optional[str] = None,
        name_am: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        area_km2: Optional[float] = None,
        population_estimate: Optional[int] = None,
    ) -> Kebele:
        district = self.db.query(District).filter(District.id == district_id).first()
        if not district:
            raise ResourceNotFoundError(f"District with ID {district_id} not found")

        normalized_code = code.strip().upper()
        if not name.strip() or not normalized_code:
            raise ValidationError("Kebele name and code are required")
        existing = self.db.query(Kebele).filter(
            Kebele.district_id == district_id,
            Kebele.code == normalized_code,
        ).first()
        if existing:
            raise DuplicateRecordError(
                f"Kebele with code {normalized_code} already exists in this district"
            )

        kebele = Kebele(
            district_id=district_id,
            name=name.strip(),
            code=normalized_code,
            name_om=name_om,
            name_am=name_am,
            latitude=latitude,
            longitude=longitude,
            area_km2=area_km2,
            population_estimate=population_estimate,
            is_active=True,
        )
        self.db.add(kebele)
        self.db.commit()
        self.db.refresh(kebele)
        return kebele

    def list_kebeles_by_district(
        self,
        district_id: int,
        page: int = 1,
        page_size: int = 10,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[Kebele], int]:
        district = self.db.query(District).filter(District.id == district_id).first()
        if not district:
            raise ResourceNotFoundError(f"District with ID {district_id} not found")

        query = self.db.query(Kebele).filter(Kebele.district_id == district_id)
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(Kebele.name.ilike(term), Kebele.code.ilike(term))
            )
        if is_active is not None:
            query = query.filter(Kebele.is_active == is_active)

        total = query.count()
        offset = (page - 1) * page_size
        items = query.order_by(Kebele.name.asc()).offset(offset).limit(page_size).all()
        return items, total

    def update_kebele(self, kebele_id: int, **updates) -> Kebele:
        kebele = self.db.query(Kebele).filter(Kebele.id == kebele_id).first()
        if not kebele:
            raise ResourceNotFoundError(f"Kebele with ID {kebele_id} not found")
        for field, value in updates.items():
            if value is not None and hasattr(kebele, field):
                setattr(kebele, field, value)
        kebele.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(kebele)
        return kebele

    def delete_kebele(self, kebele_id: int) -> None:
        kebele = self.db.query(Kebele).filter(Kebele.id == kebele_id).first()
        if not kebele:
            raise ResourceNotFoundError(f"Kebele with ID {kebele_id} not found")
        kebele.is_active = False
        kebele.updated_at = datetime.utcnow()
        self.db.commit()

    def bulk_create_kebeles(
        self,
        district_id: int,
        kebeles: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        imported = 0
        failed = 0
        errors = []
        for index, item in enumerate(kebeles):
            try:
                self.create_kebele(
                    district_id=district_id,
                    name=item["name"],
                    code=item["code"],
                    name_om=item.get("name_om"),
                    name_am=item.get("name_am"),
                    latitude=item.get("latitude"),
                    longitude=item.get("longitude"),
                    area_km2=item.get("area_km2"),
                    population_estimate=item.get("population_estimate"),
                )
                imported += 1
            except Exception as error:
                failed += 1
                errors.append({"index": index, "error": str(error)})
        return {
            "total_imported": len(kebeles),
            "successful": imported,
            "failed": failed,
            "errors": errors,
        }

    # ==================== HIERARCHICAL QUERIES ====================

    def get_full_hierarchy(self, region_id: int) -> Dict[str, Any]:
        """
        Get complete geographic hierarchy for a region.

        Args:
            region_id: Region ID

        Returns:
            Dictionary with region, zones, and districts

        Raises:
            ResourceNotFoundError: If region not found
        """
        logger.debug(f"Fetching full hierarchy for region: {region_id}")

        region = self.get_region_by_id(region_id)

        # Get all zones
        zones = self.db.query(Zone).filter(Zone.region_id == region_id).all()

        hierarchy = {
            "region": {
                "id": region.id,
                "name": region.name,
                "code": region.code,
                "zones": []
            }
        }

        # For each zone, get districts
        for zone in zones:
            zone_data = {
                "id": zone.id,
                "name": zone.name,
                "code": zone.code,
                "districts": []
            }

            districts = self.db.query(District).filter(
                District.zone_id == zone.id,
                District.is_active == True
            ).all()

            zone_data["districts"] = [
                {
                    "id": d.id,
                    "name": d.name,
                    "code": d.code,
                    "population": d.population_estimate,
                    "climate_zone": d.climate_zone,
                    "kebeles": [
                        {
                            "id": k.id,
                            "name": k.name,
                            "code": k.code,
                            "name_om": k.name_om,
                            "population": k.population_estimate,
                        }
                        for k in self.db.query(Kebele).filter(
                            Kebele.district_id == d.id,
                            Kebele.is_active == True,
                        ).order_by(Kebele.name.asc()).all()
                    ],
                }
                for d in districts
            ]

            hierarchy["region"]["zones"].append(zone_data)

        return hierarchy

    def get_active_districts(self) -> List[District]:
        """
        Get all active districts (prediction units).

        Returns:
            List of active District objects
        """
        logger.debug("Fetching all active districts")

        districts = (
            self.db.query(District)
            .filter(District.is_active == True)
            .order_by(District.name)
            .all()
        )

        return districts

    def get_districts_by_climate(self, climate_zone: str) -> List[District]:
        """
        Get districts by climate zone.

        Args:
            climate_zone: HIGHLAND, MIDLAND, or LOWLAND

        Returns:
            List of districts
        """
        logger.debug(f"Fetching districts by climate: {climate_zone}")

        valid_zones = ["HIGHLAND", "MIDLAND", "LOWLAND"]
        if climate_zone.upper() not in valid_zones:
            raise ValidationError(f"Invalid climate zone: {climate_zone}")

        districts = (
            self.db.query(District)
            .filter(
                District.climate_zone == climate_zone.upper(),
                District.is_active == True
            )
            .order_by(District.name)
            .all()
        )

        return districts

    # ==================== GEOGRAPHIC STATISTICS ====================

    def get_region_statistics(self, region_id: int) -> Dict[str, Any]:
        """
        Get statistics for a region.

        Args:
            region_id: Region ID

        Returns:
            Dictionary with region statistics

        Raises:
            ResourceNotFoundError: If region not found
        """
        logger.debug(f"Calculating statistics for region: {region_id}")

        region = self.get_region_by_id(region_id)

        # Get zones
        zones = self.db.query(Zone).filter(Zone.region_id == region_id).all()
        zone_count = len(zones)

        # Get districts
        districts = (
            self.db.query(District)
            .join(Zone)
            .filter(Zone.region_id == region_id, District.is_active == True)
            .all()
        )
        district_count = len(districts)

        # Aggregate statistics
        total_population = sum(
            d.population_estimate for d in districts 
            if d.population_estimate is not None
        ) or 0

        total_area = sum(
            d.area_km2 for d in districts 
            if d.area_km2 is not None
        ) or 0

        # Count by climate zone
        climate_counts = {}
        for d in districts:
            if d.climate_zone:
                climate_counts[d.climate_zone] = climate_counts.get(d.climate_zone, 0) + 1

        return {
            "region_id": region_id,
            "region_name": region.name,
            "zone_count": zone_count,
            "district_count": district_count,
            "total_population": total_population,
            "total_area_km2": total_area,
            "climate_distribution": climate_counts,
        }

    def get_zone_statistics(self, zone_id: int) -> Dict[str, Any]:
        """
        Get statistics for a zone.

        Args:
            zone_id: Zone ID

        Returns:
            Dictionary with zone statistics
        """
        logger.debug(f"Calculating statistics for zone: {zone_id}")

        zone = self.get_zone_by_id(zone_id)

        districts = (
            self.db.query(District)
            .filter(District.zone_id == zone_id, District.is_active == True)
            .all()
        )

        total_population = sum(
            d.population_estimate for d in districts 
            if d.population_estimate is not None
        ) or 0

        total_area = sum(
            d.area_km2 for d in districts 
            if d.area_km2 is not None
        ) or 0

        return {
            "zone_id": zone_id,
            "zone_name": zone.name,
            "region_name": zone.region.name if zone.region else None,
            "district_count": len(districts),
            "total_population": total_population,
            "total_area_km2": total_area,
        }

    # ==================== GEOGRAPHIC BOUNDARY MANAGEMENT ====================

    def set_district_boundary(
        self,
        district_id: int,
        boundary_geojson: Dict[str, Any],
        source: Optional[str] = None,
        notes: Optional[str] = None,
        created_by_id: Optional[int] = None,
    ) -> GeographicBoundary:
        """
        Set or update district boundary.

        Args:
            district_id: District ID
            boundary_geojson: GeoJSON boundary data
            source: Source of boundary data
            notes: Notes about the boundary
            created_by_id: User ID

        Returns:
            GeographicBoundary object

        Raises:
            ResourceNotFoundError: If district not found
        """
        logger.info(f"Setting boundary for district: {district_id}")

        district = self.get_district_by_id(district_id)

        # Create boundary version
        boundary = GeographicBoundary(
            district_id=district_id,
            version=1,
            boundary_geojson=str(boundary_geojson) if not isinstance(boundary_geojson, str) else boundary_geojson,
            source=source,
            notes=notes,
            created_by=created_by_id or 1,
        )

        try:
            self.db.add(boundary)
            self.db.commit()
            self.db.refresh(boundary)

            # Update district boundary
            district.set_boundary_geojson(boundary_geojson)
            self.db.commit()

            logger.info(f"Boundary set for district: {district_id}")
            return boundary
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error setting boundary: {str(e)}")
            raise ValidationError(f"Failed to set boundary: {str(e)}")

    def get_district_boundary(self, district_id: int) -> Dict[str, Any]:
        """
        Get district boundary as GeoJSON.

        Args:
            district_id: District ID

        Returns:
            GeoJSON boundary data

        Raises:
            ResourceNotFoundError: If district not found
        """
        district = self.get_district_by_id(district_id)
        return district.get_boundary_geojson()
