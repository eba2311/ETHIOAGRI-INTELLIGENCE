"""
Product Service Unit Tests

Comprehensive tests for product catalog management services.
"""

import pytest
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import (
    ProductCategory,
    UnitOfMeasure,
    Product,
    ProductSeasonRule,
    Season,
)
from app.services.product_service import (
    ProductCategoryService,
    UnitOfMeasureService,
    ProductService,
    ProductSeasonRuleService,
)
from app.schemas.product_schema import (
    ProductCategoryCreateRequest,
    ProductCategoryUpdateRequest,
    UnitOfMeasureCreateRequest,
    UnitOfMeasureUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductSeasonRuleCreateRequest,
    ProductSeasonRuleUpdateRequest,
)
from app.exceptions import (
    ValidationError,
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)


# ===== Product Category Tests =====

class TestProductCategoryCreation:
    """Tests for product category creation."""

    def test_create_category_success(self, db: Session, test_user_id: int):
        """Test successful category creation."""
        request = ProductCategoryCreateRequest(
            name="Cereals",
            code="CERE",
            description="Cereal crops",
            is_active=True,
        )

        category = ProductCategoryService.create_category(db, test_user_id, request)

        assert category.id is not None
        assert category.name == "Cereals"
        assert category.code == "CERE"
        assert category.description == "Cereal crops"
        assert category.is_active is True
        assert category.created_by == test_user_id

    def test_create_category_duplicate_code(self, db: Session, test_user_id: int):
        """Test duplicate category code validation."""
        request1 = ProductCategoryCreateRequest(name="Cereals", code="CERE")
        ProductCategoryService.create_category(db, test_user_id, request1)

        request2 = ProductCategoryCreateRequest(name="Grains", code="CERE")
        with pytest.raises(DuplicateRecordError):
            ProductCategoryService.create_category(db, test_user_id, request2)

    def test_create_category_missing_name(self, db: Session, test_user_id: int):
        """Test missing name validation."""
        request = ProductCategoryCreateRequest(name="", code="CERE")
        with pytest.raises(ValidationError):
            ProductCategoryService.create_category(db, test_user_id, request)

    def test_create_category_missing_code(self, db: Session, test_user_id: int):
        """Test missing code validation."""
        request = ProductCategoryCreateRequest(name="Cereals", code="")
        with pytest.raises(ValidationError):
            ProductCategoryService.create_category(db, test_user_id, request)

    def test_create_category_default_active(self, db: Session, test_user_id: int):
        """Test default active status."""
        request = ProductCategoryCreateRequest(name="Cereals", code="CERE")
        category = ProductCategoryService.create_category(db, test_user_id, request)

        assert category.is_active is True


class TestProductCategoryRetrieval:
    """Tests for product category retrieval."""

    def test_get_existing_category(
        self, db: Session, test_user_id: int, test_category_id: int
    ):
        """Test retrieving existing category."""
        category = ProductCategoryService.get_category(db, test_category_id)

        assert category.id == test_category_id
        assert category.name is not None

    def test_get_nonexistent_category(self, db: Session):
        """Test retrieving non-existent category."""
        with pytest.raises(ResourceNotFoundError):
            ProductCategoryService.get_category(db, 99999)

    def test_category_details_complete(
        self, db: Session, test_user_id: int, test_category_id: int
    ):
        """Test category details are complete."""
        category = ProductCategoryService.get_category(db, test_category_id)

        assert hasattr(category, "id")
        assert hasattr(category, "name")
        assert hasattr(category, "code")
        assert hasattr(category, "is_active")
        assert hasattr(category, "created_at")


class TestProductCategoryListing:
    """Tests for product category listing."""

    def test_list_categories_empty(self, db: Session):
        """Test listing when no categories exist."""
        categories, total = ProductCategoryService.list_categories(db)
        assert len(categories) == 0
        assert total == 0

    def test_list_categories_pagination(self, db: Session, test_user_id: int):
        """Test pagination in listing."""
        # Create multiple categories
        for i in range(5):
            request = ProductCategoryCreateRequest(
                name=f"Category {i}", code=f"CAT{i}"
            )
            ProductCategoryService.create_category(db, test_user_id, request)

        categories, total = ProductCategoryService.list_categories(db, skip=0, limit=2)

        assert len(categories) == 2
        assert total == 5

    def test_list_categories_filter_active(
        self, db: Session, test_user_id: int
    ):
        """Test filtering by active status."""
        # Create active category
        req_active = ProductCategoryCreateRequest(
            name="Active", code="ACT", is_active=True
        )
        ProductCategoryService.create_category(db, test_user_id, req_active)

        # Create inactive category
        req_inactive = ProductCategoryCreateRequest(
            name="Inactive", code="INACT", is_active=False
        )
        ProductCategoryService.create_category(db, test_user_id, req_inactive)

        active_cats, _ = ProductCategoryService.list_categories(db, is_active=True)
        inactive_cats, _ = ProductCategoryService.list_categories(db, is_active=False)

        assert len(active_cats) == 1
        assert len(inactive_cats) == 1

    def test_list_categories_sorted(self, db: Session, test_user_id: int):
        """Test categories are returned consistently."""
        for i in range(3):
            request = ProductCategoryCreateRequest(
                name=f"Category {i}", code=f"CAT{i}"
            )
            ProductCategoryService.create_category(db, test_user_id, request)

        categories1, _ = ProductCategoryService.list_categories(db)
        categories2, _ = ProductCategoryService.list_categories(db)

        assert [c.id for c in categories1] == [c.id for c in categories2]


class TestProductCategoryUpdate:
    """Tests for product category updates."""

    def test_update_category_name(
        self, db: Session, test_user_id: int, test_category_id: int
    ):
        """Test updating category name."""
        request = ProductCategoryUpdateRequest(name="Updated Cereals")
        category = ProductCategoryService.update_category(
            db, test_category_id, test_user_id, request
        )

        assert category.name == "Updated Cereals"

    def test_update_category_code(
        self, db: Session, test_user_id: int, test_category_id: int
    ):
        """Test updating category code."""
        request = ProductCategoryUpdateRequest(code="NEWCODE")
        category = ProductCategoryService.update_category(
            db, test_category_id, test_user_id, request
        )

        assert category.code == "NEWCODE"

    def test_update_category_duplicate_code(
        self, db: Session, test_user_id: int
    ):
        """Test preventing duplicate codes on update."""
        # Create two categories
        req1 = ProductCategoryCreateRequest(name="Cat1", code="C1")
        cat1 = ProductCategoryService.create_category(db, test_user_id, req1)

        req2 = ProductCategoryCreateRequest(name="Cat2", code="C2")
        ProductCategoryService.create_category(db, test_user_id, req2)

        # Try to update cat1 to cat2's code
        update_req = ProductCategoryUpdateRequest(code="C2")
        with pytest.raises(DuplicateRecordError):
            ProductCategoryService.update_category(
                db, cat1.id, test_user_id, update_req
            )

    def test_update_category_status(
        self, db: Session, test_user_id: int, test_category_id: int
    ):
        """Test updating category active status."""
        request = ProductCategoryUpdateRequest(is_active=False)
        category = ProductCategoryService.update_category(
            db, test_category_id, test_user_id, request
        )

        assert category.is_active is False


class TestProductCategoryDeletion:
    """Tests for product category deletion."""

    def test_delete_category_soft_delete(
        self, db: Session, test_user_id: int, test_category_id: int
    ):
        """Test soft delete of category."""
        ProductCategoryService.delete_category(db, test_category_id)

        # Should raise NotFound (soft delete)
        with pytest.raises(ResourceNotFoundError):
            ProductCategoryService.get_category(db, test_category_id)

    def test_delete_category_nonexistent(self, db: Session):
        """Test deleting non-existent category."""
        with pytest.raises(ResourceNotFoundError):
            ProductCategoryService.delete_category(db, 99999)


# ===== Unit of Measure Tests =====

class TestUnitOfMeasureOperations:
    """Tests for unit of measure operations."""

    def test_create_unit_success(self, db: Session, test_user_id: int):
        """Test successful unit creation."""
        request = UnitOfMeasureCreateRequest(
            name="Kilogram",
            abbreviation="KG",
            to_base_unit_factor=1.0,
        )

        unit = UnitOfMeasureService.create_unit(db, test_user_id, request)

        assert unit.id is not None
        assert unit.name == "Kilogram"
        assert unit.abbreviation == "KG"
        assert unit.to_base_unit_factor == 1.0

    def test_create_unit_duplicate_name(self, db: Session, test_user_id: int):
        """Test duplicate unit name validation."""
        req1 = UnitOfMeasureCreateRequest(name="Kilogram", abbreviation="KG")
        UnitOfMeasureService.create_unit(db, test_user_id, req1)

        req2 = UnitOfMeasureCreateRequest(name="Kilogram", abbreviation="KGS")
        with pytest.raises(DuplicateRecordError):
            UnitOfMeasureService.create_unit(db, test_user_id, req2)

    def test_create_unit_duplicate_abbreviation(
        self, db: Session, test_user_id: int
    ):
        """Test duplicate abbreviation validation."""
        req1 = UnitOfMeasureCreateRequest(name="Kilogram", abbreviation="KG")
        UnitOfMeasureService.create_unit(db, test_user_id, req1)

        req2 = UnitOfMeasureCreateRequest(name="Kilos", abbreviation="KG")
        with pytest.raises(DuplicateRecordError):
            UnitOfMeasureService.create_unit(db, test_user_id, req2)

    def test_get_unit_success(self, db: Session, test_user_id: int):
        """Test retrieving unit."""
        req = UnitOfMeasureCreateRequest(name="Kilogram", abbreviation="KG")
        unit = UnitOfMeasureService.create_unit(db, test_user_id, req)

        retrieved = UnitOfMeasureService.get_unit(db, unit.id)
        assert retrieved.id == unit.id

    def test_list_units_success(self, db: Session, test_user_id: int):
        """Test listing units."""
        req = UnitOfMeasureCreateRequest(name="Kilogram", abbreviation="KG")
        UnitOfMeasureService.create_unit(db, test_user_id, req)

        units, total = UnitOfMeasureService.list_units(db)
        assert total >= 1


# ===== Product Tests =====

class TestProductCreation:
    """Tests for product creation."""

    def test_create_product_success(
        self,
        db: Session,
        test_user_id: int,
        test_category_id: int,
        test_unit_id: int,
    ):
        """Test successful product creation."""
        request = ProductCreateRequest(
            name="Wheat",
            code="WHT001",
            category_id=test_category_id,
            unit_of_measure_id=test_unit_id,
        )

        product = ProductService.create_product(db, test_user_id, request)

        assert product.id is not None
        assert product.name == "Wheat"
        assert product.code == "WHT001"

    def test_create_product_duplicate_code(
        self,
        db: Session,
        test_user_id: int,
        test_category_id: int,
        test_unit_id: int,
    ):
        """Test duplicate product code validation."""
        req1 = ProductCreateRequest(
            name="Wheat",
            code="WHT001",
            category_id=test_category_id,
            unit_of_measure_id=test_unit_id,
        )
        ProductService.create_product(db, test_user_id, req1)

        req2 = ProductCreateRequest(
            name="Barley",
            code="WHT001",
            category_id=test_category_id,
            unit_of_measure_id=test_unit_id,
        )
        with pytest.raises(DuplicateRecordError):
            ProductService.create_product(db, test_user_id, req2)

    def test_create_product_missing_fields(
        self, db: Session, test_user_id: int, test_category_id: int, test_unit_id: int
    ):
        """Test missing required fields."""
        # Missing name
        with pytest.raises(ValidationError):
            ProductService.create_product(
                db,
                test_user_id,
                ProductCreateRequest(
                    name="",
                    code="WHT001",
                    category_id=test_category_id,
                    unit_of_measure_id=test_unit_id,
                ),
            )

        # Missing code
        with pytest.raises(ValidationError):
            ProductService.create_product(
                db,
                test_user_id,
                ProductCreateRequest(
                    name="Wheat",
                    code="",
                    category_id=test_category_id,
                    unit_of_measure_id=test_unit_id,
                ),
            )

    def test_create_product_invalid_category(
        self, db: Session, test_user_id: int, test_unit_id: int
    ):
        """Test invalid category validation."""
        with pytest.raises(ResourceNotFoundError):
            ProductService.create_product(
                db,
                test_user_id,
                ProductCreateRequest(
                    name="Wheat",
                    code="WHT001",
                    category_id=99999,
                    unit_of_measure_id=test_unit_id,
                ),
            )

    def test_create_product_invalid_unit(
        self, db: Session, test_user_id: int, test_category_id: int
    ):
        """Test invalid unit of measure validation."""
        with pytest.raises(ResourceNotFoundError):
            ProductService.create_product(
                db,
                test_user_id,
                ProductCreateRequest(
                    name="Wheat",
                    code="WHT001",
                    category_id=test_category_id,
                    unit_of_measure_id=99999,
                ),
            )


class TestProductRetrieval:
    """Tests for product retrieval."""

    def test_get_product_success(
        self, db: Session, test_user_id: int, test_product_id: int
    ):
        """Test retrieving product."""
        product = ProductService.get_product(db, test_product_id)
        assert product.id == test_product_id

    def test_get_product_nonexistent(self, db: Session):
        """Test retrieving non-existent product."""
        with pytest.raises(ResourceNotFoundError):
            ProductService.get_product(db, 99999)

    def test_product_has_all_fields(
        self, db: Session, test_user_id: int, test_product_id: int
    ):
        """Test product has all required fields."""
        product = ProductService.get_product(db, test_product_id)

        assert hasattr(product, "id")
        assert hasattr(product, "name")
        assert hasattr(product, "code")
        assert hasattr(product, "category_id")
        assert hasattr(product, "unit_of_measure_id")
        assert hasattr(product, "is_active")


class TestProductListing:
    """Tests for product listing."""

    def test_list_products_success(self, db: Session, test_user_id: int):
        """Test listing products."""
        products, total = ProductService.list_products(db)
        assert total >= 0
        assert isinstance(products, list)

    def test_list_products_pagination(
        self,
        db: Session,
        test_user_id: int,
        test_category_id: int,
        test_unit_id: int,
    ):
        """Test product listing pagination."""
        # Create multiple products
        for i in range(3):
            req = ProductCreateRequest(
                name=f"Product {i}",
                code=f"PRD{i}",
                category_id=test_category_id,
                unit_of_measure_id=test_unit_id,
            )
            ProductService.create_product(db, test_user_id, req)

        products, total = ProductService.list_products(db, skip=0, limit=2)
        assert len(products) <= 2

    def test_list_products_filter_category(
        self,
        db: Session,
        test_user_id: int,
        test_category_id: int,
        test_unit_id: int,
    ):
        """Test filtering products by category."""
        req = ProductCreateRequest(
            name="Wheat",
            code="WHT001",
            category_id=test_category_id,
            unit_of_measure_id=test_unit_id,
        )
        ProductService.create_product(db, test_user_id, req)

        products, _ = ProductService.list_products(db, category_id=test_category_id)
        assert len(products) > 0


class TestProductSeasonRules:
    """Tests for product-season rules."""

    def test_create_rule_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test creating product-season rule."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            is_available=True,
            minimum_purchase_quantity=100.0,
        )

        rule = ProductSeasonRuleService.create_rule(db, test_user_id, request)

        assert rule.id is not None
        assert rule.product_id == test_product_id
        assert rule.season_id == test_season_id
        assert rule.is_available is True

    def test_check_availability_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test checking product availability."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            is_available=True,
        )
        ProductSeasonRuleService.create_rule(db, test_user_id, request)

        is_available = ProductSeasonRuleService.check_product_availability(
            db, test_product_id, test_season_id
        )

        assert is_available is True

    def test_validate_quantity_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test quantity validation."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            minimum_purchase_quantity=100.0,
            maximum_purchase_quantity=1000.0,
        )
        ProductSeasonRuleService.create_rule(db, test_user_id, request)

        # Valid quantity
        result = ProductSeasonRuleService.validate_purchase_quantity(
            db, test_product_id, test_season_id, quantity=500.0
        )

        assert result["is_valid"] is True

    def test_validate_quantity_too_low(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test quantity below minimum."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            minimum_purchase_quantity=100.0,
        )
        ProductSeasonRuleService.create_rule(db, test_user_id, request)

        result = ProductSeasonRuleService.validate_purchase_quantity(
            db, test_product_id, test_season_id, quantity=50.0
        )

        assert result["is_valid"] is False

    def test_calculate_budget_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test budget calculation."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            estimated_unit_cost=2.5,
            expected_average_purchase=500.0,
        )
        ProductSeasonRuleService.create_rule(db, test_user_id, request)

        result = ProductSeasonRuleService.calculate_budget(
            db, test_product_id, test_season_id, quantity=500.0
        )

        assert result["calculated_total"] == 1250.0  # 500 * 2.5


class TestBulkOperations:
    """Tests for bulk operations."""

    def test_list_rules_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test listing rules."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
        )
        ProductSeasonRuleService.create_rule(db, test_user_id, request)

        rules, total = ProductSeasonRuleService.list_rules(db)
        assert total >= 1

    def test_list_rules_filter_product(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test filtering rules by product."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
        )
        ProductSeasonRuleService.create_rule(db, test_user_id, request)

        rules, _ = ProductSeasonRuleService.list_rules(db, product_id=test_product_id)
        assert len(rules) > 0

    def test_delete_rule_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
    ):
        """Test deleting rule."""
        request = ProductSeasonRuleCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
        )
        rule = ProductSeasonRuleService.create_rule(db, test_user_id, request)

        ProductSeasonRuleService.delete_rule(db, rule.id)

        with pytest.raises(ResourceNotFoundError):
            ProductSeasonRuleService.get_rule(db, rule.id)
