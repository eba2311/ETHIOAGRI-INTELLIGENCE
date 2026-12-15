"""
Product and Category Schemas

Pydantic schemas for product catalog API endpoints.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
from enum import Enum
from datetime import datetime


# ===== Enums =====

class ProductStatusEnum(str, Enum):
    """Product status enumeration."""

    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class AvailabilityStatusEnum(str, Enum):
    """Product availability status enumeration."""

    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"


class SortDirectionEnum(str, Enum):
    """Sort direction enumeration."""

    ASC = "ASC"
    DESC = "DESC"


# ===== Product Category Schemas =====

class ProductCategoryCreateRequest(BaseModel):
    """Request schema for creating a product category."""

    name: str = Field(..., max_length=100, description="Category name")
    code: str = Field(..., max_length=20, description="Unique category code")
    description: Optional[str] = Field(None, max_length=500, description="Category description")
    is_active: Optional[bool] = Field(True, description="Category status")

    @validator("name", "code")
    def strip_whitespace(cls, v):
        """Strip whitespace from string fields."""
        return v.strip() if v else v


class ProductCategoryUpdateRequest(BaseModel):
    """Request schema for updating a product category."""

    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Category name")
    code: Optional[str] = Field(None, min_length=1, max_length=20, description="Unique category code")
    description: Optional[str] = Field(None, max_length=500, description="Category description")
    is_active: Optional[bool] = Field(None, description="Category status")

    @validator("name", "code")
    def strip_whitespace(cls, v):
        """Strip whitespace from string fields."""
        if v is None:
            return v
        return v.strip() if v else v


class ProductCategoryResponse(BaseModel):
    """Response schema for a product category."""

    id: int = Field(..., description="Category ID")
    name: str = Field(..., description="Category name")
    code: str = Field(..., description="Unique category code")
    description: Optional[str] = Field(None, description="Category description")
    is_active: bool = Field(..., description="Category status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class ProductCategoryListResponse(BaseModel):
    """Response schema for listing product categories."""

    items: List[ProductCategoryResponse] = Field(..., description="Categories")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


# ===== Unit of Measure Schemas =====

class UnitOfMeasureCreateRequest(BaseModel):
    """Request schema for creating a unit of measure."""

    name: str = Field(..., min_length=1, max_length=100, description="Unit name")
    abbreviation: str = Field(..., min_length=1, max_length=10, description="Unit abbreviation")
    description: Optional[str] = Field(None, max_length=500, description="Unit description")
    to_base_unit_factor: Optional[float] = Field(1.0, description="Conversion factor to base unit")
    base_unit: Optional[str] = Field(None, max_length=20, description="Base unit name")
    is_active: Optional[bool] = Field(True, description="Unit status")

    @validator("name", "abbreviation")
    def strip_whitespace(cls, v):
        """Strip whitespace from string fields."""
        return v.strip() if v else v


class UnitOfMeasureUpdateRequest(BaseModel):
    """Request schema for updating a unit of measure."""

    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Unit name")
    abbreviation: Optional[str] = Field(None, min_length=1, max_length=10, description="Unit abbreviation")
    description: Optional[str] = Field(None, max_length=500, description="Unit description")
    to_base_unit_factor: Optional[float] = Field(None, description="Conversion factor to base unit")
    base_unit: Optional[str] = Field(None, max_length=20, description="Base unit name")
    is_active: Optional[bool] = Field(None, description="Unit status")

    @validator("name", "abbreviation")
    def strip_whitespace(cls, v):
        """Strip whitespace from string fields."""
        if v is None:
            return v
        return v.strip() if v else v


class UnitOfMeasureResponse(BaseModel):
    """Response schema for a unit of measure."""

    id: int = Field(..., description="Unit ID")
    name: str = Field(..., description="Unit name")
    abbreviation: str = Field(..., description="Unit abbreviation")
    description: Optional[str] = Field(None, description="Unit description")
    to_base_unit_factor: float = Field(..., description="Conversion factor")
    base_unit: Optional[str] = Field(None, description="Base unit name")
    is_active: bool = Field(..., description="Unit status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class UnitOfMeasureListResponse(BaseModel):
    """Response schema for listing units of measure."""

    items: List[UnitOfMeasureResponse] = Field(..., description="Units")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


# ===== Product Schemas =====

class ProductCreateRequest(BaseModel):
    """Request schema for creating a product."""

    name: str = Field(..., max_length=255, description="Product name")
    code: str = Field(..., max_length=20, description="Unique product code")
    description: Optional[str] = Field(None, max_length=1000, description="Product description")
    category_id: int = Field(..., description="Product category ID")
    unit_of_measure_id: int = Field(..., description="Unit of measure ID")
    standard_quality_specs: Optional[str] = Field(None, description="Quality specifications (JSON)")
    packaging_size: Optional[float] = Field(None, description="Packaging size")
    minimum_order_quantity: Optional[float] = Field(None, description="Minimum order quantity")
    is_active: Optional[bool] = Field(True, description="Product status")

    @validator("name", "code")
    def strip_whitespace(cls, v):
        """Strip whitespace from string fields."""
        return v.strip() if v else v

    @validator("packaging_size", "minimum_order_quantity")
    def validate_positive(cls, v):
        """Validate positive numbers."""
        if v is not None and v < 0:
            raise ValueError("Value must be positive")
        return v


class ProductUpdateRequest(BaseModel):
    """Request schema for updating a product."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Product name")
    code: Optional[str] = Field(None, min_length=1, max_length=20, description="Unique product code")
    description: Optional[str] = Field(None, max_length=1000, description="Product description")
    category_id: Optional[int] = Field(None, description="Product category ID")
    unit_of_measure_id: Optional[int] = Field(None, description="Unit of measure ID")
    standard_quality_specs: Optional[str] = Field(None, description="Quality specifications (JSON)")
    packaging_size: Optional[float] = Field(None, description="Packaging size")
    minimum_order_quantity: Optional[float] = Field(None, description="Minimum order quantity")
    is_active: Optional[bool] = Field(None, description="Product status")

    @validator("name", "code")
    def strip_whitespace(cls, v):
        """Strip whitespace from string fields."""
        if v is None:
            return v
        return v.strip() if v else v

    @validator("packaging_size", "minimum_order_quantity")
    def validate_positive(cls, v):
        """Validate positive numbers."""
        if v is not None and v < 0:
            raise ValueError("Value must be positive")
        return v


class ProductResponse(BaseModel):
    """Response schema for a product."""

    id: int = Field(..., description="Product ID")
    name: str = Field(..., description="Product name")
    code: str = Field(..., description="Product code")
    description: Optional[str] = Field(None, description="Product description")
    category_id: int = Field(..., description="Category ID")
    unit_of_measure_id: int = Field(..., description="Unit of measure ID")
    standard_quality_specs: Optional[str] = Field(None, description="Quality specifications")
    packaging_size: Optional[float] = Field(None, description="Packaging size")
    minimum_order_quantity: Optional[float] = Field(None, description="Minimum order quantity")
    is_active: bool = Field(..., description="Product status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class ProductDetailResponse(BaseModel):
    """Detailed response schema for a product with relationships."""

    id: int = Field(..., description="Product ID")
    name: str = Field(..., description="Product name")
    code: str = Field(..., description="Product code")
    description: Optional[str] = Field(None, description="Product description")
    category: ProductCategoryResponse = Field(..., description="Product category")
    unit_of_measure: UnitOfMeasureResponse = Field(..., description="Unit of measure")
    standard_quality_specs: Optional[str] = Field(None, description="Quality specifications")
    packaging_size: Optional[float] = Field(None, description="Packaging size")
    minimum_order_quantity: Optional[float] = Field(None, description="Minimum order quantity")
    is_active: bool = Field(..., description="Product status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class ProductListResponse(BaseModel):
    """Response schema for listing products."""

    items: List[ProductResponse] = Field(..., description="Products")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


class ProductSearchRequest(BaseModel):
    """Request schema for searching products."""

    search_term: str = Field(..., description="Search term")
    skip: int = Field(0, ge=0, description="Records to skip")
    limit: int = Field(20, ge=1, le=100, description="Records to return")


# ===== Product-Season Rule Schemas =====

class ProductSeasonRuleCreateRequest(BaseModel):
    """Request schema for creating a product-season rule."""

    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    is_available: Optional[bool] = Field(True, description="Availability status")
    minimum_purchase_quantity: Optional[float] = Field(None, description="Minimum purchase quantity")
    maximum_purchase_quantity: Optional[float] = Field(None, description="Maximum purchase quantity")
    expected_average_purchase: Optional[float] = Field(None, description="Expected average purchase")
    estimated_unit_cost: Optional[float] = Field(None, description="Estimated unit cost")
    estimated_total_budget: Optional[float] = Field(None, description="Estimated total budget")
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")

    @validator("minimum_purchase_quantity", "maximum_purchase_quantity", "expected_average_purchase")
    def validate_positive(cls, v):
        """Validate positive numbers."""
        if v is not None and v < 0:
            raise ValueError("Value must be positive")
        return v


class ProductSeasonRuleUpdateRequest(BaseModel):
    """Request schema for updating a product-season rule."""

    is_available: Optional[bool] = Field(None, description="Availability status")
    minimum_purchase_quantity: Optional[float] = Field(None, description="Minimum purchase quantity")
    maximum_purchase_quantity: Optional[float] = Field(None, description="Maximum purchase quantity")
    expected_average_purchase: Optional[float] = Field(None, description="Expected average purchase")
    estimated_unit_cost: Optional[float] = Field(None, description="Estimated unit cost")
    estimated_total_budget: Optional[float] = Field(None, description="Estimated total budget")
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")

    @validator("minimum_purchase_quantity", "maximum_purchase_quantity", "expected_average_purchase")
    def validate_positive(cls, v):
        """Validate positive numbers."""
        if v is not None and v < 0:
            raise ValueError("Value must be positive")
        return v


class ProductSeasonRuleResponse(BaseModel):
    """Response schema for a product-season rule."""

    id: int = Field(..., description="Rule ID")
    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    is_available: bool = Field(..., description="Availability status")
    minimum_purchase_quantity: Optional[float] = Field(None, description="Minimum purchase quantity")
    maximum_purchase_quantity: Optional[float] = Field(None, description="Maximum purchase quantity")
    expected_average_purchase: Optional[float] = Field(None, description="Expected average purchase")
    estimated_unit_cost: Optional[float] = Field(None, description="Estimated unit cost")
    estimated_total_budget: Optional[float] = Field(None, description="Estimated total budget")
    notes: Optional[str] = Field(None, description="Notes")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class ProductSeasonRuleListResponse(BaseModel):
    """Response schema for listing product-season rules."""

    items: List[ProductSeasonRuleResponse] = Field(..., description="Rules")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


class ProductAvailabilityResponse(BaseModel):
    """Response schema for product availability check."""

    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    is_available: bool = Field(..., description="Availability status")
    status: AvailabilityStatusEnum = Field(..., description="Availability status enum")


class BudgetCalculationResponse(BaseModel):
    """Response schema for budget calculation."""

    product_id: int = Field(..., description="Product ID")
    season_id: int = Field(..., description="Season ID")
    quantity: float = Field(..., description="Quantity")
    unit_cost: float = Field(..., description="Unit cost")
    calculated_total: float = Field(..., description="Calculated total (qty × unit_cost)")
    estimated_total_budget: float = Field(..., description="Estimated total budget")


class QuantityValidationResponse(BaseModel):
    """Response schema for quantity validation."""

    is_valid: bool = Field(..., description="Validation result")
    quantity: float = Field(..., description="Quantity being validated")
    messages: List[str] = Field(..., description="Validation messages")


class BulkProductImportRequest(BaseModel):
    """Request schema for bulk product import."""

    products: List[ProductCreateRequest] = Field(..., description="Products to import")


class BulkImportResponse(BaseModel):
    """Response schema for bulk import operation."""

    total_requested: int = Field(..., description="Total items requested")
    successful: int = Field(..., description="Successfully imported")
    failed: int = Field(..., description="Failed to import")
    errors: List[Dict] = Field(default_factory=list, description="Detailed errors")

    class Config:
        """Pydantic configuration."""

        from_attributes = True
