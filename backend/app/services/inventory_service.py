"""
Inventory Management Services

Warehouse management, stock tracking, expiration management, and inventory adjustments.
"""

import logging
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import json

from app.models import (
    Warehouse,
    InventoryStock,
    InventoryTransaction,
    InventoryExpiration,
    StockLevelHistory,
    InventoryAdjustment,
    WarehouseCapacity,
    InventoryTransactionLog,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    District,
)
from app.schemas.inventory_schema import (
    WarehouseCreateRequest,
    WarehouseUpdateRequest,
    InventoryStockUpdateRequest,
    InventoryTransactionRequest,
    ExpirationBatchRequest,
    InventoryAdjustmentRequest,
    StockTransferRequest,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
    OperationNotAllowedError,
)

logger = logging.getLogger(__name__)


class WarehouseService:
    """Service for managing warehouses."""

    @staticmethod
    def create_warehouse(
        db: Session,
        user_id: int,
        request: WarehouseCreateRequest,
    ) -> Warehouse:
        """
        Create a new warehouse.

        Args:
            db: Database session
            user_id: User creating warehouse
            request: Warehouse creation request

        Returns:
            Created Warehouse instance

        Raises:
            ValidationError: If validation fails
            DuplicateRecordError: If code already exists
        """
        logger.info(f"Creating warehouse: {request.name} by user {user_id}")

        # Validate inputs
        if not request.name or not request.name.strip():
            raise ValidationError("Warehouse name is required")
        if not request.code or not request.code.strip():
            raise ValidationError("Warehouse code is required")
        if request.capacity_tons <= 0:
            raise ValidationError("Capacity must be positive")

        # Check for duplicate code
        existing = db.query(Warehouse).filter(
            Warehouse.code == request.code.upper()
        ).first()
        if existing:
            raise DuplicateRecordError(f"Warehouse code '{request.code}' already exists")

        try:
            warehouse = Warehouse(
                name=request.name.strip(),
                code=request.code.upper(),
                location=request.location,
                district_id=request.district_id,
                capacity_tons=request.capacity_tons,
                temperature_controlled=request.temperature_controlled or False,
                humidity_controlled=request.humidity_controlled or False,
                is_active=request.is_active if request.is_active is not None else True,
            )
            db.add(warehouse)
            db.flush()

            # Create capacity tracker
            capacity = WarehouseCapacity(
                warehouse_id=warehouse.id,
                total_capacity_tons=request.capacity_tons,
                used_capacity_tons=0.0,
            )
            db.add(capacity)
            db.flush()

            logger.info(f"Warehouse created: {warehouse.id}")
            return warehouse
        except Exception as e:
            logger.error(f"Error creating warehouse: {str(e)}")
            raise

    @staticmethod
    def get_warehouse(db: Session, warehouse_id: int) -> Warehouse:
        """Get a specific warehouse."""
        warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
        if not warehouse:
            raise ResourceNotFoundError(f"Warehouse {warehouse_id} not found")
        return warehouse

    @staticmethod
    def list_warehouses(
        db: Session, skip: int = 0, limit: int = 10, is_active: Optional[bool] = None
    ) -> Tuple[List[Warehouse], int]:
        """List warehouses with pagination and filters."""
        query = db.query(Warehouse)
        
        if is_active is not None:
            query = query.filter(Warehouse.is_active == is_active)
        
        total = query.count()
        warehouses = query.offset(skip).limit(limit).all()
        return warehouses, total

    @staticmethod
    def update_warehouse(
        db: Session, warehouse_id: int, request: WarehouseUpdateRequest
    ) -> Warehouse:
        """Update warehouse details."""
        warehouse = WarehouseService.get_warehouse(db, warehouse_id)
        
        # Update fields
        if request.name:
            warehouse.name = request.name.strip()
        if request.location:
            warehouse.location = request.location
        if request.capacity_tons:
            if request.capacity_tons < warehouse.current_usage_tons:
                raise ValidationError("Cannot reduce capacity below current usage")
            warehouse.capacity_tons = request.capacity_tons
        if request.temperature_controlled is not None:
            warehouse.temperature_controlled = request.temperature_controlled
        if request.is_active is not None:
            warehouse.is_active = request.is_active

        db.flush()
        logger.info(f"Warehouse {warehouse_id} updated")
        return warehouse

    @staticmethod
    def delete_warehouse(db: Session, warehouse_id: int) -> None:
        """Delete a warehouse (only if empty)."""
        warehouse = WarehouseService.get_warehouse(db, warehouse_id)
        
        # Check if warehouse has stock
        stock_count = db.query(InventoryStock).filter(
            InventoryStock.warehouse_id == warehouse_id,
            InventoryStock.quantity_in_stock > 0
        ).count()
        
        if stock_count > 0:
            raise OperationNotAllowedError("Cannot delete warehouse with stock")
        
        db.delete(warehouse)
        logger.info(f"Warehouse {warehouse_id} deleted")

    @staticmethod
    def get_capacity_status(db: Session, warehouse_id: int) -> Dict[str, Any]:
        """Get warehouse capacity status."""
        warehouse = WarehouseService.get_warehouse(db, warehouse_id)
        capacity = db.query(WarehouseCapacity).filter(
            WarehouseCapacity.warehouse_id == warehouse_id
        ).first()
        
        if not capacity:
            raise ResourceNotFoundError("Capacity data not found")
        
        available = capacity.total_capacity_tons - capacity.used_capacity_tons
        percentage = (capacity.used_capacity_tons / capacity.total_capacity_tons * 100) if capacity.total_capacity_tons > 0 else 0
        
        return {
            "warehouse_id": warehouse_id,
            "total_capacity_tons": capacity.total_capacity_tons,
            "used_capacity_tons": capacity.used_capacity_tons,
            "available_capacity_tons": available,
            "capacity_percentage": percentage,
            "is_at_capacity": available <= 0,
        }

    @staticmethod
    def get_warehouse_inventory_value(db: Session, warehouse_id: int) -> float:
        """Get total inventory value for warehouse."""
        total_value = db.query(func.sum(InventoryStock.quantity_in_stock)).filter(
            InventoryStock.warehouse_id == warehouse_id
        ).scalar() or 0
        
        return float(total_value)


class InventoryService:
    """Service for managing inventory operations."""

    @staticmethod
    def get_stock_level(
        db: Session, product_id: int, warehouse_id: int
    ) -> InventoryStock:
        """Get stock level for a product in a warehouse."""
        stock = db.query(InventoryStock).filter(
            and_(
                InventoryStock.product_id == product_id,
                InventoryStock.warehouse_id == warehouse_id,
            )
        ).first()
        
        if not stock:
            raise ResourceNotFoundError(
                f"Stock for product {product_id} in warehouse {warehouse_id} not found"
            )
        return stock

    @staticmethod
    def create_stock_level(
        db: Session, product_id: int, warehouse_id: int, unit_of_measure: str,
        reorder_point: float, reorder_quantity: float
    ) -> InventoryStock:
        """Create a new stock level record."""
        # Check if already exists
        existing = db.query(InventoryStock).filter(
            and_(
                InventoryStock.product_id == product_id,
                InventoryStock.warehouse_id == warehouse_id,
            )
        ).first()
        
        if existing:
            raise DuplicateRecordError("Stock level already exists for this product/warehouse")
        
        stock = InventoryStock(
            product_id=product_id,
            warehouse_id=warehouse_id,
            unit_of_measure=unit_of_measure,
            reorder_point=reorder_point,
            reorder_quantity=reorder_quantity,
            quantity_in_stock=0.0,
        )
        db.add(stock)
        db.flush()
        logger.info(f"Stock level created for product {product_id} in warehouse {warehouse_id}")
        return stock

    @staticmethod
    def update_stock_quantity(
        db: Session, stock_id: int, quantity_change: float, reason: str, user_id: int
    ) -> InventoryStock:
        """Update stock quantity."""
        if quantity_change == 0:
            raise ValidationError("Quantity change cannot be zero")
        
        stock = db.query(InventoryStock).filter(InventoryStock.id == stock_id).first()
        if not stock:
            raise ResourceNotFoundError("Stock not found")
        
        # Check if adjustment would result in negative stock
        new_quantity = stock.quantity_in_stock + quantity_change
        if new_quantity < 0:
            raise ValidationError(f"Insufficient stock. Available: {stock.quantity_in_stock}")
        
        old_quantity = stock.quantity_in_stock
        stock.quantity_in_stock = new_quantity
        stock.last_stock_check = datetime.utcnow()
        db.flush()

        # Record transaction
        transaction = InventoryTransaction(
            product_id=stock.product_id,
            warehouse_id=stock.warehouse_id,
            inventory_stock_id=stock.id,
            transaction_type="ADJUST",
            quantity=abs(quantity_change),
            notes=reason,
            recorded_by=user_id,
        )
        db.add(transaction)
        db.flush()

        logger.info(f"Stock {stock_id} updated: {old_quantity} → {new_quantity}")
        return stock

    @staticmethod
    def transfer_stock(
        db: Session, product_id: int, from_warehouse_id: int, to_warehouse_id: int,
        quantity: float, user_id: int
    ) -> Tuple[InventoryStock, InventoryStock]:
        """Transfer stock between warehouses."""
        if quantity <= 0:
            raise ValidationError("Transfer quantity must be positive")
        
        # Get source stock
        from_stock = db.query(InventoryStock).filter(
            and_(
                InventoryStock.product_id == product_id,
                InventoryStock.warehouse_id == from_warehouse_id,
            )
        ).first()
        if not from_stock:
            raise ResourceNotFoundError("Stock not found in source warehouse")
        
        if from_stock.quantity_in_stock < quantity:
            raise ValidationError(f"Insufficient stock in source warehouse")
        
        # Get destination stock (or create if doesn't exist)
        to_stock = db.query(InventoryStock).filter(
            and_(
                InventoryStock.product_id == product_id,
                InventoryStock.warehouse_id == to_warehouse_id,
            )
        ).first()
        
        if not to_stock:
            # Create new stock level in destination warehouse
            product = db.query(Product).filter(Product.id == product_id).first()
            if not product:
                raise ResourceNotFoundError("Product not found")
            
            to_stock = InventoryStock(
                product_id=product_id,
                warehouse_id=to_warehouse_id,
                unit_of_measure=from_stock.unit_of_measure,
                reorder_point=from_stock.reorder_point,
                reorder_quantity=from_stock.reorder_quantity,
                quantity_in_stock=0.0,
            )
            db.add(to_stock)
            db.flush()
        
        # Perform transfer
        from_stock.quantity_in_stock -= quantity
        to_stock.quantity_in_stock += quantity
        db.flush()

        # Record transactions
        InventoryService._record_transaction(
            db, product_id, from_warehouse_id, "OUT", quantity,
            reference_type="TRANSFER", notes=f"Transfer to warehouse {to_warehouse_id}",
            user_id=user_id
        )
        InventoryService._record_transaction(
            db, product_id, to_warehouse_id, "IN", quantity,
            reference_type="TRANSFER", notes=f"Transfer from warehouse {from_warehouse_id}",
            user_id=user_id
        )

        logger.info(f"Transferred {quantity} of product {product_id} from warehouse {from_warehouse_id} to {to_warehouse_id}")
        return from_stock, to_stock

    @staticmethod
    def receive_purchase_order(
        db: Session, purchase_order_id: int, user_id: int
    ) -> List[InventoryStock]:
        """Receive a purchase order and add to inventory."""
        po = db.query(PurchaseOrder).filter(PurchaseOrder.id == purchase_order_id).first()
        if not po:
            raise ResourceNotFoundError("Purchase order not found")
        
        if po.status not in ["CONFIRMED", "DELIVERED"]:
            raise OperationNotAllowedError("Purchase order must be confirmed before receiving")
        
        # Get or create warehouse for district
        warehouse = db.query(Warehouse).filter(
            and_(
                Warehouse.district_id == po.district_id,
                Warehouse.is_active == True,
            )
        ).first()
        
        if not warehouse:
            raise ResourceNotFoundError("No active warehouse found for this district")
        
        stocks_updated = []
        
        # Add each item to inventory
        for item in po.items:
            stock = db.query(InventoryStock).filter(
                and_(
                    InventoryStock.product_id == item.product_id,
                    InventoryStock.warehouse_id == warehouse.id,
                )
            ).first()
            
            if not stock:
                # Create new stock level
                stock = InventoryStock(
                    product_id=item.product_id,
                    warehouse_id=warehouse.id,
                    unit_of_measure="KG",  # Default unit
                    reorder_point=100,
                    reorder_quantity=1000,
                    quantity_in_stock=0.0,
                )
                db.add(stock)
                db.flush()
            
            # Add to stock
            stock.quantity_in_stock += item.quantity
            stock.last_stock_check = datetime.utcnow()
            db.flush()

            # Record transaction
            InventoryService._record_transaction(
                db, item.product_id, warehouse.id, "IN", item.quantity,
                reference_id=purchase_order_id, reference_type="PURCHASE_ORDER",
                unit_price=item.unit_price, user_id=user_id
            )

            stocks_updated.append(stock)
        
        # Update purchase order status
        po.status = "COMPLETED"
        db.flush()

        logger.info(f"Purchase order {purchase_order_id} received with {len(stocks_updated)} items")
        return stocks_updated

    @staticmethod
    def issue_stock(
        db: Session, product_id: int, warehouse_id: int, quantity: float,
        reference: str, user_id: int
    ) -> InventoryTransaction:
        """Issue stock from warehouse."""
        if quantity <= 0:
            raise ValidationError("Issue quantity must be positive")
        
        stock = db.query(InventoryStock).filter(
            and_(
                InventoryStock.product_id == product_id,
                InventoryStock.warehouse_id == warehouse_id,
            )
        ).first()
        
        if not stock:
            raise ResourceNotFoundError("Stock not found")
        
        if stock.quantity_in_stock < quantity:
            raise ValidationError(f"Insufficient stock. Available: {stock.quantity_in_stock}")
        
        # Reduce stock
        stock.quantity_in_stock -= quantity
        db.flush()

        # Record transaction
        transaction = InventoryService._record_transaction(
            db, product_id, warehouse_id, "OUT", quantity,
            reference_type="ISSUE", notes=f"Issued to: {reference}", user_id=user_id
        )

        logger.info(f"Issued {quantity} of product {product_id} from warehouse {warehouse_id}")
        return transaction

    @staticmethod
    def get_transaction_history(
        db: Session, product_id: Optional[int] = None, warehouse_id: Optional[int] = None,
        days: int = 90, skip: int = 0, limit: int = 50
    ) -> Tuple[List[InventoryTransaction], int]:
        """Get transaction history with optional filters."""
        query = db.query(InventoryTransaction)
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        query = query.filter(InventoryTransaction.created_at >= cutoff_date)
        
        if product_id:
            query = query.filter(InventoryTransaction.product_id == product_id)
        if warehouse_id:
            query = query.filter(InventoryTransaction.warehouse_id == warehouse_id)
        
        total = query.count()
        transactions = query.order_by(InventoryTransaction.created_at.desc()).offset(skip).limit(limit).all()
        
        return transactions, total

    @staticmethod
    def check_reorder_points(db: Session) -> List[Dict[str, Any]]:
        """Check which products need reordering."""
        low_stocks = db.query(InventoryStock).filter(
            InventoryStock.quantity_in_stock <= InventoryStock.reorder_point
        ).all()
        
        results = []
        for stock in low_stocks:
            results.append({
                "product_id": stock.product_id,
                "product_name": stock.product.name if stock.product else "Unknown",
                "warehouse_id": stock.warehouse_id,
                "warehouse_name": stock.warehouse.name if stock.warehouse else "Unknown",
                "current_quantity": stock.quantity_in_stock,
                "reorder_point": stock.reorder_point,
                "reorder_quantity": stock.reorder_quantity,
            })
        
        return results

    @staticmethod
    def auto_generate_reorder_suggestions(
        db: Session, include_forecast: bool = False
    ) -> List[Dict[str, Any]]:
        """Generate automatic reorder suggestions based on current levels."""
        low_stocks = InventoryService.check_reorder_points(db)
        
        suggestions = []
        for stock_info in low_stocks:
            suggestion = {
                "product_id": stock_info["product_id"],
                "product_name": stock_info["product_name"],
                "warehouse_id": stock_info["warehouse_id"],
                "warehouse_name": stock_info["warehouse_name"],
                "suggested_quantity": stock_info["reorder_quantity"],
                "urgency": "HIGH" if stock_info["current_quantity"] == 0 else "MEDIUM",
            }
            suggestions.append(suggestion)
        
        return suggestions

    @staticmethod
    def _record_transaction(
        db: Session, product_id: int, warehouse_id: int, transaction_type: str,
        quantity: float, reference_id: int = None, reference_type: str = None,
        unit_price: float = None, notes: str = None, user_id: int = None
    ) -> InventoryTransaction:
        """Internal method to record an inventory transaction."""
        transaction = InventoryTransaction(
            product_id=product_id,
            warehouse_id=warehouse_id,
            transaction_type=transaction_type,
            quantity=quantity,
            unit_price=unit_price,
            reference_id=reference_id,
            reference_type=reference_type,
            notes=notes,
            recorded_by=user_id,
        )
        db.add(transaction)
        db.flush()
        return transaction


class ExpirationService:
    """Service for managing product expiration."""

    @staticmethod
    def add_batch(
        db: Session, inventory_stock_id: int, batch_number: str,
        expiration_date: date, quantity: float, alert_days: int = 30
    ) -> InventoryExpiration:
        """Add a new expiration batch."""
        if expiration_date <= date.today():
            raise ValidationError("Expiration date must be in the future")
        
        if quantity <= 0:
            raise ValidationError("Batch quantity must be positive")
        
        # Verify stock exists and has sufficient quantity
        stock = db.query(InventoryStock).filter(InventoryStock.id == inventory_stock_id).first()
        if not stock:
            raise ResourceNotFoundError("Stock not found")
        
        # Check if batch quantity exceeds stock
        total_batch_qty = db.query(func.sum(InventoryExpiration.quantity)).filter(
            InventoryExpiration.inventory_stock_id == inventory_stock_id
        ).scalar() or 0
        
        if total_batch_qty + quantity > stock.quantity_in_stock:
            raise ValidationError("Batch quantity exceeds available stock")
        
        batch = InventoryExpiration(
            inventory_stock_id=inventory_stock_id,
            batch_number=batch_number,
            quantity=quantity,
            expiration_date=expiration_date,
            alert_days=alert_days,
        )
        db.add(batch)
        db.flush()
        logger.info(f"Expiration batch {batch_number} created")
        return batch

    @staticmethod
    def get_expiring_items(
        db: Session, days_threshold: int = 30, warehouse_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get items nearing expiration."""
        cutoff_date = date.today() + timedelta(days=days_threshold)
        
        query = db.query(InventoryExpiration).filter(
            and_(
                InventoryExpiration.expiration_date <= cutoff_date,
                InventoryExpiration.expiration_date > date.today(),
                InventoryExpiration.is_expired == False,
            )
        )
        
        if warehouse_id:
            query = query.join(InventoryStock).filter(InventoryStock.warehouse_id == warehouse_id)
        
        batches = query.all()
        
        results = []
        for batch in batches:
            stock = batch.stock
            days_until = (batch.expiration_date - date.today()).days
            results.append({
                "batch_id": batch.id,
                "batch_number": batch.batch_number,
                "product_id": stock.product_id,
                "product_name": stock.product.name if stock.product else "Unknown",
                "warehouse_id": stock.warehouse_id,
                "warehouse_name": stock.warehouse.name if stock.warehouse else "Unknown",
                "quantity": batch.quantity,
                "expiration_date": batch.expiration_date,
                "days_until_expiration": days_until,
                "urgency": "CRITICAL" if days_until <= 7 else "HIGH" if days_until <= 14 else "MEDIUM",
            })
        
        return results

    @staticmethod
    def mark_expired(db: Session, expiration_id: int, user_id: int) -> InventoryTransaction:
        """Mark a batch as expired and adjust inventory."""
        batch = db.query(InventoryExpiration).filter(InventoryExpiration.id == expiration_id).first()
        if not batch:
            raise ResourceNotFoundError("Expiration batch not found")
        
        if batch.is_expired:
            raise OperationNotAllowedError("Batch is already marked as expired")
        
        stock = batch.stock
        
        # Reduce stock quantity
        stock.quantity_in_stock -= batch.quantity
        stock.last_stock_check = datetime.utcnow()
        db.flush()

        # Mark batch as expired
        batch.is_expired = True
        batch.expiration_noted_at = datetime.utcnow()
        db.flush()

        # Record transaction
        transaction = InventoryTransaction(
            product_id=stock.product_id,
            warehouse_id=stock.warehouse_id,
            transaction_type="EXPIRED",
            quantity=batch.quantity,
            notes=f"Expired batch {batch.batch_number}",
            recorded_by=user_id,
        )
        db.add(transaction)
        db.flush()

        logger.info(f"Batch {batch.batch_number} marked as expired")
        return transaction

    @staticmethod
    def extend_expiration(
        db: Session, expiration_id: int, new_expiration_date: date
    ) -> InventoryExpiration:
        """Extend expiration date for a batch."""
        if new_expiration_date <= date.today():
            raise ValidationError("New expiration date must be in the future")
        
        batch = db.query(InventoryExpiration).filter(InventoryExpiration.id == expiration_id).first()
        if not batch:
            raise ResourceNotFoundError("Expiration batch not found")
        
        if batch.is_expired:
            raise OperationNotAllowedError("Cannot extend expired batch")
        
        batch.expiration_date = new_expiration_date
        db.flush()
        logger.info(f"Batch {batch.batch_number} expiration extended to {new_expiration_date}")
        return batch


class AdjustmentService:
    """Service for managing inventory adjustments."""

    @staticmethod
    def create_adjustment(
        db: Session, user_id: int, request: InventoryAdjustmentRequest
    ) -> InventoryAdjustment:
        """Create a new inventory adjustment."""
        if request.quantity <= 0:
            raise ValidationError("Adjustment quantity must be positive")
        
        adjustment = InventoryAdjustment(
            product_id=request.product_id,
            warehouse_id=request.warehouse_id,
            adjustment_type=request.adjustment_type,
            quantity=request.quantity,
            reason=request.reason,
            status="DRAFT",
            requested_by=user_id,
        )
        db.add(adjustment)
        db.flush()
        logger.info(f"Adjustment {adjustment.id} created")
        return adjustment

    @staticmethod
    def get_adjustment(db: Session, adjustment_id: int) -> InventoryAdjustment:
        """Get specific adjustment."""
        adjustment = db.query(InventoryAdjustment).filter(
            InventoryAdjustment.id == adjustment_id
        ).first()
        if not adjustment:
            raise ResourceNotFoundError("Adjustment not found")
        return adjustment

    @staticmethod
    def list_adjustments(
        db: Session, skip: int = 0, limit: int = 10, status: Optional[str] = None
    ) -> Tuple[List[InventoryAdjustment], int]:
        """List adjustments with optional filtering."""
        query = db.query(InventoryAdjustment)
        
        if status:
            query = query.filter(InventoryAdjustment.status == status)
        
        total = query.count()
        adjustments = query.offset(skip).limit(limit).all()
        return adjustments, total

    @staticmethod
    def approve_adjustment(
        db: Session, adjustment_id: int, approver_id: int, user_id: int
    ) -> InventoryAdjustment:
        """Approve an adjustment and apply it to inventory."""
        adjustment = AdjustmentService.get_adjustment(db, adjustment_id)
        
        if adjustment.status != "PENDING":
            raise OperationNotAllowedError("Can only approve pending adjustments")
        
        # Get or create stock level
        stock = db.query(InventoryStock).filter(
            and_(
                InventoryStock.product_id == adjustment.product_id,
                InventoryStock.warehouse_id == adjustment.warehouse_id,
            )
        ).first()
        
        if not stock:
            stock = InventoryStock(
                product_id=adjustment.product_id,
                warehouse_id=adjustment.warehouse_id,
                unit_of_measure="KG",
                reorder_point=100,
                reorder_quantity=1000,
                quantity_in_stock=0.0,
            )
            db.add(stock)
            db.flush()
        
        # Apply adjustment based on type
        if adjustment.adjustment_type in ["GAIN", "DAMAGE"]:
            stock.quantity_in_stock += adjustment.quantity if adjustment.adjustment_type == "GAIN" else -adjustment.quantity
        elif adjustment.adjustment_type in ["LOSS", "RECOUNT"]:
            stock.quantity_in_stock -= adjustment.quantity
        
        db.flush()

        # Update adjustment status
        adjustment.status = "APPROVED"
        adjustment.approved_by = approver_id
        adjustment.approval_date = datetime.utcnow()
        db.flush()

        # Record transaction
        InventoryTransaction(
            product_id=adjustment.product_id,
            warehouse_id=adjustment.warehouse_id,
            transaction_type="ADJUST",
            quantity=adjustment.quantity,
            notes=f"Adjustment approved: {adjustment.reason}",
            recorded_by=user_id,
        )
        db.add(InventoryTransaction)
        db.flush()

        logger.info(f"Adjustment {adjustment_id} approved by user {approver_id}")
        return adjustment

    @staticmethod
    def reject_adjustment(
        db: Session, adjustment_id: int, reason: str
    ) -> InventoryAdjustment:
        """Reject an adjustment."""
        adjustment = AdjustmentService.get_adjustment(db, adjustment_id)
        
        if adjustment.status not in ["DRAFT", "PENDING"]:
            raise OperationNotAllowedError("Can only reject draft or pending adjustments")
        
        adjustment.status = "REJECTED"
        adjustment.rejected_reason = reason
        adjustment.rejection_date = datetime.utcnow()
        db.flush()

        logger.info(f"Adjustment {adjustment_id} rejected")
        return adjustment
