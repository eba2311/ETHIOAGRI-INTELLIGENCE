"""
Product and Category Management Services

Manages product catalog, categories, units of measurement, and seasonal product rules.
"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models import (
    Product,
    ProductCategory,
    UnitOfMeasure,
    ProductSeasonRule,
    Season,
)
from app.schemas.product_schema import (
    ProductCategoryCreateRequest,
    ProductCategoryUpdateRequest,
    UnitOfMeasureCreateRequest,
    UnitOfMeasureUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductSearchRequest,
    ProductSeasonRuleCreateRequest,
    ProductSeasonRuleUpdateRequest,
)
from app.exceptions import (
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)

logger = logging.getLogger(__name__)


class ProductCategoryService:
    """Service for managing product categories."""

    @staticmethod
    def create_category(
        db: Session,
        user_id: int,
        request: ProductCategoryCreateRequest,
    ) -> ProductCategory:
        """
        Create a new product category.

        Args:
            db: Database session
            user_id: ID of user creating the category
            request: Category creation request

        Returns:
            Created ProductCategory instance

        Raises:
            ValidationError: If validation fails
            DuplicateRecordError: If code already exists
        """
        logger.info(f"Creating product category: {request.name} by user {user_id}")

        # Validate inputs
        if not request.name or not request.name.strip():
            raise ValidationError("Category name is required")
        if not request.code or not request.code.strip():
            raise ValidationError("Category code is required")

        # Check for duplicate code
        existing = db.query(ProductCategory).filter(
            ProductCategory.code == request.code.upper()
        ).first()
        if existing:
            raise DuplicateRecordError(
                f"Category code '{request.code}' already exists"
            )

        try:
            category = ProductCategory(
                name=request.name.strip(),
                code=request.code.upper(),
                description=request.description,
                is_active=request.is_active if request.is_active is not None else True,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(category)
            db.commit()
            db.refresh(category)
            logger.info(f"Category created successfully: {category.id}")
            return category
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating category: {str(e)}")
            raise

    @staticmethod
    def get_category(db: Session, category_id: int) -> ProductCategory:
        """
        Get product category by ID.

        Args:
            db: Database session
            category_id: Category ID

        Returns:
            ProductCategory instance

        Raises:
            ResourceNotFoundError: If category not found
        """
        category = db.query(ProductCategory).filter(
            and_(
                ProductCategory.id == category_id,
                ProductCategory.deleted_at.is_(None),
            )
        ).first()

        if not category:
            raise ResourceNotFoundError(f"Category {category_id} not found")

        return category

    @staticmethod
    def update_category(
        db: Session,
        category_id: int,
        user_id: int,
        request: ProductCategoryUpdateRequest,
    ) -> ProductCategory:
        """
        Update product category.

        Args:
            db: Database session
            category_id: Category ID to update
            user_id: ID of user making update
            request: Update request

        Returns:
            Updated ProductCategory instance

        Raises:
            ResourceNotFoundError: If category not found
            DuplicateRecordError: If new code already exists
        """
        logger.info(f"Updating category {category_id}")

        category = ProductCategoryService.get_category(db, category_id)

        # Check for duplicate code if changed
        if request.code and request.code.upper() != category.code:
            existing = db.query(ProductCategory).filter(
                and_(
                    ProductCategory.code == request.code.upper(),
                    ProductCategory.id != category_id,
                )
            ).first()
            if existing:
                raise DuplicateRecordError(
                    f"Category code '{request.code}' already exists"
                )

        try:
            if request.name:
                category.name = request.name.strip()
            if request.code:
                category.code = request.code.upper()
            if request.description is not None:
                category.description = request.description
            if request.is_active is not None:
                category.is_active = request.is_active

            category.updated_by = user_id
            category.updated_at = datetime.utcnow()

            db.commit()
            db.refresh(category)
            logger.info(f"Category {category_id} updated successfully")
            return category
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating category: {str(e)}")
            raise

    @staticmethod
    def delete_category(db: Session, category_id: int) -> None:
        """
        Soft delete product category.

        Args:
            db: Database session
            category_id: Category ID to delete

        Raises:
            ResourceNotFoundError: If category not found
            OperationNotAllowedError: If category has active products
        """
        logger.info(f"Deleting category {category_id}")

        category = ProductCategoryService.get_category(db, category_id)

        # Check for active products
        active_products = db.query(Product).filter(
            and_(
                Product.category_id == category_id,
                Product.is_active == True,
                Product.deleted_at.is_(None),
            )
        ).count()

        if active_products > 0:
            raise OperationNotAllowedError(
                f"Cannot delete category with {active_products} active products"
            )

        try:
            category.deleted_at = datetime.utcnow()
            db.commit()
            logger.info(f"Category {category_id} deleted successfully")
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting category: {str(e)}")
            raise

    @staticmethod
    def list_categories(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        is_active: Optional[bool] = None,
    ) -> tuple[List[ProductCategory], int]:
        """
        List product categories with pagination.

        Args:
            db: Database session
            skip: Number of records to skip
            limit: Number of records to return
            is_active: Filter by status

        Returns:
            Tuple of (categories list, total count)
        """
        query = db.query(ProductCategory).filter(ProductCategory.deleted_at.is_(None))

        if is_active is not None:
            query = query.filter(ProductCategory.is_active == is_active)

        total = query.count()
        categories = query.offset(skip).limit(limit).all()

        logger.info(f"Listed {len(categories)} categories (total: {total})")
        return categories, total

    @staticmethod
    def search_categories(
        db: Session,
        search_term: str,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[List[ProductCategory], int]:
        """
        Search categories by name or code.

        Args:
            db: Database session
            search_term: Search term
            skip: Number of records to skip
            limit: Number of records to return

        Returns:
            Tuple of (categories list, total count)
        """
        search_pattern = f"%{search_term.upper()}%"

        query = db.query(ProductCategory).filter(
            and_(
                ProductCategory.deleted_at.is_(None),
                or_(
                    ProductCategory.name.ilike(search_pattern),
                    ProductCategory.code.ilike(search_pattern),
                ),
            )
        )

        total = query.count()
        categories = query.offset(skip).limit(limit).all()

        logger.info(f"Search found {len(categories)} categories matching '{search_term}'")
        return categories, total


class UnitOfMeasureService:
    """Service for managing units of measurement."""

    @staticmethod
    def create_unit(
        db: Session,
        user_id: int,
        request: UnitOfMeasureCreateRequest,
    ) -> UnitOfMeasure:
        """
        Create a new unit of measurement.

        Args:
            db: Database session
            user_id: ID of user creating the unit
            request: Unit creation request

        Returns:
            Created UnitOfMeasure instance

        Raises:
            ValidationError: If validation fails
            DuplicateRecordError: If name or abbreviation exists
        """
        logger.info(f"Creating unit of measure: {request.name} by user {user_id}")

        # Validate inputs
        if not request.name or not request.name.strip():
            raise ValidationError("Unit name is required")
        if not request.abbreviation or not request.abbreviation.strip():
            raise ValidationError("Unit abbreviation is required")

        # Check for duplicates
        existing_name = db.query(UnitOfMeasure).filter(
            UnitOfMeasure.name == request.name.strip()
        ).first()
        if existing_name:
            raise DuplicateRecordError(f"Unit name '{request.name}' already exists")

        existing_abbr = db.query(UnitOfMeasure).filter(
            UnitOfMeasure.abbreviation == request.abbreviation.upper()
        ).first()
        if existing_abbr:
            raise DuplicateRecordError(
                f"Unit abbreviation '{request.abbreviation}' already exists"
            )

        try:
            unit = UnitOfMeasure(
                name=request.name.strip(),
                abbreviation=request.abbreviation.upper(),
                description=request.description,
                to_base_unit_factor=request.to_base_unit_factor or 1.0,
                base_unit=request.base_unit,
                is_active=request.is_active if request.is_active is not None else True,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(unit)
            db.commit()
            db.refresh(unit)
            logger.info(f"Unit created successfully: {unit.id}")
            return unit
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating unit: {str(e)}")
            raise

    @staticmethod
    def get_unit(db: Session, unit_id: int) -> UnitOfMeasure:
        """
        Get unit of measurement by ID.

        Args:
            db: Database session
            unit_id: Unit ID

        Returns:
            UnitOfMeasure instance

        Raises:
            ResourceNotFoundError: If unit not found
        """
        unit = db.query(UnitOfMeasure).filter(
            and_(
                UnitOfMeasure.id == unit_id,
                UnitOfMeasure.deleted_at.is_(None),
            )
        ).first()

        if not unit:
            raise ResourceNotFoundError(f"Unit {unit_id} not found")

        return unit

    @staticmethod
    def update_unit(
        db: Session,
        unit_id: int,
        user_id: int,
        request: UnitOfMeasureUpdateRequest,
    ) -> UnitOfMeasure:
        """
        Update unit of measurement.

        Args:
            db: Database session
            unit_id: Unit ID to update
            user_id: ID of user making update
            request: Update request

        Returns:
            Updated UnitOfMeasure instance

        Raises:
            ResourceNotFoundError: If unit not found
            DuplicateRecordError: If name or abbreviation already exists
        """
        logger.info(f"Updating unit {unit_id}")

        unit = UnitOfMeasureService.get_unit(db, unit_id)

        # Check for duplicates
        if request.name and request.name.strip() != unit.name:
            existing = db.query(UnitOfMeasure).filter(
                and_(
                    UnitOfMeasure.name == request.name.strip(),
                    UnitOfMeasure.id != unit_id,
                )
            ).first()
            if existing:
                raise DuplicateRecordError(f"Unit name '{request.name}' already exists")

        if request.abbreviation and request.abbreviation.upper() != unit.abbreviation:
            existing = db.query(UnitOfMeasure).filter(
                and_(
                    UnitOfMeasure.abbreviation == request.abbreviation.upper(),
                    UnitOfMeasure.id != unit_id,
                )
            ).first()
            if existing:
                raise DuplicateRecordError(
                    f"Unit abbreviation '{request.abbreviation}' already exists"
                )

        try:
            if request.name:
                unit.name = request.name.strip()
            if request.abbreviation:
                unit.abbreviation = request.abbreviation.upper()
            if request.description is not None:
                unit.description = request.description
            if request.to_base_unit_factor is not None:
                unit.to_base_unit_factor = request.to_base_unit_factor
            if request.base_unit is not None:
                unit.base_unit = request.base_unit
            if request.is_active is not None:
                unit.is_active = request.is_active

            unit.updated_by = user_id
            unit.updated_at = datetime.utcnow()

            db.commit()
            db.refresh(unit)
            logger.info(f"Unit {unit_id} updated successfully")
            return unit
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating unit: {str(e)}")
            raise

    @staticmethod
    def delete_unit(db: Session, unit_id: int) -> None:
        """
        Soft delete unit of measurement.

        Args:
            db: Database session
            unit_id: Unit ID to delete

        Raises:
            ResourceNotFoundError: If unit not found
            OperationNotAllowedError: If unit has active products
        """
        logger.info(f"Deleting unit {unit_id}")

        unit = UnitOfMeasureService.get_unit(db, unit_id)

        # Check for active products
        active_products = db.query(Product).filter(
            and_(
                Product.unit_of_measure_id == unit_id,
                Product.is_active == True,
                Product.deleted_at.is_(None),
            )
        ).count()

        if active_products > 0:
            raise OperationNotAllowedError(
                f"Cannot delete unit with {active_products} active products"
            )

        try:
            unit.deleted_at = datetime.utcnow()
            db.commit()
            logger.info(f"Unit {unit_id} deleted successfully")
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting unit: {str(e)}")
            raise

    @staticmethod
    def list_units(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        is_active: Optional[bool] = None,
    ) -> tuple[List[UnitOfMeasure], int]:
        """
        List units of measurement with pagination.

        Args:
            db: Database session
            skip: Number of records to skip
            limit: Number of records to return
            is_active: Filter by status

        Returns:
            Tuple of (units list, total count)
        """
        query = db.query(UnitOfMeasure).filter(UnitOfMeasure.deleted_at.is_(None))

        if is_active is not None:
            query = query.filter(UnitOfMeasure.is_active == is_active)

        total = query.count()
        units = query.offset(skip).limit(limit).all()

        logger.info(f"Listed {len(units)} units (total: {total})")
        return units, total

    @staticmethod
    def search_units(
        db: Session,
        search_term: str,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[List[UnitOfMeasure], int]:
        """
        Search units by name or abbreviation.

        Args:
            db: Database session
            search_term: Search term
            skip: Number of records to skip
            limit: Number of records to return

        Returns:
            Tuple of (units list, total count)
        """
        search_pattern = f"%{search_term.upper()}%"

        query = db.query(UnitOfMeasure).filter(
            and_(
                UnitOfMeasure.deleted_at.is_(None),
                or_(
                    UnitOfMeasure.name.ilike(search_pattern),
                    UnitOfMeasure.abbreviation.ilike(search_pattern),
                ),
            )
        )

        total = query.count()
        units = query.offset(skip).limit(limit).all()

        logger.info(f"Search found {len(units)} units matching '{search_term}'")
        return units, total


class ProductService:
    """Service for managing products."""

    @staticmethod
    def create_product(
        db: Session,
        user_id: int,
        request: ProductCreateRequest,
    ) -> Product:
        """
        Create a new product.

        Args:
            db: Database session
            user_id: ID of user creating the product
            request: Product creation request

        Returns:
            Created Product instance

        Raises:
            ValidationError: If validation fails
            DuplicateRecordError: If code already exists
            ResourceNotFoundError: If category or unit not found
        """
        logger.info(f"Creating product: {request.name} by user {user_id}")

        # Validate inputs
        if not request.name or not request.name.strip():
            raise ValidationError("Product name is required")
        if not request.code or not request.code.strip():
            raise ValidationError("Product code is required")
        if not request.category_id:
            raise ValidationError("Category ID is required")
        if not request.unit_of_measure_id:
            raise ValidationError("Unit of measure ID is required")

        # Check for duplicate code
        existing = db.query(Product).filter(
            and_(
                Product.code == request.code.upper(),
                Product.deleted_at.is_(None),
            )
        ).first()
        if existing:
            raise DuplicateRecordError(f"Product code '{request.code}' already exists")

        # Verify category and unit exist
        category = ProductCategoryService.get_category(db, request.category_id)
        if not category.is_active:
            raise ValidationError("Category is not active")

        unit = UnitOfMeasureService.get_unit(db, request.unit_of_measure_id)
        if not unit.is_active:
            raise ValidationError("Unit of measure is not active")

        try:
            product = Product(
                name=request.name.strip(),
                code=request.code.upper(),
                description=request.description,
                category_id=request.category_id,
                unit_of_measure_id=request.unit_of_measure_id,
                standard_quality_specs=request.standard_quality_specs,
                packaging_size=request.packaging_size,
                minimum_order_quantity=request.minimum_order_quantity,
                is_active=request.is_active if request.is_active is not None else True,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(product)
            db.commit()
            db.refresh(product)
            logger.info(f"Product created successfully: {product.id}")
            return product
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating product: {str(e)}")
            raise

    @staticmethod
    def get_product(db: Session, product_id: int) -> Product:
        """
        Get product by ID.

        Args:
            db: Database session
            product_id: Product ID

        Returns:
            Product instance

        Raises:
            ResourceNotFoundError: If product not found
        """
        product = db.query(Product).filter(
            and_(
                Product.id == product_id,
                Product.deleted_at.is_(None),
            )
        ).first()

        if not product:
            raise ResourceNotFoundError(f"Product {product_id} not found")

        return product

    @staticmethod
    def update_product(
        db: Session,
        product_id: int,
        user_id: int,
        request: ProductUpdateRequest,
    ) -> Product:
        """
        Update product.

        Args:
            db: Database session
            product_id: Product ID to update
            user_id: ID of user making update
            request: Update request

        Returns:
            Updated Product instance

        Raises:
            ResourceNotFoundError: If product not found
            DuplicateRecordError: If code already exists
        """
        logger.info(f"Updating product {product_id}")

        product = ProductService.get_product(db, product_id)

        # Check for duplicate code if changed
        if request.code and request.code.upper() != product.code:
            existing = db.query(Product).filter(
                and_(
                    Product.code == request.code.upper(),
                    Product.id != product_id,
                    Product.deleted_at.is_(None),
                )
            ).first()
            if existing:
                raise DuplicateRecordError(f"Product code '{request.code}' already exists")

        # Verify category and unit if changed
        if request.category_id:
            ProductCategoryService.get_category(db, request.category_id)
        if request.unit_of_measure_id:
            UnitOfMeasureService.get_unit(db, request.unit_of_measure_id)

        try:
            if request.name:
                product.name = request.name.strip()
            if request.code:
                product.code = request.code.upper()
            if request.description is not None:
                product.description = request.description
            if request.category_id:
                product.category_id = request.category_id
            if request.unit_of_measure_id:
                product.unit_of_measure_id = request.unit_of_measure_id
            if request.standard_quality_specs is not None:
                product.standard_quality_specs = request.standard_quality_specs
            if request.packaging_size is not None:
                product.packaging_size = request.packaging_size
            if request.minimum_order_quantity is not None:
                product.minimum_order_quantity = request.minimum_order_quantity
            if request.is_active is not None:
                product.is_active = request.is_active

            product.updated_by = user_id
            product.updated_at = datetime.utcnow()

            db.commit()
            db.refresh(product)
            logger.info(f"Product {product_id} updated successfully")
            return product
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating product: {str(e)}")
            raise

    @staticmethod
    def delete_product(db: Session, product_id: int) -> None:
        """
        Soft delete product.

        Args:
            db: Database session
            product_id: Product ID to delete

        Raises:
            ResourceNotFoundError: If product not found
        """
        logger.info(f"Deleting product {product_id}")

        product = ProductService.get_product(db, product_id)

        try:
            product.deleted_at = datetime.utcnow()
            # Soft delete associated rules
            db.query(ProductSeasonRule).filter(
                ProductSeasonRule.product_id == product_id
            ).update({ProductSeasonRule.deleted_at: datetime.utcnow()})
            db.commit()
            logger.info(f"Product {product_id} deleted successfully")
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting product: {str(e)}")
            raise

    @staticmethod
    def list_products(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        category_id: Optional[int] = None,
        unit_id: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> tuple[List[Product], int]:
        """
        List products with filtering and pagination.

        Args:
            db: Database session
            skip: Number of records to skip
            limit: Number of records to return
            category_id: Filter by category
            unit_id: Filter by unit of measure
            is_active: Filter by status

        Returns:
            Tuple of (products list, total count)
        """
        query = db.query(Product).filter(Product.deleted_at.is_(None))

        if category_id:
            query = query.filter(Product.category_id == category_id)
        if unit_id:
            query = query.filter(Product.unit_of_measure_id == unit_id)
        if is_active is not None:
            query = query.filter(Product.is_active == is_active)

        total = query.count()
        products = query.offset(skip).limit(limit).all()

        logger.info(f"Listed {len(products)} products (total: {total})")
        return products, total

    @staticmethod
    def search_products(
        db: Session,
        search_term: str,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[List[Product], int]:
        """
        Search products by name or code.

        Args:
            db: Database session
            search_term: Search term
            skip: Number of records to skip
            limit: Number of records to return

        Returns:
            Tuple of (products list, total count)
        """
        search_pattern = f"%{search_term.upper()}%"

        query = db.query(Product).filter(
            and_(
                Product.deleted_at.is_(None),
                or_(
                    Product.name.ilike(search_pattern),
                    Product.code.ilike(search_pattern),
                ),
            )
        )

        total = query.count()
        products = query.offset(skip).limit(limit).all()

        logger.info(f"Search found {len(products)} products matching '{search_term}'")
        return products, total

    @staticmethod
    def get_products_by_category(
        db: Session,
        category_id: int,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[List[Product], int]:
        """
        Get products by category.

        Args:
            db: Database session
            category_id: Category ID
            skip: Number of records to skip
            limit: Number of records to return

        Returns:
            Tuple of (products list, total count)

        Raises:
            ResourceNotFoundError: If category not found
        """
        ProductCategoryService.get_category(db, category_id)

        query = db.query(Product).filter(
            and_(
                Product.category_id == category_id,
                Product.deleted_at.is_(None),
            )
        )

        total = query.count()
        products = query.offset(skip).limit(limit).all()

        logger.info(f"Found {len(products)} products in category {category_id}")
        return products, total

    @staticmethod
    def get_products_for_season(
        db: Session,
        season_id: int,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[List[Product], int]:
        """
        Get products available for a season.

        Args:
            db: Database session
            season_id: Season ID
            skip: Number of records to skip
            limit: Number of records to return

        Returns:
            Tuple of (products list, total count)

        Raises:
            ResourceNotFoundError: If season not found
        """
        # Verify season exists
        season = db.query(Season).filter(Season.id == season_id).first()
        if not season:
            raise ResourceNotFoundError(f"Season {season_id} not found")

        query = db.query(Product).join(
            ProductSeasonRule,
            Product.id == ProductSeasonRule.product_id,
        ).filter(
            and_(
                ProductSeasonRule.season_id == season_id,
                ProductSeasonRule.is_available == True,
                Product.is_active == True,
                Product.deleted_at.is_(None),
            )
        )

        total = query.count()
        products = query.offset(skip).limit(limit).distinct().all()

        logger.info(f"Found {len(products)} products for season {season_id}")
        return products, total


class ProductSeasonRuleService:
    """Service for managing product-season rules."""

    @staticmethod
    def create_rule(
        db: Session,
        user_id: int,
        request: ProductSeasonRuleCreateRequest,
    ) -> ProductSeasonRule:
        """
        Create product-season rule.

        Args:
            db: Database session
            user_id: ID of user creating the rule
            request: Rule creation request

        Returns:
            Created ProductSeasonRule instance

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If product or season not found
        """
        logger.info(
            f"Creating product-season rule: product_id={request.product_id}, "
            f"season_id={request.season_id}"
        )

        # Verify product and season exist
        ProductService.get_product(db, request.product_id)

        season = db.query(Season).filter(Season.id == request.season_id).first()
        if not season:
            raise ResourceNotFoundError(f"Season {request.season_id} not found")

        # Check for existing rule
        existing = db.query(ProductSeasonRule).filter(
            and_(
                ProductSeasonRule.product_id == request.product_id,
                ProductSeasonRule.season_id == request.season_id,
                ProductSeasonRule.deleted_at.is_(None),
            )
        ).first()
        if existing:
            raise DuplicateRecordError(
                f"Rule already exists for product {request.product_id} "
                f"in season {request.season_id}"
            )

        try:
            rule = ProductSeasonRule(
                product_id=request.product_id,
                season_id=request.season_id,
                is_available=request.is_available if request.is_available is not None else True,
                minimum_purchase_quantity=request.minimum_purchase_quantity,
                maximum_purchase_quantity=request.maximum_purchase_quantity,
                expected_average_purchase=request.expected_average_purchase,
                estimated_unit_cost=request.estimated_unit_cost,
                estimated_total_budget=request.estimated_total_budget,
                notes=request.notes,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(rule)
            db.commit()
            db.refresh(rule)
            logger.info(f"Rule created successfully: {rule.id}")
            return rule
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating rule: {str(e)}")
            raise

    @staticmethod
    def get_rule(db: Session, rule_id: int) -> ProductSeasonRule:
        """
        Get product-season rule by ID.

        Args:
            db: Database session
            rule_id: Rule ID

        Returns:
            ProductSeasonRule instance

        Raises:
            ResourceNotFoundError: If rule not found
        """
        rule = db.query(ProductSeasonRule).filter(
            and_(
                ProductSeasonRule.id == rule_id,
                ProductSeasonRule.deleted_at.is_(None),
            )
        ).first()

        if not rule:
            raise ResourceNotFoundError(f"Rule {rule_id} not found")

        return rule

    @staticmethod
    def get_rule_by_product_season(
        db: Session,
        product_id: int,
        season_id: int,
    ) -> ProductSeasonRule:
        """
        Get rule for specific product-season combination.

        Args:
            db: Database session
            product_id: Product ID
            season_id: Season ID

        Returns:
            ProductSeasonRule instance

        Raises:
            ResourceNotFoundError: If rule not found
        """
        rule = db.query(ProductSeasonRule).filter(
            and_(
                ProductSeasonRule.product_id == product_id,
                ProductSeasonRule.season_id == season_id,
                ProductSeasonRule.deleted_at.is_(None),
            )
        ).first()

        if not rule:
            raise ResourceNotFoundError(
                f"Rule not found for product {product_id} in season {season_id}"
            )

        return rule

    @staticmethod
    def update_rule(
        db: Session,
        rule_id: int,
        user_id: int,
        request: ProductSeasonRuleUpdateRequest,
    ) -> ProductSeasonRule:
        """
        Update product-season rule.

        Args:
            db: Database session
            rule_id: Rule ID
            user_id: ID of user making update
            request: Update request

        Returns:
            Updated ProductSeasonRule instance

        Raises:
            ResourceNotFoundError: If rule not found
        """
        logger.info(f"Updating rule {rule_id}")

        rule = ProductSeasonRuleService.get_rule(db, rule_id)

        try:
            if request.is_available is not None:
                rule.is_available = request.is_available
            if request.minimum_purchase_quantity is not None:
                rule.minimum_purchase_quantity = request.minimum_purchase_quantity
            if request.maximum_purchase_quantity is not None:
                rule.maximum_purchase_quantity = request.maximum_purchase_quantity
            if request.expected_average_purchase is not None:
                rule.expected_average_purchase = request.expected_average_purchase
            if request.estimated_unit_cost is not None:
                rule.estimated_unit_cost = request.estimated_unit_cost
            if request.estimated_total_budget is not None:
                rule.estimated_total_budget = request.estimated_total_budget
            if request.notes is not None:
                rule.notes = request.notes

            rule.updated_by = user_id
            rule.updated_at = datetime.utcnow()

            db.commit()
            db.refresh(rule)
            logger.info(f"Rule {rule_id} updated successfully")
            return rule
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating rule: {str(e)}")
            raise

    @staticmethod
    def delete_rule(db: Session, rule_id: int) -> None:
        """
        Soft delete product-season rule.

        Args:
            db: Database session
            rule_id: Rule ID to delete

        Raises:
            ResourceNotFoundError: If rule not found
        """
        logger.info(f"Deleting rule {rule_id}")

        rule = ProductSeasonRuleService.get_rule(db, rule_id)

        try:
            rule.deleted_at = datetime.utcnow()
            db.commit()
            logger.info(f"Rule {rule_id} deleted successfully")
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting rule: {str(e)}")
            raise

    @staticmethod
    def list_rules(
        db: Session,
        product_id: Optional[int] = None,
        season_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[List[ProductSeasonRule], int]:
        """
        List product-season rules with filtering.

        Args:
            db: Database session
            product_id: Filter by product
            season_id: Filter by season
            skip: Number of records to skip
            limit: Number of records to return

        Returns:
            Tuple of (rules list, total count)
        """
        query = db.query(ProductSeasonRule).filter(ProductSeasonRule.deleted_at.is_(None))

        if product_id:
            query = query.filter(ProductSeasonRule.product_id == product_id)
        if season_id:
            query = query.filter(ProductSeasonRule.season_id == season_id)

        total = query.count()
        rules = query.offset(skip).limit(limit).all()

        logger.info(f"Listed {len(rules)} rules (total: {total})")
        return rules, total

    @staticmethod
    def check_product_availability(
        db: Session,
        product_id: int,
        season_id: int,
    ) -> bool:
        """
        Check if product is available in a season.

        Args:
            db: Database session
            product_id: Product ID
            season_id: Season ID

        Returns:
            True if available, False otherwise
        """
        rule = db.query(ProductSeasonRule).filter(
            and_(
                ProductSeasonRule.product_id == product_id,
                ProductSeasonRule.season_id == season_id,
                ProductSeasonRule.deleted_at.is_(None),
            )
        ).first()

        is_available = rule.is_available if rule else False
        logger.info(
            f"Product {product_id} availability in season {season_id}: {is_available}"
        )
        return is_available

    @staticmethod
    def validate_purchase_quantity(
        db: Session,
        product_id: int,
        season_id: int,
        quantity: float,
    ) -> dict[str, Any]:
        """
        Validate purchase quantity against season rules.

        Args:
            db: Database session
            product_id: Product ID
            season_id: Season ID
            quantity: Quantity to validate

        Returns:
            Dict with validation result and messages

        Raises:
            ResourceNotFoundError: If rule not found
        """
        rule = ProductSeasonRuleService.get_rule_by_product_season(
            db, product_id, season_id
        )

        result = {
            "is_valid": True,
            "quantity": quantity,
            "messages": [],
        }

        # Check availability
        if not rule.is_available:
            result["is_valid"] = False
            result["messages"].append("Product not available in this season")

        # Check minimum
        if rule.minimum_purchase_quantity and quantity < rule.minimum_purchase_quantity:
            result["is_valid"] = False
            result["messages"].append(
                f"Quantity below minimum of {rule.minimum_purchase_quantity}"
            )

        # Check maximum
        if rule.maximum_purchase_quantity and quantity > rule.maximum_purchase_quantity:
            result["is_valid"] = False
            result["messages"].append(
                f"Quantity exceeds maximum of {rule.maximum_purchase_quantity}"
            )

        logger.info(f"Quantity validation for product {product_id}: {result['is_valid']}")
        return result

    @staticmethod
    def calculate_budget(
        db: Session,
        product_id: int,
        season_id: int,
        quantity: Optional[float] = None,
    ) -> dict[str, Any]:
        """
        Calculate budget for product in season.

        Args:
            db: Database session
            product_id: Product ID
            season_id: Season ID
            quantity: Quantity (optional, uses expected_average_purchase if not provided)

        Returns:
            Dict with budget information
        """
        rule = ProductSeasonRuleService.get_rule_by_product_season(
            db, product_id, season_id
        )

        qty = quantity or rule.expected_average_purchase or 0
        unit_cost = rule.estimated_unit_cost or 0
        total_budget = rule.estimated_total_budget or (qty * unit_cost)

        result = {
            "product_id": product_id,
            "season_id": season_id,
            "quantity": qty,
            "unit_cost": unit_cost,
            "calculated_total": qty * unit_cost,
            "estimated_total_budget": total_budget,
        }

        logger.info(f"Budget calculation for product {product_id}: {result}")
        return result
