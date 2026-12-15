"""
Inventory Management Models

Warehouse management, stock tracking, expiration management, and inventory adjustments.
"""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Float, Text, DateTime, Date, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class Warehouse(BaseModel):
    """Warehouse storage facility for inventory."""

    __tablename__ = "warehouse"

    # Basic information
    name = Column(String(255), nullable=False)
    code = Column(String(20), unique=True, nullable=False, index=True)
    location = Column(String(255), nullable=False)
    
    # Relationships
    district_id = Column(Integer, ForeignKey("district.id", ondelete="SET NULL"), nullable=True)

    # Capacity
    capacity_tons = Column(Float, nullable=False)  # Total capacity
    current_usage_tons = Column(Float, default=0.0, nullable=False)
    
    # Features
    temperature_controlled = Column(Boolean, default=False, nullable=False)
    humidity_controlled = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    district = relationship("District", backref="warehouses")
    stocks = relationship("InventoryStock", backref="warehouse", cascade="all, delete-orphan")
    transactions = relationship("InventoryTransaction", backref="warehouse", cascade="all, delete-orphan")
    adjustments = relationship("InventoryAdjustment", backref="warehouse", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<Warehouse(id={self.id}, code={self.code}, name={self.name})>"


class InventoryStock(BaseModel):
    """Current stock levels by product and warehouse."""

    __tablename__ = "inventory_stock"

    # References
    product_id = Column(Integer, ForeignKey("product.id", ondelete="CASCADE"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouse.id", ondelete="CASCADE"), nullable=False, index=True)

    # Stock Information
    quantity_in_stock = Column(Float, default=0.0, nullable=False)
    unit_of_measure = Column(String(50), nullable=False)  # KG, TONS, BAGS, UNITS
    
    # Reorder Management
    reorder_point = Column(Float, nullable=False)  # Minimum quantity
    reorder_quantity = Column(Float, nullable=False)  # Quantity to order
    
    # Tracking
    last_stock_check = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    product = relationship("Product", backref="warehouse_stocks")
    transactions = relationship("InventoryTransaction", backref="stock", cascade="all, delete-orphan")
    expiration_batches = relationship("InventoryExpiration", backref="stock", cascade="all, delete-orphan")
    history = relationship("StockLevelHistory", backref="stock", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<InventoryStock(product_id={self.product_id}, warehouse_id={self.warehouse_id}, qty={self.quantity_in_stock})>"


class InventoryTransaction(BaseModel):
    """All inventory movements (in, out, adjustments)."""

    __tablename__ = "inventory_transaction"

    # References
    product_id = Column(Integer, ForeignKey("product.id", ondelete="CASCADE"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouse.id", ondelete="CASCADE"), nullable=False, index=True)
    inventory_stock_id = Column(Integer, ForeignKey("inventory_stock.id", ondelete="CASCADE"), nullable=True)

    # Transaction Details
    transaction_type = Column(String(50), nullable=False, index=True)  # IN, OUT, ADJUST, DAMAGED, EXPIRED, RETURN
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=True)  # Unit cost/value
    total_value = Column(Float, nullable=True)  # Quantity × price
    
    # Reference Information
    reference_id = Column(Integer, nullable=True)  # PO ID, Adjustment ID, etc.
    reference_type = Column(String(50), nullable=True)  # PURCHASE_ORDER, MANUAL, ADJUSTMENT, etc.
    
    # Metadata
    notes = Column(Text, nullable=True)
    recorded_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    # Relationships
    product = relationship("Product", backref="inventory_transactions")
    user = relationship("User", backref="inventory_transactions")

    def __repr__(self) -> str:
        """String representation."""
        return f"<InventoryTransaction(type={self.transaction_type}, qty={self.quantity})>"


class InventoryExpiration(BaseModel):
    """Track product expiration dates and batches."""

    __tablename__ = "inventory_expiration"

    # References
    inventory_stock_id = Column(Integer, ForeignKey("inventory_stock.id", ondelete="CASCADE"), nullable=False, index=True)

    # Batch Information
    batch_number = Column(String(100), nullable=False)
    quantity = Column(Float, nullable=False)
    
    # Expiration Tracking
    expiration_date = Column(Date, nullable=False, index=True)
    alert_days = Column(Integer, default=30, nullable=False)  # Days before expiration to alert
    is_expired = Column(Boolean, default=False, nullable=False)
    expiration_noted_at = Column(DateTime, nullable=True)

    def __repr__(self) -> str:
        """String representation."""
        return f"<InventoryExpiration(batch={self.batch_number}, exp_date={self.expiration_date})>"


class StockLevelHistory(BaseModel):
    """Historical stock level tracking for analytics."""

    __tablename__ = "stock_level_history"

    # References
    inventory_stock_id = Column(Integer, ForeignKey("inventory_stock.id", ondelete="CASCADE"), nullable=False, index=True)

    # Historical Data
    snapshot_date = Column(DateTime, nullable=False, index=True)
    quantity_on_hand = Column(Float, nullable=False)
    value = Column(Float, nullable=True)  # Quantity × unit price
    
    # Metadata
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        """String representation."""
        return f"<StockLevelHistory(qty={self.quantity_on_hand}, date={self.snapshot_date})>"


class InventoryAdjustment(BaseModel):
    """Manual stock adjustments with approval workflow."""

    __tablename__ = "inventory_adjustment"

    # References
    product_id = Column(Integer, ForeignKey("product.id", ondelete="CASCADE"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouse.id", ondelete="CASCADE"), nullable=False)

    # Adjustment Details
    adjustment_type = Column(String(50), nullable=False)  # DAMAGE, LOSS, GAIN, RECOUNT
    quantity = Column(Float, nullable=False)
    reason = Column(Text, nullable=False)
    
    # Workflow Status
    status = Column(String(50), default="DRAFT", nullable=False, index=True)  # DRAFT, PENDING, APPROVED, REJECTED
    
    # Users
    requested_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    approved_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    rejected_reason = Column(Text, nullable=True)
    
    # Timestamps
    approval_date = Column(DateTime, nullable=True)
    rejection_date = Column(DateTime, nullable=True)

    # Relationships
    product = relationship("Product", backref="inventory_adjustments")
    requester = relationship("User", foreign_keys=[requested_by], backref="requested_adjustments")
    approver = relationship("User", foreign_keys=[approved_by], backref="approved_adjustments")

    def __repr__(self) -> str:
        """String representation."""
        return f"<InventoryAdjustment(type={self.adjustment_type}, status={self.status}, qty={self.quantity})>"


class WarehouseCapacity(BaseModel):
    """Track warehouse capacity and utilization."""

    __tablename__ = "warehouse_capacity"

    # References
    warehouse_id = Column(Integer, ForeignKey("warehouse.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Capacity Information
    total_capacity_tons = Column(Float, nullable=False)
    used_capacity_tons = Column(Float, default=0.0, nullable=False)
    
    # Tracking
    last_updated = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_calculated_at = Column(DateTime, nullable=True)

    # Relationships
    warehouse = relationship("Warehouse", backref="capacity_tracker")

    def __repr__(self) -> str:
        """String representation."""
        return f"<WarehouseCapacity(warehouse_id={self.warehouse_id}, used={self.used_capacity_tons}/{self.total_capacity_tons})>"


class InventoryTransactionLog(BaseModel):
    """Audit log for inventory operations."""

    __tablename__ = "inventory_transaction_log"

    # Operation Details
    operation_type = Column(String(50), nullable=False)  # CREATE, UPDATE, DELETE
    entity_type = Column(String(50), nullable=False)  # STOCK, TRANSACTION, EXPIRATION, ADJUSTMENT
    entity_id = Column(Integer, nullable=False)
    
    # Changes
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    
    # User & Timestamp
    user_id = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    performed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", backref="inventory_logs")

    def __repr__(self) -> str:
        """String representation."""
        return f"<InventoryTransactionLog(op={self.operation_type}, entity={self.entity_type})>"
