"""
Product and Category Routes

API endpoints for managing products, categories, units, and product-season rules.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth import verify_token
from app.models import User

from app.services.product_service import (
    ProductCategoryService,
    UnitOfMeasureService,
    ProductService,
    ProductSeasonRuleService,
)
from app.schemas.product_schema import (
    ProductCategoryCreateRequest,
    ProductCategoryUpdateRequest,
    ProductCategoryResponse,
    ProductCategoryListResponse,
    UnitOfMeasureCreateRequest,
    UnitOfMeasureUpdateRequest,
    UnitOfMeasureResponse,
    UnitOfMeasureListResponse,
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductResponse,
    ProductDetailResponse,
    ProductListResponse,
    ProductSearchRequest,
    ProductSeasonRuleCreateRequest,
    ProductSeasonRuleUpdateRequest,
    ProductSeasonRuleResponse,
    ProductSeasonRuleListResponse,
    ProductAvailabilityResponse,
    BudgetCalculationResponse,
    QuantityValidationResponse,
    AvailabilityStatusEnum,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/products", tags=["products"])


# ===== Product Category Endpoints =====


@router.post(
    "/categories/",
    response_model=ProductCategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Product Category",
    description="Create a new product category",
)
def create_category(
    request: ProductCategoryCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Create a new product category.

    **Parameters:**
    - **name**: Category name (required)
    - **code**: Unique category code (required)
    - **description**: Category description (optional)
    - **is_active**: Active status (default: true)

    **Example Request:**
    ```json
    {
        "name": "Cereals",
        "code": "CERE",
        "description": "Cereal crops and grains",
        "is_active": true
    }
    ```

    **Returns:** Created category with ID and timestamp
    """
    try:
        category = ProductCategoryService.create_category(db, current_user.id, request)
        return category
    except (ValidationError, DuplicateRecordError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating category: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating category",
        )


@router.get(
    "/categories/{category_id}/",
    response_model=ProductCategoryResponse,
    summary="Get Product Category",
    description="Retrieve a product category by ID",
)
def get_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get product category details.

    **Returns:** Category information
    """
    try:
        category = ProductCategoryService.get_category(db, category_id)
        return category
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving category: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving category",
        )


@router.put(
    "/categories/{category_id}/",
    response_model=ProductCategoryResponse,
    summary="Update Product Category",
    description="Update a product category",
)
def update_category(
    category_id: int,
    request: ProductCategoryUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Update product category.

    **Returns:** Updated category information
    """
    try:
        category = ProductCategoryService.update_category(db, category_id, current_user.id, request)
        return category
    except (ValidationError, DuplicateRecordError, ResourceNotFoundError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST if not isinstance(e, ResourceNotFoundError) else status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error updating category: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating category",
        )


@router.delete(
    "/categories/{category_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Product Category",
    description="Soft delete a product category",
)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Delete (soft delete) product category.

    **Note:** Returns 204 No Content on success
    """
    try:
        ProductCategoryService.delete_category(db, category_id)
    except (ResourceNotFoundError, ValidationError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND if isinstance(e, ResourceNotFoundError) else status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error deleting category: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting category",
        )


@router.get(
    "/categories/",
    response_model=ProductCategoryListResponse,
    summary="List Product Categories",
    description="List product categories with pagination",
)
def list_categories(
    skip: int = 0,
    limit: int = 20,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    List product categories with optional filtering.

    **Query Parameters:**
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Number of records to return (default: 20, max: 100)
    - **is_active**: Filter by active status (optional)

    **Returns:** Paginated list of categories
    """
    if limit > 100:
        limit = 100
    try:
        categories, total = ProductCategoryService.list_categories(
            db, skip=skip, limit=limit, is_active=is_active
        )
        return ProductCategoryListResponse(
            items=categories,
            total=total,
            skip=skip,
            limit=limit,
        )
    except Exception as e:
        logger.error(f"Error listing categories: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing categories",
        )


# ===== Unit of Measure Endpoints =====


@router.post(
    "/units/",
    response_model=UnitOfMeasureResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Unit of Measure",
    description="Create a new unit of measurement",
)
def create_unit(
    request: UnitOfMeasureCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Create a new unit of measurement.

    **Example Request:**
    ```json
    {
        "name": "Kilogram",
        "abbreviation": "KG",
        "description": "Weight measurement",
        "to_base_unit_factor": 1.0,
        "base_unit": "KILOGRAM",
        "is_active": true
    }
    ```

    **Returns:** Created unit with ID and timestamp
    """
    try:
        unit = UnitOfMeasureService.create_unit(db, current_user.id, request)
        return unit
    except (ValidationError, DuplicateRecordError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating unit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating unit",
        )


@router.get(
    "/units/{unit_id}/",
    response_model=UnitOfMeasureResponse,
    summary="Get Unit of Measure",
    description="Retrieve a unit of measurement by ID",
)
def get_unit(
    unit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get unit of measure details.

    **Returns:** Unit information
    """
    try:
        unit = UnitOfMeasureService.get_unit(db, unit_id)
        return unit
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving unit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving unit",
        )


@router.put(
    "/units/{unit_id}/",
    response_model=UnitOfMeasureResponse,
    summary="Update Unit of Measure",
    description="Update a unit of measurement",
)
def update_unit(
    unit_id: int,
    request: UnitOfMeasureUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Update unit of measure.

    **Returns:** Updated unit information
    """
    try:
        unit = UnitOfMeasureService.update_unit(db, unit_id, current_user.id, request)
        return unit
    except (ValidationError, DuplicateRecordError, ResourceNotFoundError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST if not isinstance(e, ResourceNotFoundError) else status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error updating unit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating unit",
        )


@router.delete(
    "/units/{unit_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Unit of Measure",
    description="Soft delete a unit of measurement",
)
def delete_unit(
    unit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Delete (soft delete) unit of measure.

    **Note:** Returns 204 No Content on success
    """
    try:
        UnitOfMeasureService.delete_unit(db, unit_id)
    except (ResourceNotFoundError, ValidationError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND if isinstance(e, ResourceNotFoundError) else status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error deleting unit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting unit",
        )


@router.get(
    "/units/",
    response_model=UnitOfMeasureListResponse,
    summary="List Units of Measure",
    description="List units of measurement with pagination",
)
def list_units(
    skip: int = 0,
    limit: int = 20,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    List units of measure with optional filtering.

    **Query Parameters:**
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Number of records to return (default: 20, max: 100)
    - **is_active**: Filter by active status (optional)

    **Returns:** Paginated list of units
    """
    if limit > 100:
        limit = 100
    try:
        units, total = UnitOfMeasureService.list_units(
            db, skip=skip, limit=limit, is_active=is_active
        )
        return UnitOfMeasureListResponse(
            items=units,
            total=total,
            skip=skip,
            limit=limit,
        )
    except Exception as e:
        logger.error(f"Error listing units: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing units",
        )


# ===== Product Endpoints =====


@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Product",
    description="Create a new product",
)
def create_product(
    request: ProductCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Create a new product.

    **Example Request:**
    ```json
    {
        "name": "Wheat",
        "code": "WHT001",
        "description": "High quality wheat grain",
        "category_id": 1,
        "unit_of_measure_id": 1,
        "packaging_size": 50.0,
        "minimum_order_quantity": 100.0,
        "is_active": true
    }
    ```

    **Returns:** Created product with ID and timestamp
    """
    try:
        product = ProductService.create_product(db, current_user.id, request)
        return product
    except (ValidationError, DuplicateRecordError, ResourceNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating product: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating product",
        )


@router.get(
    "/{product_id}/",
    response_model=ProductResponse,
    summary="Get Product",
    description="Retrieve a product by ID",
)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get product details.

    **Returns:** Product information
    """
    try:
        product = ProductService.get_product(db, product_id)
        return product
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving product: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving product",
        )


@router.put(
    "/{product_id}/",
    response_model=ProductResponse,
    summary="Update Product",
    description="Update a product",
)
def update_product(
    product_id: int,
    request: ProductUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Update product.

    **Returns:** Updated product information
    """
    try:
        product = ProductService.update_product(db, product_id, current_user.id, request)
        return product
    except (ValidationError, DuplicateRecordError, ResourceNotFoundError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST if not isinstance(e, ResourceNotFoundError) else status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error updating product: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating product",
        )


@router.delete(
    "/{product_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Product",
    description="Soft delete a product",
)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Delete (soft delete) product.

    **Note:** Returns 204 No Content on success
    """
    try:
        ProductService.delete_product(db, product_id)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting product: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting product",
        )


@router.get(
    "/",
    response_model=ProductListResponse,
    summary="List Products",
    description="List products with pagination and filtering",
)
def list_products(
    skip: int = 0,
    limit: int = 20,
    category_id: Optional[int] = None,
    unit_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    List products with optional filtering.

    **Query Parameters:**
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Number of records to return (default: 20, max: 100)
    - **category_id**: Filter by category ID (optional)
    - **unit_id**: Filter by unit ID (optional)
    - **is_active**: Filter by active status (optional)

    **Returns:** Paginated list of products
    """
    if limit > 100:
        limit = 100
    try:
        products, total = ProductService.list_products(
            db,
            skip=skip,
            limit=limit,
            category_id=category_id,
            unit_id=unit_id,
            is_active=is_active,
        )
        return ProductListResponse(
            items=products,
            total=total,
            skip=skip,
            limit=limit,
        )
    except Exception as e:
        logger.error(f"Error listing products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing products",
        )


@router.post(
    "/search/",
    response_model=ProductListResponse,
    summary="Search Products",
    description="Search products by name or code",
)
def search_products(
    request: ProductSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Search products by name or code.

    **Example Request:**
    ```json
    {
        "search_term": "wheat",
        "skip": 0,
        "limit": 20
    }
    ```

    **Returns:** Paginated list of matching products
    """
    try:
        products, total = ProductService.search_products(
            db,
            search_term=request.search_term,
            skip=request.skip,
            limit=request.limit,
        )
        return ProductListResponse(
            items=products,
            total=total,
            skip=request.skip,
            limit=request.limit,
        )
    except Exception as e:
        logger.error(f"Error searching products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error searching products",
        )


@router.get(
    "/category/{category_id}/",
    response_model=ProductListResponse,
    summary="Get Products by Category",
    description="Get all products in a specific category",
)
def get_products_by_category(
    category_id: int,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get products for a specific category.

    **Returns:** Paginated list of products in category
    """
    if limit > 100:
        limit = 100
    try:
        products, total = ProductService.get_products_by_category(
            db, category_id=category_id, skip=skip, limit=limit
        )
        return ProductListResponse(
            items=products,
            total=total,
            skip=skip,
            limit=limit,
        )
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving category products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving category products",
        )


@router.get(
    "/season/{season_id}/",
    response_model=ProductListResponse,
    summary="Get Products for Season",
    description="Get products available for a specific season",
)
def get_products_for_season(
    season_id: int,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get products available for a specific season.

    **Returns:** Paginated list of products for season
    """
    if limit > 100:
        limit = 100
    try:
        products, total = ProductService.get_products_for_season(
            db, season_id=season_id, skip=skip, limit=limit
        )
        return ProductListResponse(
            items=products,
            total=total,
            skip=skip,
            limit=limit,
        )
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving season products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving season products",
        )


# ===== Product-Season Rule Endpoints =====


@router.post(
    "/{product_id}/seasons/{season_id}/",
    response_model=ProductSeasonRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Product-Season Rule",
    description="Create a rule for product availability in a season",
)
def create_product_season_rule(
    product_id: int,
    season_id: int,
    request: ProductSeasonRuleCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Create a product-season rule.

    **Example Request:**
    ```json
    {
        "product_id": 1,
        "season_id": 1,
        "is_available": true,
        "minimum_purchase_quantity": 100.0,
        "maximum_purchase_quantity": 1000.0,
        "expected_average_purchase": 500.0,
        "estimated_unit_cost": 2.5,
        "estimated_total_budget": 1250.0,
        "notes": "Available during main season"
    }
    ```

    **Returns:** Created rule with ID and timestamp
    """
    # Override product_id and season_id from URL
    request.product_id = product_id
    request.season_id = season_id

    try:
        rule = ProductSeasonRuleService.create_rule(db, current_user.id, request)
        return rule
    except (ValidationError, DuplicateRecordError, ResourceNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating rule",
        )


@router.get(
    "/{product_id}/seasons/{season_id}/",
    response_model=ProductSeasonRuleResponse,
    summary="Get Product-Season Rule",
    description="Get the rule for a product in a specific season",
)
def get_product_season_rule(
    product_id: int,
    season_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get product-season rule.

    **Returns:** Rule information
    """
    try:
        rule = ProductSeasonRuleService.get_rule_by_product_season(
            db, product_id=product_id, season_id=season_id
        )
        return rule
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving rule",
        )


@router.put(
    "/{product_id}/seasons/{season_id}/",
    response_model=ProductSeasonRuleResponse,
    summary="Update Product-Season Rule",
    description="Update a product-season rule",
)
def update_product_season_rule(
    product_id: int,
    season_id: int,
    request: ProductSeasonRuleUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Update product-season rule.

    **Returns:** Updated rule information
    """
    try:
        rule = ProductSeasonRuleService.get_rule_by_product_season(
            db, product_id=product_id, season_id=season_id
        )
        rule = ProductSeasonRuleService.update_rule(db, rule.id, current_user.id, request)
        return rule
    except (ValidationError, ResourceNotFoundError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND if isinstance(e, ResourceNotFoundError) else status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error updating rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating rule",
        )


@router.delete(
    "/{product_id}/seasons/{season_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Product-Season Rule",
    description="Soft delete a product-season rule",
)
def delete_product_season_rule(
    product_id: int,
    season_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Delete (soft delete) product-season rule.

    **Note:** Returns 204 No Content on success
    """
    try:
        rule = ProductSeasonRuleService.get_rule_by_product_season(
            db, product_id=product_id, season_id=season_id
        )
        ProductSeasonRuleService.delete_rule(db, rule.id)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting rule",
        )


@router.get(
    "/{product_id}/seasons/",
    response_model=ProductSeasonRuleListResponse,
    summary="List Product Season Rules",
    description="List all season rules for a product",
)
def list_product_season_rules(
    product_id: int,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    List all season rules for a product.

    **Returns:** Paginated list of rules for product
    """
    if limit > 100:
        limit = 100
    try:
        rules, total = ProductSeasonRuleService.list_rules(
            db, product_id=product_id, skip=skip, limit=limit
        )
        return ProductSeasonRuleListResponse(
            items=rules,
            total=total,
            skip=skip,
            limit=limit,
        )
    except Exception as e:
        logger.error(f"Error listing rules: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing rules",
        )


@router.get(
    "/{product_id}/availability/{season_id}/",
    response_model=ProductAvailabilityResponse,
    summary="Check Product Availability",
    description="Check if a product is available in a season",
)
def check_product_availability(
    product_id: int,
    season_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Check product availability for a season.

    **Returns:** Availability status
    """
    try:
        is_available = ProductSeasonRuleService.check_product_availability(
            db, product_id=product_id, season_id=season_id
        )
        return ProductAvailabilityResponse(
            product_id=product_id,
            season_id=season_id,
            is_available=is_available,
            status=AvailabilityStatusEnum.AVAILABLE if is_available else AvailabilityStatusEnum.UNAVAILABLE,
        )
    except Exception as e:
        logger.error(f"Error checking availability: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error checking availability",
        )


@router.post(
    "/{product_id}/validate-quantity/{season_id}/",
    response_model=QuantityValidationResponse,
    summary="Validate Purchase Quantity",
    description="Validate purchase quantity against season rules",
)
def validate_purchase_quantity(
    product_id: int,
    season_id: int,
    quantity: float,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Validate purchase quantity against seasonal constraints.

    **Query Parameters:**
    - **quantity**: Quantity to validate

    **Returns:** Validation result with messages
    """
    try:
        result = ProductSeasonRuleService.validate_purchase_quantity(
            db, product_id=product_id, season_id=season_id, quantity=quantity
        )
        return QuantityValidationResponse(**result)
    except (ResourceNotFoundError, ValidationError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error validating quantity: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error validating quantity",
        )


@router.get(
    "/{product_id}/budget/{season_id}/",
    response_model=BudgetCalculationResponse,
    summary="Calculate Budget",
    description="Calculate budget for product in season",
)
def calculate_budget(
    product_id: int,
    season_id: int,
    quantity: Optional[float] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Calculate budget for a product in a season.

    **Query Parameters:**
    - **quantity**: Optional quantity (uses expected_average if not provided)

    **Returns:** Budget calculation details
    """
    try:
        result = ProductSeasonRuleService.calculate_budget(
            db, product_id=product_id, season_id=season_id, quantity=quantity
        )
        return BudgetCalculationResponse(**result)
    except (ResourceNotFoundError, ValidationError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error calculating budget: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error calculating budget",
        )
