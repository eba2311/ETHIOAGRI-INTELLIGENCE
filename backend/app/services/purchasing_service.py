"""
Purchasing and Supply Chain Services

Supplier management, purchase orders, payments, and budgets.
"""

import logging
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import uuid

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
    DuplicateRecordError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)

logger = logging.getLogger(__name__)


class SupplierService:
    """Service for managing suppliers."""

    @staticmethod
    def create_supplier(
        db: Session,
        user_id: int,
        request: SupplierCreateRequest,
    ) -> Supplier:
        """
        Create a new supplier.

        Args:
            db: Database session
            user_id: User creating supplier
            request: Supplier creation request

        Returns:
            Created Supplier instance

        Raises:
            ValidationError: If validation fails
            DuplicateRecordError: If code already exists
        """
        logger.info(f"Creating supplier: {request.name} by user {user_id}")

        # Validate inputs
        if not request.name or not request.name.strip():
            raise ValidationError("Supplier name is required")
        if not request.code or not request.code.strip():
            raise ValidationError("Supplier code is required")

        # Check for duplicate code
        existing = db.query(Supplier).filter(
            and_(
                Supplier.code == request.code.upper(),
                Supplier.deleted_at.is_(None),
            )
        ).first()
        if existing:
            raise DuplicateRecordError(f"Supplier code '{request.code}' already exists")

        try:
            supplier = Supplier(
                name=request.name.strip(),
                code=request.code.upper(),
                contact_person=request.contact_person,
                email=request.email,
                phone_number=request.phone_number,
                address=request.address,
                city=request.city,
                region_id=request.region_id,
                rating=request.rating or 3,
                is_active=request.is_active if request.is_active is not None else True,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(supplier)
            db.commit()
            db.refresh(supplier)
            logger.info(f"Supplier created successfully: {supplier.id}")
            return supplier
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating supplier: {str(e)}")
            raise

    @staticmethod
    def get_supplier(db: Session, supplier_id: int) -> Supplier:
        """
        Get supplier by ID.

        Args:
            db: Database session
            supplier_id: Supplier ID

        Returns:
            Supplier instance

        Raises:
            ResourceNotFoundError: If not found
        """
        supplier = db.query(Supplier).filter(
            and_(
                Supplier.id == supplier_id,
                Supplier.deleted_at.is_(None),
            )
        ).first()

        if not supplier:
            raise ResourceNotFoundError(f"Supplier {supplier_id} not found")

        return supplier

    @staticmethod
    def update_supplier(
        db: Session,
        supplier_id: int,
        user_id: int,
        request: SupplierUpdateRequest,
    ) -> Supplier:
        """
        Update supplier information.

        Args:
            db: Database session
            supplier_id: Supplier ID
            user_id: User making update
            request: Update request

        Returns:
            Updated Supplier

        Raises:
            ResourceNotFoundError: If not found
            DuplicateRecordError: If code already exists
        """
        logger.info(f"Updating supplier {supplier_id}")

        supplier = SupplierService.get_supplier(db, supplier_id)

        # Check for duplicate code if changed
        if request.code and request.code.upper() != supplier.code:
            existing = db.query(Supplier).filter(
                and_(
                    Supplier.code == request.code.upper(),
                    Supplier.id != supplier_id,
                    Supplier.deleted_at.is_(None),
                )
            ).first()
            if existing:
                raise DuplicateRecordError(f"Supplier code '{request.code}' already exists")

        try:
            if request.name:
                supplier.name = request.name.strip()
            if request.code:
                supplier.code = request.code.upper()
            if request.contact_person is not None:
                supplier.contact_person = request.contact_person
            if request.email is not None:
                supplier.email = request.email
            if request.phone_number is not None:
                supplier.phone_number = request.phone_number
            if request.address is not None:
                supplier.address = request.address
            if request.city is not None:
                supplier.city = request.city
            if request.region_id is not None:
                supplier.region_id = request.region_id
            if request.is_active is not None:
                supplier.is_active = request.is_active

            supplier.updated_by = user_id
            supplier.updated_at = datetime.utcnow()

            db.commit()
            db.refresh(supplier)
            logger.info(f"Supplier {supplier_id} updated successfully")
            return supplier
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating supplier: {str(e)}")
            raise

    @staticmethod
    def delete_supplier(db: Session, supplier_id: int) -> None:
        """
        Soft delete supplier.

        Args:
            db: Database session
            supplier_id: Supplier ID

        Raises:
            ResourceNotFoundError: If not found
            OperationNotAllowedError: If has active orders
        """
        logger.info(f"Deleting supplier {supplier_id}")

        supplier = SupplierService.get_supplier(db, supplier_id)

        # Check for active orders
        active_orders = db.query(PurchaseOrder).filter(
            and_(
                PurchaseOrder.supplier_id == supplier_id,
                PurchaseOrder.status.in_(["DRAFT", "SUBMITTED", "CONFIRMED"]),
                PurchaseOrder.deleted_at.is_(None),
            )
        ).count()

        if active_orders > 0:
            raise OperationNotAllowedError(
                f"Cannot delete supplier with {active_orders} active orders"
            )

        try:
            supplier.deleted_at = datetime.utcnow()
            db.commit()
            logger.info(f"Supplier {supplier_id} deleted successfully")
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting supplier: {str(e)}")
            raise

    @staticmethod
    def list_suppliers(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[Supplier], int]:
        """
        List suppliers with pagination.

        Args:
            db: Database session
            skip: Records to skip
            limit: Records to return
            is_active: Filter by status

        Returns:
            Tuple of (suppliers list, total count)
        """
        query = db.query(Supplier).filter(Supplier.deleted_at.is_(None))

        if is_active is not None:
            query = query.filter(Supplier.is_active == is_active)

        total = query.count()
        suppliers = query.offset(skip).limit(limit).all()

        logger.info(f"Listed {len(suppliers)} suppliers (total: {total})")
        return suppliers, total

    @staticmethod
    def search_suppliers(
        db: Session,
        search_term: str,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[Supplier], int]:
        """
        Search suppliers by name or code.

        Args:
            db: Database session
            search_term: Search term
            skip: Records to skip
            limit: Records to return

        Returns:
            Tuple of (suppliers list, total count)
        """
        search_pattern = f"%{search_term.upper()}%"

        query = db.query(Supplier).filter(
            and_(
                Supplier.deleted_at.is_(None),
                or_(
                    Supplier.name.ilike(search_pattern),
                    Supplier.code.ilike(search_pattern),
                    Supplier.contact_person.ilike(search_pattern),
                    Supplier.email.ilike(search_pattern),
                ),
            )
        )

        total = query.count()
        suppliers = query.offset(skip).limit(limit).all()

        logger.info(f"Search found {len(suppliers)} suppliers matching '{search_term}'")
        return suppliers, total

    @staticmethod
    def add_supplier_product(
        db: Session,
        user_id: int,
        request: SupplierProductRequest,
    ) -> SupplierProduct:
        """
        Add product to supplier's portfolio.

        Args:
            db: Database session
            user_id: User adding product
            request: Product request

        Returns:
            Created SupplierProduct

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If supplier/product not found
        """
        logger.info(
            f"Adding product {request.product_id} to supplier {request.supplier_id}"
        )

        # Verify supplier and product exist
        supplier = SupplierService.get_supplier(db, request.supplier_id)
        product = db.query(Product).filter(Product.id == request.product_id).first()
        if not product:
            raise ResourceNotFoundError(f"Product {request.product_id} not found")

        # Check for duplicate
        existing = db.query(SupplierProduct).filter(
            and_(
                SupplierProduct.supplier_id == request.supplier_id,
                SupplierProduct.product_id == request.product_id,
                SupplierProduct.deleted_at.is_(None),
            )
        ).first()
        if existing:
            raise DuplicateRecordError("Product already linked to this supplier")

        try:
            supplier_product = SupplierProduct(
                supplier_id=request.supplier_id,
                product_id=request.product_id,
                supplier_product_code=request.supplier_product_code,
                unit_price=request.unit_price,
                minimum_order_quantity=request.minimum_order_quantity,
                lead_time_days=request.lead_time_days,
                is_available=request.is_available if request.is_available is not None else True,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(supplier_product)
            db.commit()
            db.refresh(supplier_product)
            logger.info(f"Supplier product created successfully: {supplier_product.id}")
            return supplier_product
        except Exception as e:
            db.rollback()
            logger.error(f"Error adding supplier product: {str(e)}")
            raise


class PurchaseOrderService:
    """Service for managing purchase orders."""

    @staticmethod
    def _generate_order_number(db: Session) -> str:
        """Generate unique purchase order number."""
        base_number = f"PO-{datetime.now().strftime('%Y%m%d')}"
        # Find latest number for today
        latest = db.query(PurchaseOrder).filter(
            PurchaseOrder.order_number.like(f"{base_number}%")
        ).order_by(PurchaseOrder.id.desc()).first()

        if latest:
            # Extract sequence number and increment
            seq = int(latest.order_number.split("-")[-1]) + 1
        else:
            seq = 1

        return f"{base_number}-{seq:04d}"

    @staticmethod
    def create_purchase_order(
        db: Session,
        user_id: int,
        request: PurchaseOrderCreateRequest,
    ) -> PurchaseOrder:
        """
        Create a new purchase order.

        Args:
            db: Database session
            user_id: User creating order
            request: Order creation request

        Returns:
            Created PurchaseOrder

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If references not found
        """
        logger.info(
            f"Creating purchase order for supplier {request.supplier_id}"
        )

        # Validate references
        supplier = SupplierService.get_supplier(db, request.supplier_id)
        if not supplier.is_active:
            raise ValidationError("Supplier is not active")

        district = db.query(District).filter(District.id == request.district_id).first()
        if not district:
            raise ResourceNotFoundError(f"District {request.district_id} not found")

        season = db.query(Season).filter(Season.id == request.season_id).first()
        if not season:
            raise ResourceNotFoundError(f"Season {request.season_id} not found")

        try:
            order = PurchaseOrder(
                order_number=PurchaseOrderService._generate_order_number(db),
                supplier_id=request.supplier_id,
                district_id=request.district_id,
                forecast_id=request.forecast_id,
                season_id=request.season_id,
                expected_delivery_date=request.expected_delivery_date,
                total_amount=0.0,  # Will be calculated when items added
                notes=request.notes,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(order)
            db.commit()
            db.refresh(order)
            logger.info(f"Purchase order created: {order.order_number}")
            return order
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating purchase order: {str(e)}")
            raise

    @staticmethod
    def get_purchase_order(db: Session, order_id: int) -> PurchaseOrder:
        """
        Get purchase order by ID.

        Args:
            db: Database session
            order_id: Order ID

        Returns:
            PurchaseOrder instance

        Raises:
            ResourceNotFoundError: If not found
        """
        order = db.query(PurchaseOrder).filter(
            and_(
                PurchaseOrder.id == order_id,
                PurchaseOrder.deleted_at.is_(None),
            )
        ).first()

        if not order:
            raise ResourceNotFoundError(f"Purchase order {order_id} not found")

        return order

    @staticmethod
    def add_order_item(
        db: Session,
        order_id: int,
        user_id: int,
        request: PurchaseOrderItemRequest,
    ) -> PurchaseOrderItem:
        """
        Add line item to purchase order.

        Args:
            db: Database session
            order_id: Order ID
            user_id: User adding item
            request: Item request

        Returns:
            Created PurchaseOrderItem

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If order/product not found
            OperationNotAllowedError: If order status doesn't allow changes
        """
        logger.info(f"Adding item to order {order_id}")

        order = PurchaseOrderService.get_purchase_order(db, order_id)

        # Check order status
        if order.status not in ["DRAFT", "SUBMITTED"]:
            raise OperationNotAllowedError(
                f"Cannot add items to order in {order.status} status"
            )

        # Verify product exists
        product = db.query(Product).filter(Product.id == request.product_id).first()
        if not product:
            raise ResourceNotFoundError(f"Product {request.product_id} not found")

        try:
            item = PurchaseOrderItem(
                order_id=order_id,
                product_id=request.product_id,
                quantity_ordered=request.quantity_ordered,
                unit_price=request.unit_price,
                total_price=request.quantity_ordered * request.unit_price,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(item)

            # Update order total
            order.total_amount = sum(
                item.total_price for item in order.items
            ) + item.total_price

            db.commit()
            db.refresh(item)
            logger.info(f"Order item added: {item.id}")
            return item
        except Exception as e:
            db.rollback()
            logger.error(f"Error adding order item: {str(e)}")
            raise

    @staticmethod
    def list_purchase_orders(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        supplier_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> Tuple[List[PurchaseOrder], int]:
        """
        List purchase orders with filtering.

        Args:
            db: Database session
            skip: Records to skip
            limit: Records to return
            supplier_id: Filter by supplier
            status: Filter by status

        Returns:
            Tuple of (orders list, total count)
        """
        query = db.query(PurchaseOrder).filter(PurchaseOrder.deleted_at.is_(None))

        if supplier_id:
            query = query.filter(PurchaseOrder.supplier_id == supplier_id)
        if status:
            query = query.filter(PurchaseOrder.status == status)

        total = query.count()
        orders = query.offset(skip).limit(limit).all()

        logger.info(f"Listed {len(orders)} orders (total: {total})")
        return orders, total

    @staticmethod
    def submit_order(
        db: Session,
        order_id: int,
        user_id: int,
    ) -> PurchaseOrder:
        """
        Submit purchase order (DRAFT → SUBMITTED).

        Args:
            db: Database session
            order_id: Order ID
            user_id: User submitting

        Returns:
            Updated PurchaseOrder

        Raises:
            ResourceNotFoundError: If not found
            OperationNotAllowedError: If invalid status transition
            ValidationError: If validation fails
        """
        logger.info(f"Submitting order {order_id}")

        order = PurchaseOrderService.get_purchase_order(db, order_id)

        if order.status != "DRAFT":
            raise OperationNotAllowedError(
                f"Cannot submit order in {order.status} status"
            )

        if not order.items:
            raise ValidationError("Cannot submit order without items")

        try:
            order.status = "SUBMITTED"
            order.updated_by = user_id
            order.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(order)
            logger.info(f"Order {order_id} submitted")
            return order
        except Exception as e:
            db.rollback()
            logger.error(f"Error submitting order: {str(e)}")
            raise

    @staticmethod
    def confirm_order(
        db: Session,
        order_id: int,
        user_id: int,
    ) -> PurchaseOrder:
        """
        Confirm purchase order (SUBMITTED → CONFIRMED).

        Args:
            db: Database session
            order_id: Order ID
            user_id: User confirming

        Returns:
            Updated PurchaseOrder

        Raises:
            ResourceNotFoundError: If not found
            OperationNotAllowedError: If invalid status
        """
        logger.info(f"Confirming order {order_id}")

        order = PurchaseOrderService.get_purchase_order(db, order_id)

        if order.status != "SUBMITTED":
            raise OperationNotAllowedError(
                f"Cannot confirm order in {order.status} status"
            )

        try:
            order.status = "CONFIRMED"
            order.updated_by = user_id
            order.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(order)
            logger.info(f"Order {order_id} confirmed")
            return order
        except Exception as e:
            db.rollback()
            logger.error(f"Error confirming order: {str(e)}")
            raise


class PaymentService:
    """Service for payment processing."""

    @staticmethod
    def record_payment(
        db: Session,
        user_id: int,
        request: PaymentRecordRequest,
    ) -> SupplierPayment:
        """
        Record payment for purchase order.

        Args:
            db: Database session
            user_id: User recording payment
            request: Payment request

        Returns:
            Created SupplierPayment

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If order not found
        """
        logger.info(f"Recording payment for order {request.order_id}")

        # Verify order exists
        order = PurchaseOrderService.get_purchase_order(db, request.order_id)

        if request.amount <= 0:
            raise ValidationError("Payment amount must be positive")

        try:
            payment = SupplierPayment(
                order_id=request.order_id,
                amount=request.amount,
                payment_method=request.payment_method,
                reference_number=request.reference_number,
                status="COMPLETED",
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(payment)

            # Update order payment status
            total_paid = sum(
                p.amount for p in order.payments
            ) + request.amount

            if total_paid >= order.total_amount:
                order.payment_status = "PAID"
            elif total_paid > 0:
                order.payment_status = "PARTIAL"

            db.commit()
            db.refresh(payment)
            logger.info(f"Payment recorded: {payment.id}")
            return payment
        except Exception as e:
            db.rollback()
            logger.error(f"Error recording payment: {str(e)}")
            raise

    @staticmethod
    def get_payment_history(
        db: Session,
        order_id: int,
    ) -> List[SupplierPayment]:
        """
        Get payment history for order.

        Args:
            db: Database session
            order_id: Order ID

        Returns:
            List of payments

        Raises:
            ResourceNotFoundError: If order not found
        """
        PurchaseOrderService.get_purchase_order(db, order_id)

        payments = db.query(SupplierPayment).filter(
            and_(
                SupplierPayment.order_id == order_id,
                SupplierPayment.deleted_at.is_(None),
            )
        ).order_by(SupplierPayment.payment_date).all()

        logger.info(f"Retrieved {len(payments)} payments for order {order_id}")
        return payments

    @staticmethod
    def calculate_outstanding_balance(
        db: Session,
        order_id: int,
    ) -> float:
        """
        Calculate outstanding balance for order.

        Args:
            db: Database session
            order_id: Order ID

        Returns:
            Outstanding amount

        Raises:
            ResourceNotFoundError: If order not found
        """
        order = PurchaseOrderService.get_purchase_order(db, order_id)

        total_paid = sum(p.amount for p in order.payments)
        outstanding = order.total_amount - total_paid

        logger.info(
            f"Outstanding balance for order {order_id}: {outstanding}"
        )
        return max(0, outstanding)


class BudgetService:
    """Service for budget management."""

    @staticmethod
    def allocate_budget(
        db: Session,
        user_id: int,
        request: BudgetAllocationRequest,
    ) -> BudgetAllocation:
        """
        Create budget allocation.

        Args:
            db: Database session
            user_id: User creating allocation
            request: Allocation request

        Returns:
            Created BudgetAllocation

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If references not found
        """
        logger.info(
            f"Allocating budget for season {request.season_id}, "
            f"district {request.district_id}"
        )

        # Verify season and district
        season = db.query(Season).filter(Season.id == request.season_id).first()
        if not season:
            raise ResourceNotFoundError(f"Season {request.season_id} not found")

        district = db.query(District).filter(District.id == request.district_id).first()
        if not district:
            raise ResourceNotFoundError(f"District {request.district_id} not found")

        if request.allocated_budget <= 0:
            raise ValidationError("Budget must be positive")

        try:
            allocation = BudgetAllocation(
                season_id=request.season_id,
                district_id=request.district_id,
                product_id=request.product_id,
                allocated_budget=request.allocated_budget,
                forecast_quantity=request.forecast_quantity,
                status="PLANNING",
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(allocation)
            db.commit()
            db.refresh(allocation)
            logger.info(f"Budget allocation created: {allocation.id}")
            return allocation
        except Exception as e:
            db.rollback()
            logger.error(f"Error allocating budget: {str(e)}")
            raise

    @staticmethod
    def get_budget_allocation(db: Session, allocation_id: int) -> BudgetAllocation:
        """
        Get budget allocation by ID.

        Args:
            db: Database session
            allocation_id: Allocation ID

        Returns:
            BudgetAllocation instance

        Raises:
            ResourceNotFoundError: If not found
        """
        allocation = db.query(BudgetAllocation).filter(
            and_(
                BudgetAllocation.id == allocation_id,
                BudgetAllocation.deleted_at.is_(None),
            )
        ).first()

        if not allocation:
            raise ResourceNotFoundError(f"Budget allocation {allocation_id} not found")

        return allocation

    @staticmethod
    def check_budget_compliance(
        db: Session,
        allocation_id: int,
        proposed_spending: float,
    ) -> Dict[str, Any]:
        """
        Check if spending is within budget.

        Args:
            db: Database session
            allocation_id: Allocation ID
            proposed_spending: Amount to spend

        Returns:
            Dict with compliance status

        Raises:
            ResourceNotFoundError: If allocation not found
        """
        allocation = BudgetService.get_budget_allocation(db, allocation_id)

        total_spending = allocation.spent_amount + proposed_spending
        remaining = allocation.allocated_budget - total_spending
        percentage_used = (total_spending / allocation.allocated_budget) * 100

        result = {
            "is_compliant": remaining >= 0,
            "allocated": allocation.allocated_budget,
            "spent": allocation.spent_amount,
            "proposed_spending": proposed_spending,
            "total_would_be": total_spending,
            "remaining": max(0, remaining),
            "percentage_used": percentage_used,
        }

        logger.info(
            f"Budget compliance check for allocation {allocation_id}: "
            f"compliant={result['is_compliant']}"
        )
        return result

