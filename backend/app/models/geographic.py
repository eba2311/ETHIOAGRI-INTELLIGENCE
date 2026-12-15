"""
Geographic Models

Represents Ethiopian geographic hierarchy: Region → Zone → District
"""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Float, Text, DateTime, func
from sqlalchemy.orm import relationship
from datetime import datetime
import json

from app.database.base import BaseModel


class Organization(BaseModel):
    """Organization/EABC model."""

    __tablename__ = "organization"

    # Basic information
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)

    # Contact information
    headquarters_location = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    users = relationship("User", back_populates="organization")

    def __repr__(self) -> str:
        """String representation."""
        return f"<Organization(id={self.id}, name={self.name})>"


class Region(BaseModel):
    """Ethiopia Regional State model."""

    __tablename__ = "region"

    # Basic information
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(10), unique=True, nullable=False)
    name_am = Column(String(255), nullable=True)  # Amharic name

    # Geographic information
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    area_km2 = Column(Float, nullable=True)

    # Administrative
    population_estimate = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    zones = relationship("Zone", back_populates="region", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<Region(id={self.id}, name={self.name}, code={self.code})>"


class Zone(BaseModel):
    """Ethiopia Zone model."""

    __tablename__ = "zone"

    # Basic information
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(10), nullable=False)
    name_am = Column(String(255), nullable=True)

    # Foreign keys
    region_id = Column(Integer, ForeignKey("region.id", ondelete="CASCADE"), nullable=False, index=True)

    # Geographic information
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    area_km2 = Column(Float, nullable=True)

    # Administrative
    population_estimate = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    region = relationship("Region", back_populates="zones")
    districts = relationship("District", back_populates="zone", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<Zone(id={self.id}, name={self.name}, zone_code={self.code})>"


class District(BaseModel):
    """Ethiopia Woreda/District model - PRIMARY PREDICTION UNIT."""

    __tablename__ = "district"

    # Basic information
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(10), nullable=False, index=True)
    name_am = Column(String(255), nullable=True)
    alternate_names = Column(String(500), nullable=True)  # Other names separated by commas

    # Geographic hierarchy
    zone_id = Column(Integer, ForeignKey("zone.id", ondelete="CASCADE"), nullable=False, index=True)

    # Geographic information
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    area_km2 = Column(Float, nullable=True)

    # Administrative information
    population_estimate = Column(Integer, nullable=True)
    elevation_meters = Column(Integer, nullable=True)
    climate_zone = Column(String(50), nullable=True)  # e.g., "HIGHLAND", "MIDLAND", "LOWLAND"

    # Boundary (GeoJSON)
    boundary_geojson = Column(Text, nullable=True)  # Stored as JSON text

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Metadata
    created_by = Column(Integer, ForeignKey("user.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("user.id"), nullable=True)

    # Relationships
    zone = relationship("Zone", back_populates="districts")
    kebeles = relationship("Kebele", back_populates="district", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<District(id={self.id}, name={self.name}, code={self.code})>"

    @property
    def region_name(self) -> str:
        """Get region name through zone."""
        if self.zone and self.zone.region:
            return self.zone.region.name
        return "Unknown"

    @property
    def zone_name(self) -> str:
        """Get zone name."""
        return self.zone.name if self.zone else "Unknown"

    def set_boundary_geojson(self, geojson_dict: dict):
        """
        Set boundary from GeoJSON dictionary.

        Args:
            geojson_dict: GeoJSON FeatureCollection or Feature
        """
        if isinstance(geojson_dict, dict):
            self.boundary_geojson = json.dumps(geojson_dict)
        else:
            self.boundary_geojson = geojson_dict

    def get_boundary_geojson(self) -> dict:
        """
        Get boundary as GeoJSON dictionary.

        Returns:
            dict: GeoJSON object or empty dict if not set
        """
        if self.boundary_geojson:
            try:
                return json.loads(self.boundary_geojson)
            except (json.JSONDecodeError, TypeError):
                return {}
        return {}


class Kebele(BaseModel):
    """Ethiopian Kebele/Ganda (the lowest local administrative unit)."""

    __tablename__ = "kebele"

    name = Column(String(255), nullable=False, index=True)
    code = Column(String(20), nullable=False, index=True)
    name_om = Column(String(255), nullable=True)
    name_am = Column(String(255), nullable=True)
    district_id = Column(
        Integer,
        ForeignKey("district.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    area_km2 = Column(Float, nullable=True)
    population_estimate = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    district = relationship("District", back_populates="kebeles")

    def __repr__(self) -> str:
        return f"<Kebele(id={self.id}, name={self.name}, code={self.code})>"


class GeographicBoundary(BaseModel):
    """
    Tracks historical geographic boundaries and changes.

    Useful for handling administrative boundary changes over time.
    """

    __tablename__ = "geographic_boundary"

    # Reference
    district_id = Column(Integer, ForeignKey("district.id", ondelete="CASCADE"), nullable=False)

    # Version information
    version = Column(Integer, default=1, nullable=False)
    effective_from = Column(DateTime, default=datetime.utcnow, nullable=False)
    effective_to = Column(DateTime, nullable=True)

    # Boundary data (GeoJSON)
    boundary_geojson = Column(Text, nullable=True)
    area_km2 = Column(Float, nullable=True)

    # Metadata
    source = Column(String(255), nullable=True)  # Source of boundary data
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("user.id"), nullable=False)

    def __repr__(self) -> str:
        """String representation."""
        return f"<GeographicBoundary(district_id={self.district_id}, version={self.version})>"
