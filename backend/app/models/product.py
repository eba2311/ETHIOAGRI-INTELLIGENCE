"""
Product and Category Models

Agricultural products that EABC manages.
"""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Float, Text, Table
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel

# Association table for product-season mapping
product_seasons = Table(
    "product_seasons",
    BaseModel.metadata,
    Column("product_id", Integer, ForeignKey("product.id", ondelete="CASCADE")),
    Column("season_id", Integer, ForeignKey("season.id", ondelete="CASCADE")),
)


class ProductCategory(BaseModel):
    """Product category model."""

    __tablename__ = "product_category"

    # Basic information
    name = Column(String(100), nullable=False, unique=True)
    code = Column(String(20), unique=True, nullable=True)
    description = Column(Text, nullable=True)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    products = relationship("Product", back_populates="category")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ProductCategory(id={self.id}, name={self.name})>"


# Backward-compatible name used by older analytics and reporting modules.
Category = ProductCategory


class UnitOfMeasure(BaseModel):
    """Units of measurement model."""

    __tablename__ = "unit_of_measure"

    # Basic information
    name = Column(String(100), nullable=False, unique=True)
    abbreviation = Column(String(10), nullable=False, unique=True)
    description = Column(Text, nullable=True)

    # Conversion
    to_base_unit_factor = Column(Float, default=1.0, nullable=False)
    base_unit = Column(String(20), nullable=True)  # e.g., "KILOGRAM" for base unit

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    products = relationship("Product", back_populates="unit_of_measure")

    def __repr__(self) -> str:
        """String representation."""
        return f"<UnitOfMeasure(id={self.id}, abbreviation={self.abbreviation})>"


class Product(BaseModel):
    """Agricultural product model."""

    __tablename__ = "product"

    # Basic information
    name = Column(String(255), nullable=False)
    code = Column(String(20), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)

    # Classification
    category_id = Column(Integer, ForeignKey("product_category.id"), nullable=False)
    unit_of_measure_id = Column(Integer, ForeignKey("unit_of_measure.id"), nullable=False)

    # Product specifications
    standard_quality_specs = Column(Text, nullable=True)  # JSON specs
    packaging_size = Column(Float, nullable=True)
    minimum_order_quantity = Column(Float, nullable=True)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    category = relationship("ProductCategory", back_populates="products")
    unit_of_measure = relationship("UnitOfMeasure", back_populates="products")
    seasons = relationship(
        "Season",
        secondary=product_seasons,
        backref="products",
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<Product(id={self.id}, code={self.code}, name={self.name})>"


class ProductSeasonRule(BaseModel):
    """
    Product-specific rules for each season.

    Allows different availability and constraints per season.
    """

    __tablename__ = "product_season_rule"

    # References
    product_id = Column(Integer, ForeignKey("product.id", ondelete="CASCADE"), nullable=False, index=True)
    season_id = Column(Integer, ForeignKey("season.id", ondelete="CASCADE"), nullable=False, index=True)

    # Availability
    is_available = Column(Boolean, default=True, nullable=False)

    # Quantity constraints
    minimum_purchase_quantity = Column(Float, nullable=True)
    maximum_purchase_quantity = Column(Float, nullable=True)
    expected_average_purchase = Column(Float, nullable=True)

    # Pricing and costs
    estimated_unit_cost = Column(Float, nullable=True)
    estimated_total_budget = Column(Float, nullable=True)

    # Notes
    notes = Column(Text, nullable=True)

    # Relationships
    product = relationship("Product", backref="season_rules")
    season = relationship("Season", backref="product_rules")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ProductSeasonRule(product_id={self.product_id}, season_id={self.season_id})>"
