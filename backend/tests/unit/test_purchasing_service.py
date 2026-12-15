"""
Unit Tests for Purchasing and Supply Chain Services

Comprehensive tests for supplier management, purchase orders, payments, and budgets.
"""

import pytest
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from decimal import Decimal

from app.models import (
    Supplier,
    SupplierProduct,
    PurchaseOrder,
    PurchaseOrderItem,
    SupplierPayment,
    SupplierPerformance,
    BudgetAllocation,
    Product,
    District,
    Season,
    Region,
)
from app.services.purchasing_service import (
    SupplierService,
    PurchaseOrderService,
    PaymentService,
    BudgetService,
)
from app.schemas.purchasing_schema import (
    SupplierCreateRequest,
    SupplierUpdateRequest,
    SupplierProductRequest,
    PurchaseOrderCreateRequest,
    PurchaseOrderUpdateRequest,
    PurchaseOrderItemRequest,
    PaymentRecordRequest,
    BudgetAllocationRequest,
    BudgetUpdateRequest,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
    OperationNotAllowedError,
)


class TestSupplierService:
    """Test suite for SupplierService."""

    def test_create_supplier_success(self, db_session, region):
        """Test successful supplier creation."""
        request = SupplierCreateRequest(
            name="Addis Cereals",
            code="ADD-CRL",
            contact_person="Alemayehu Getnet",
            email="contact@addiscereals.com",
            phone_number="+251911234567",
            address="Addis Ababa",
            city="Addis Ababa",
            region_id=region.id,
            rating=4,
            is_active=True,
        )
        
        supplier = SupplierService.create_supplier(db_session, 1, request)
        
        assert supplier.id is not None
        assert supplier.name == "Addis Cereals"
        assert supplier.code == "ADD-CRL"
        assert supplier.rating == 4
        assert supplier.is_active is True

    def test_create_supplier_duplicate_code(self, db_session, supplier):
        """Test that duplicate supplier codes are rejected."""
        request = SupplierCreateRequest(
            name="Another Cereals",
            code=supplier.code,
            contact_person="Someone",
            email="another@cereals.com",
            phone_number="+251911234567",
            address="Somewhere",
            city="City",
            region_id=None,
        )
        
        with pytest.raises(DuplicateRecordError):
            SupplierService.create_supplier(db_session, 1, request)

    def test_create_supplier_missing_name(self, db_session):
        """Test that supplier creation requires a name."""
        request = SupplierCreateRequest(
            name="",
            code="TST-001",
            contact_person="Test",
            email="test@example.com",
            phone_number="+251911234567",
            address="Test Address",
            city="Test City",
            region_id=None,
        )
        
        with pytest.raises(ValidationError):
            SupplierService.create_supplier(db_session, 1, request)

    def test_get_supplier_success(self, db_session, supplier):
        """Test retrieving a supplier."""
        retrieved = SupplierService.get_supplier(db_session, supplier.id)
        
        assert retrieved.id == supplier.id
        assert retrieved.name == supplier.name

    def test_get_supplier_not_found(self, db_session):
        """Test that getting non-existent supplier raises error."""
        with pytest.raises(ResourceNotFoundError):
            SupplierService.get_supplier(db_session, 99999)

    def test_list_suppliers(self, db_session, supplier):
        """Test listing suppliers."""
        suppliers, total = SupplierService.list_suppliers(db_session, skip=0, limit=10)
        
        assert total >= 1
        assert len(suppliers) >= 1
        assert any(s.id == supplier.id for s in suppliers)

    def test_list_suppliers_active_filter(self, db_session, supplier):
        """Test filtering suppliers by active status."""
        suppliers, total = SupplierService.list_suppliers(
            db_session, skip=0, limit=10, is_active=True
        )
        
        assert total >= 1
        assert all(s.is_active for s in suppliers)

    def test_search_suppliers(self, db_session, supplier):
        """Test searching suppliers by keyword."""
        suppliers, total = SupplierService.search_suppliers(
            db_session, supplier.name[:5], skip=0, limit=10
        )
        
        assert total >= 1
        assert any(s.id == supplier.id for s in suppliers)

    def test_update_supplier_success(self, db_session, supplier):
        """Test updating supplier details."""
        request = SupplierUpdateRequest(
            contact_person="New Contact",
            phone_number="+251922345678",
        )
        
        updated = SupplierService.update_supplier(db_session, supplier.id, request)
        
        assert updated.contact_person == "New Contact"
        assert updated.phone_number == "+251922345678"

    def test_delete_supplier(self, db_session, supplier):
        """Test soft deleting a supplier."""
        supplier_id = supplier.id
        SupplierService.delete_supplier(db_session, supplier_id)
        
        with pytest.raises(ResourceNotFoundError):
            SupplierService.get_supplier(db_session, supplier_id)

    def test_add_supplier_product_success(self, db_session, supplier, product):
        """Test adding a product to supplier catalog."""
        request = SupplierProductRequest(
            product_id=product.id,
            supplier_product_code="SUPP-001",
            unit_price=100.0,
            minimum_order_quantity=10.0,
            lead_time_days=5,
            is_available=True,
        )
        
        supp_product = SupplierService.add_supplier_product(
            db_session, supplier.id, request
        )
        
        assert supp_product.supplier_id == supplier.id
        assert supp_product.product_id == product.id
        assert supp_product.unit_price == 100.0

    def test_rate_supplier_valid(self, db_session, supplier):
        """Test rating a supplier with valid score."""
        updated = SupplierService.rate_supplier(db_session, supplier.id, 5)
        
        assert updated.rating == 5

    def test_rate_supplier_invalid_score(self, db_session, supplier):
        """Test that invalid rating scores are rejected."""
        with pytest.raises(ValidationError):
            SupplierService.rate_supplier(db_session, supplier.id, 10)

    def test_get_supplier_performance(self, db_session, supplier):
        """Test retrieving supplier performance."""
        performance = SupplierService.get_supplier_performance(db_session, supplier.id)
        
        assert performance.supplier_id == supplier.id


class TestPurchaseOrderService:
    """Test suite for PurchaseOrderService."""

    def test_create_purchase_order_success(
        self, db_session, supplier, district, season
    ):
        """Test successful purchase order creation."""
        request = PurchaseOrderCreateRequest(
            supplier_id=supplier.id,
            district_id=district.id,
            season_id=season.id,
            expected_delivery_date=date.today() + timedelta(days=10),
            notes="Test order",
        )
        
        order = PurchaseOrderService.create_purchase_order(db_session, 1, request)
        
        assert order.id is not None
        assert order.supplier_id == supplier.id
        assert order.status == "DRAFT"
        assert order.order_number is not None

    def test_get_purchase_order_success(self, db_session, purchase_order):
        """Test retrieving a purchase order."""
        retrieved = PurchaseOrderService.get_purchase_order(db_session, purchase_order.id)
        
        assert retrieved.id == purchase_order.id
        assert retrieved.supplier_id == purchase_order.supplier_id

    def test_get_purchase_order_not_found(self, db_session):
        """Test retrieving non-existent purchase order."""
        with pytest.raises(ResourceNotFoundError):
            PurchaseOrderService.get_purchase_order(db_session, 99999)

    def test_list_purchase_orders(self, db_session, purchase_order):
        """Test listing purchase orders."""
        orders, total = PurchaseOrderService.list_purchase_orders(
            db_session, skip=0, limit=10
        )
        
        assert total >= 1
        assert len(orders) >= 1

    def test_list_purchase_orders_by_status(self, db_session, purchase_order):
        """Test filtering purchase orders by status."""
        orders, total = PurchaseOrderService.list_purchase_orders(
            db_session, skip=0, limit=10, status="DRAFT"
        )
        
        assert total >= 1
        assert all(o.status == "DRAFT" for o in orders)

    def test_add_order_item_success(
        self, db_session, purchase_order, supplier, product
    ):
        """Test adding an item to a purchase order."""
        # Ensure supplier has the product
        supp_product = SupplierProduct(
            supplier_id=supplier.id,
            product_id=product.id,
            unit_price=100.0,
            is_available=True,
        )
        db_session.add(supp_product)
        db_session.flush()
        
        request = PurchaseOrderItemRequest(
            product_id=product.id,
            quantity=50.0,
            unit_price=100.0,
        )
        
        item = PurchaseOrderService.add_order_item(
            db_session, purchase_order.id, request
        )
        
        assert item.order_id == purchase_order.id
        assert item.product_id == product.id
        assert item.quantity == 50.0

    def test_add_order_item_to_non_draft_order(
        self, db_session, purchase_order, product
    ):
        """Test that items cannot be added to non-draft orders."""
        purchase_order.status = "SUBMITTED"
        db_session.commit()
        
        request = PurchaseOrderItemRequest(
            product_id=product.id,
            quantity=50.0,
            unit_price=100.0,
        )
        
        with pytest.raises(OperationNotAllowedError):
            PurchaseOrderService.add_order_item(db_session, purchase_order.id, request)

    def test_submit_purchase_order(self, db_session, purchase_order, product):
        """Test submitting a purchase order."""
        # Add an item first
        supp_product = SupplierProduct(
            supplier_id=purchase_order.supplier_id,
            product_id=product.id,
            unit_price=100.0,
            is_available=True,
        )
        db_session.add(supp_product)
        db_session.flush()
        
        item = PurchaseOrderItem(
            order_id=purchase_order.id,
            product_id=product.id,
            quantity=50.0,
            unit_price=100.0,
        )
        db_session.add(item)
        db_session.commit()
        
        # Submit order
        submitted = PurchaseOrderService.submit_order(db_session, purchase_order.id)
        
        assert submitted.status == "SUBMITTED"

    def test_submit_empty_order_fails(self, db_session, purchase_order):
        """Test that empty orders cannot be submitted."""
        with pytest.raises(ValidationError):
            PurchaseOrderService.submit_order(db_session, purchase_order.id)

    def test_confirm_purchase_order(self, db_session, purchase_order, product):
        """Test confirming a purchase order."""
        # Setup order with item
        supp_product = SupplierProduct(
            supplier_id=purchase_order.supplier_id,
            product_id=product.id,
            unit_price=100.0,
            is_available=True,
        )
        db_session.add(supp_product)
        db_session.flush()
        
        item = PurchaseOrderItem(
            order_id=purchase_order.id,
            product_id=product.id,
            quantity=50.0,
            unit_price=100.0,
        )
        db_session.add(item)
        db_session.commit()
        
        # Submit and confirm
        PurchaseOrderService.submit_order(db_session, purchase_order.id)
        confirmed = PurchaseOrderService.confirm_order(db_session, purchase_order.id)
        
        assert confirmed.status == "CONFIRMED"

    def test_mark_as_received(self, db_session, purchase_order):
        """Test marking a confirmed order as received."""
        purchase_order.status = "CONFIRMED"
        db_session.commit()
        
        received = PurchaseOrderService.mark_as_received(db_session, purchase_order.id)
        
        assert received.status == "DELIVERED"

    def test_mark_as_completed(self, db_session, purchase_order):
        """Test marking an order as completed."""
        purchase_order.status = "DELIVERED"
        db_session.commit()
        
        completed = PurchaseOrderService.mark_as_completed(db_session, purchase_order.id)
        
        assert completed.status == "COMPLETED"

    def test_cancel_purchase_order(self, db_session, purchase_order):
        """Test canceling a draft order."""
        order_id = purchase_order.id
        PurchaseOrderService.cancel_purchase_order(db_session, order_id)
        
        with pytest.raises(ResourceNotFoundError):
            PurchaseOrderService.get_purchase_order(db_session, order_id)


class TestPaymentService:
    """Test suite for PaymentService."""

    def test_record_payment_success(self, db_session, purchase_order):
        """Test recording a payment."""
        purchase_order.status = "CONFIRMED"
        purchase_order.total_amount = 5000.0
        db_session.commit()
        
        request = PaymentRecordRequest(
            order_id=purchase_order.id,
            amount=2500.0,
            payment_method="BANK_TRANSFER",
            payment_date=date.today(),
            reference_number="TXN001",
        )
        
        payment = PaymentService.record_payment(db_session, 1, request)
        
        assert payment.order_id == purchase_order.id
        assert payment.amount == 2500.0
        assert payment.status == "UNPAID"

    def test_record_payment_exceeds_order_total(self, db_session, purchase_order):
        """Test that payment cannot exceed order total."""
        purchase_order.status = "CONFIRMED"
        purchase_order.total_amount = 1000.0
        db_session.commit()
        
        request = PaymentRecordRequest(
            order_id=purchase_order.id,
            amount=2000.0,
            payment_method="BANK_TRANSFER",
            payment_date=date.today(),
            reference_number="TXN001",
        )
        
        with pytest.raises(ValidationError):
            PaymentService.record_payment(db_session, 1, request)

    def test_get_payment_history(self, db_session, purchase_order):
        """Test retrieving payment history."""
        purchase_order.status = "CONFIRMED"
        purchase_order.total_amount = 5000.0
        db_session.commit()
        
        # Record multiple payments
        for i in range(2):
            request = PaymentRecordRequest(
                order_id=purchase_order.id,
                amount=2500.0,
                payment_method="BANK_TRANSFER",
                payment_date=date.today(),
                reference_number=f"TXN{i:03d}",
            )
            PaymentService.record_payment(db_session, 1, request)
        
        payments, total_paid, outstanding = PaymentService.get_payment_history(
            db_session, purchase_order.id
        )
        
        assert len(payments) == 2
        assert total_paid == 5000.0
        assert outstanding == 0.0

    def test_calculate_outstanding_balance(self, db_session, purchase_order):
        """Test calculating supplier's outstanding balance."""
        purchase_order.status = "CONFIRMED"
        purchase_order.total_amount = 1000.0
        db_session.commit()
        
        # Record partial payment
        request = PaymentRecordRequest(
            order_id=purchase_order.id,
            amount=400.0,
            payment_method="BANK_TRANSFER",
            payment_date=date.today(),
            reference_number="TXN001",
        )
        PaymentService.record_payment(db_session, 1, request)
        
        balance = PaymentService.calculate_outstanding_balance(
            db_session, purchase_order.supplier_id
        )
        
        assert balance == 600.0

    def test_get_payment_report(self, db_session, purchase_order):
        """Test generating payment report."""
        purchase_order.status = "CONFIRMED"
        purchase_order.total_amount = 1000.0
        db_session.commit()
        
        # Record payment
        request = PaymentRecordRequest(
            order_id=purchase_order.id,
            amount=500.0,
            payment_method="BANK_TRANSFER",
            payment_date=date.today(),
            reference_number="TXN001",
        )
        PaymentService.record_payment(db_session, 1, request)
        
        payments, total_amount, avg_payment = PaymentService.get_payment_report(
            db_session, skip=0, limit=10
        )
        
        assert len(payments) >= 1
        assert total_amount >= 500.0


class TestBudgetService:
    """Test suite for BudgetService."""

    def test_allocate_budget_success(self, db_session, district, season):
        """Test successful budget allocation."""
        request = BudgetAllocationRequest(
            district_id=district.id,
            season_id=season.id,
            category="SEEDS",
            allocated_amount=50000.0,
            notes="Spring planting budget",
        )
        
        budget = BudgetService.allocate_budget(db_session, 1, request)
        
        assert budget.id is not None
        assert budget.district_id == district.id
        assert budget.allocated_amount == 50000.0
        assert budget.status == "PLANNING"

    def test_allocate_budget_duplicate(self, db_session, budget_allocation):
        """Test that duplicate budget allocations are rejected."""
        request = BudgetAllocationRequest(
            district_id=budget_allocation.district_id,
            season_id=budget_allocation.season_id,
            category=budget_allocation.category,
            allocated_amount=50000.0,
        )
        
        with pytest.raises(DuplicateRecordError):
            BudgetService.allocate_budget(db_session, 1, request)

    def test_get_budget_allocation(self, db_session, budget_allocation):
        """Test retrieving budget allocation."""
        budget = BudgetService.get_budget_allocation(db_session, budget_allocation.id)
        
        assert budget.id == budget_allocation.id
        assert budget.allocated_amount == budget_allocation.allocated_amount

    def test_list_budgets(self, db_session, budget_allocation):
        """Test listing budget allocations."""
        budgets, total = BudgetService.list_budgets(db_session, skip=0, limit=10)
        
        assert total >= 1
        assert len(budgets) >= 1

    def test_list_budgets_by_district(self, db_session, budget_allocation):
        """Test filtering budgets by district."""
        budgets, total = BudgetService.list_budgets(
            db_session, skip=0, limit=10, district_id=budget_allocation.district_id
        )
        
        assert total >= 1
        assert all(b.district_id == budget_allocation.district_id for b in budgets)

    def test_update_budget(self, db_session, budget_allocation):
        """Test updating budget allocation."""
        request = BudgetUpdateRequest(
            allocated_amount=60000.0,
            status="ACTIVE",
        )
        
        updated = BudgetService.update_budget(
            db_session, budget_allocation.id, request
        )
        
        assert updated.allocated_amount == 60000.0
        assert updated.status == "ACTIVE"

    def test_check_budget_compliance_compliant(
        self, db_session, budget_allocation, purchase_order
    ):
        """Test checking budget compliance when compliant."""
        budget_allocation.allocated_amount = 10000.0
        purchase_order.total_amount = 5000.0
        purchase_order.budget_id = budget_allocation.id
        db_session.commit()
        
        is_compliant, used, remaining = BudgetService.check_budget_compliance(
            db_session, budget_allocation.id
        )
        
        assert is_compliant is True
        assert used == 5000.0
        assert remaining == 5000.0

    def test_check_budget_compliance_exceeded(
        self, db_session, budget_allocation, purchase_order
    ):
        """Test checking budget compliance when exceeded."""
        budget_allocation.allocated_amount = 1000.0
        purchase_order.total_amount = 5000.0
        purchase_order.budget_id = budget_allocation.id
        db_session.commit()
        
        is_compliant, used, remaining = BudgetService.check_budget_compliance(
            db_session, budget_allocation.id
        )
        
        assert is_compliant is False
        assert used == 5000.0
        assert remaining == -4000.0

    def test_check_budget_compliance_no_expenses(self, db_session, budget_allocation):
        """Test checking budget compliance with no expenses."""
        is_compliant, used, remaining = BudgetService.check_budget_compliance(
            db_session, budget_allocation.id
        )
        
        assert is_compliant is True
        assert used == 0.0
        assert remaining == budget_allocation.allocated_amount


# ===== FIXTURES =====

@pytest.fixture
def region(db_session):
    """Create a test region."""
    from app.models import Region
    region = Region(name="Addis Ababa", code="AA")
    db_session.add(region)
    db_session.commit()
    return region


@pytest.fixture
def supplier(db_session, region):
    """Create a test supplier."""
    supplier = Supplier(
        name="Test Supplier",
        code="TEST-SUP",
        contact_person="Test Contact",
        email="test@supplier.com",
        phone_number="+251911234567",
        address="Test Address",
        city="Test City",
        region_id=region.id,
        rating=3,
        is_active=True,
    )
    db_session.add(supplier)
    db_session.commit()
    return supplier


@pytest.fixture
def product(db_session):
    """Create a test product."""
    product = Product(
        name="Test Product",
        code="TEST-PRD",
        unit="KG",
        is_active=True,
    )
    db_session.add(product)
    db_session.commit()
    return product


@pytest.fixture
def district(db_session, region):
    """Create a test district."""
    district = District(
        name="Test District",
        code="TEST-DIS",
        region_id=region.id,
        is_active=True,
    )
    db_session.add(district)
    db_session.commit()
    return district


@pytest.fixture
def season(db_session):
    """Create a test season."""
    season = Season(
        name="Spring 2024",
        code="SPR2024",
        start_date=date(2024, 3, 1),
        end_date=date(2024, 5, 31),
        is_active=True,
    )
    db_session.add(season)
    db_session.commit()
    return season


@pytest.fixture
def purchase_order(db_session, supplier, district, season):
    """Create a test purchase order."""
    order = PurchaseOrder(
        order_number="PO-2024-001",
        supplier_id=supplier.id,
        district_id=district.id,
        season_id=season.id,
        status="DRAFT",
        expected_delivery_date=date.today() + timedelta(days=10),
        total_amount=0.0,
        created_by=1,
    )
    db_session.add(order)
    db_session.commit()
    return order


@pytest.fixture
def budget_allocation(db_session, district, season):
    """Create a test budget allocation."""
    budget = BudgetAllocation(
        district_id=district.id,
        season_id=season.id,
        category="SEEDS",
        allocated_amount=50000.0,
        status="PLANNING",
        created_by=1,
    )
    db_session.add(budget)
    db_session.commit()
    return budget


@pytest.fixture
def db_session():
    """Provide a database session for tests."""
    from app.database.database import SessionLocal
    db = SessionLocal()
    yield db
    db.close()
