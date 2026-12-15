"""
Purchasing and Supply Chain Models

Supplier management, purchase orders, payments, and budgets.
"""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Float, Text, DateTime, Date, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class Supplier(BaseModel):
    """Supplier information model."""

    __tablename__ = "supplier"

    # Basic information
    name = Column(String(255), nullable=False)
    code = Column(String(20), unique=True, nullable=False, index=True)
    
    # Contact information
    contact_person = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone_number = Column(String(20), nullable=True)
    phone = Column(String(20), nullable=True)
    
    # Location
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    region_id = Column(Integer, ForeignKey("region.id", ondelete="SET NULL"), nullable=True)

    # Rating and status
    rating = Column(Integer, nullable=True)  # 1-5 scale
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    region = relationship("Region", backref="suppliers")
    purchase_orders = relationship("PurchaseOrder", backref="supplier", cascade="all, delete-orphan")
    supplier_products = relationship("SupplierProduct", backref="supplier", cascade="all, delete-orphan")
    performance_records = relationship("SupplierPerformance", backref="supplier", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<Supplier(id={self.id}, code={self.code}, name={self.name})>"


class SupplierProduct(BaseModel):
    """Supplier-Product availability and pricing."""

    __tablename__ = "supplier_product"

    # References
    supplier_id = Column(Integer, ForeignKey("supplier.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("product.id", ondelete="CASCADE"), nullable=False, index=True)

    # Supplier-specific info
    supplier_product_code = Column(String(50), nullable=True)
    
    # Pricing and availability
    unit_price = Column(Float, nullable=False)
    minimum_order_quantity = Column(Float, nullable=True)
    lead_time_days = Column(Integer, nullable=True)  # Days to deliver
    is_available = Column(Boolean, default=True, nullable=False)

    # Relationships
    product = relationship("Product", backref="supplier_offerings")

    def __repr__(self) -> str:
        """String representation."""
        return f"<SupplierProduct(supplier_id={self.supplier_id}, product_id={self.product_id})>"


class PurchaseOrder(BaseModel):
    """Purchase order records."""

    __tablename__ = "purchase_order"

    # Order identification
    order_number = Column(String(50), unique=True, nullable=False, index=True)
    
    # References
    supplier_id = Column(Integer, ForeignKey("supplier.id", ondelete="RESTRICT"), nullable=False, index=True)
    district_id = Column(Integer, ForeignKey("district.id", ondelete="RESTRICT"), nullable=True, index=True)
    forecast_id = Column(Integer, ForeignKey("forecast.id", ondelete="SET NULL"), nullable=True)
    season_id = Column(Integer, ForeignKey("season.id", ondelete="RESTRICT"), nullable=True, index=True)

    # Dates
    order_date = Column(Date, nullable=False, default=datetime.today)
    expected_delivery_date = Column(Date, nullable=True)
    delivery_date = Column(Date, nullable=True)

    # Financial
    total_amount = Column(Float, nullable=False)

    # Status
    status = Column(String(20), nullable=False, default="DRAFT")  # DRAFT, SUBMITTED, CONFIRMED, DELIVERED, COMPLETED
    payment_status = Column(String(20), nullable=False, default="UNPAID")  # UNPAID, PARTIAL, PAID

    # Notes
    notes = Column(Text, nullable=True)

    # Relationships
    district = relationship("District", backref="purchase_orders")
    forecast = relationship("Forecast", backref="purchase_orders")
    season = relationship("Season", backref="purchase_orders")
    items = relationship("PurchaseOrderItem", backref="purchase_order", cascade="all, delete-orphan")
    payments = relationship("SupplierPayment", backref="purchase_order", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<PurchaseOrder(id={self.id}, order_number={self.order_number}, status={self.status})>"


class PurchaseOrderItem(BaseModel):
    """Line items in purchase orders."""

    __tablename__ = "purchase_order_item"

    # References
    order_id = Column(Integer, ForeignKey("purchase_order.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("product.id", ondelete="RESTRICT"), nullable=False)

    # Quantities
    quantity_ordered = Column(Float, nullable=False)
    quantity_received = Column(Float, nullable=True, default=0.0)

    # Pricing
    unit_price = Column(Float, nullable=False)
    total_price = Column(Float, nullable=False)  # quantity_ordered * unit_price

    # Status
    status = Column(String(20), nullable=False, default="PENDING")  # PENDING, PARTIAL, RECEIVED, CANCELLED

    # Relationships
    product = relationship("Product", backref="purchase_order_items")

    def __repr__(self) -> str:
        """String representation."""
        return f"<PurchaseOrderItem(id={self.id}, product_id={self.product_id}, qty={self.quantity_ordered})>"


class SupplierPayment(BaseModel):
    """Payment records for suppliers."""

    __tablename__ = "supplier_payment"

    # Reference
    order_id = Column(Integer, ForeignKey("purchase_order.id", ondelete="CASCADE"), nullable=False, index=True)

    # Payment details
    payment_date = Column(Date, nullable=False, default=datetime.today)
    amount = Column(Float, nullable=False)
    payment_method = Column(String(20), nullable=False)  # CASH, BANK_TRANSFER, CHEQUE, MOBILE_MONEY
    reference_number = Column(String(100), nullable=True)

    # Status
    status = Column(String(20), nullable=False, default="PENDING")  # PENDING, COMPLETED, FAILED

    def __repr__(self) -> str:
        """String representation."""
        return f"<SupplierPayment(id={self.id}, order_id={self.order_id}, amount={self.amount})>"


class SupplierPerformance(BaseModel):
    """Supplier performance evaluation records."""

    __tablename__ = "supplier_performance"

    # Reference
    supplier_id = Column(Integer, ForeignKey("supplier.id", ondelete="CASCADE"), nullable=False, index=True)

    # Evaluation date
    evaluation_date = Column(Date, nullable=False, default=datetime.today)

    # Performance metrics (0-100 or 1-10)
    on_time_delivery_percentage = Column(Float, nullable=True)
    quality_score = Column(Float, nullable=True)  # 1-10
    communication_score = Column(Float, nullable=True)  # 1-10
    reliability_score = Column(Float, nullable=True)  # 1-10
    overall_score = Column(Float, nullable=True)  # 1-10

    # Notes
    notes = Column(Text, nullable=True)

    def __repr__(self) -> str:
        """String representation."""
        return f"<SupplierPerformance(supplier_id={self.supplier_id}, overall_score={self.overall_score})>"


class BudgetAllocation(BaseModel):
    """Budget allocation for purchasing."""

    __tablename__ = "budget_allocation"

    # References
    season_id = Column(Integer, ForeignKey("season.id", ondelete="CASCADE"), nullable=False, index=True)
    district_id = Column(Integer, ForeignKey("district.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("product.id", ondelete="SET NULL"), nullable=True)

    # Budget information
    allocated_budget = Column(Float, nullable=False)
    spent_amount = Column(Float, default=0.0, nullable=False)

    # Quantity tracking
    forecast_quantity = Column(Float, nullable=True)
    actual_quantity = Column(Float, nullable=True, default=0.0)

    # Status
    status = Column(String(20), nullable=False, default="PLANNING")  # PLANNING, ACTIVE, REVIEW, CLOSED

    # Relationships
    season = relationship("Season", backref="budget_allocations")
    district = relationship("District", backref="budget_allocations")
    product = relationship("Product", backref="budget_allocations")

    def __repr__(self) -> str:
        """String representation."""
        return f"<BudgetAllocation(season_id={self.season_id}, allocated={self.allocated_budget}, spent={self.spent_amount})>"

