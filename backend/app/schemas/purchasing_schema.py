"""
Purchasing and Supply Chain Schemas

Pydantic schemas for purchasing API endpoints.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime, date


# ===== Enums =====

class PurchaseOrderStatusEnum(str, Enum):
    """Purchase order status enumeration."""

    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    CONFIRMED = "CONFIRMED"
    DELIVERED = "DELIVERED"
    COMPLETED = "COMPLETED"


class PaymentStatusEnum(str, Enum):
    """Payment status enumeration."""

    UNPAID = "UNPAID"
    PARTIAL = "PARTIAL"
    PAID = "PAID"


class PaymentMethodEnum(str, Enum):
    """Payment method enumeration."""

    CASH = "CASH"
    BANK_TRANSFER = "BANK_TRANSFER"
    CHEQUE = "CHEQUE"
    MOBILE_MONEY = "MOBILE_MONEY"


class OrderItemStatusEnum(str, Enum):
    """Order item status enumeration."""

    PENDING = "PENDING"
    PARTIAL = "PARTIAL"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"


class BudgetStatusEnum(str, Enum):
    """Budget status enumeration."""

    PLANNING = "PLANNING"
    ACTIVE = "ACTIVE"
    REVIEW = "REVIEW"
    CLOSED = "CLOSED"


class SupplierRatingEnum(int, Enum):
    """Supplier rating enumeration."""

    POOR = 1
    FAIR = 2
    GOOD = 3
    VERY_GOOD = 4
    EXCELLENT = 5


# ===== Supplier Schemas =====

class SupplierCreateRequest(BaseModel):
    """Request schema for creating supplier."""

    name: str = Field(..., min_length=1, max_length=255, description="Supplier name")
    code: str = Field(..., min_length=1, max_length=20, description="Unique supplier code")
    contact_person: Optional[str] = Field(None, max_length=255, description="Contact person")
    email: Optional[str] = Field(None, max_length=255, description="Email address")
    phone_number: Optional[str] = Field(None, max_length=20, description="Phone number")
    address: Optional[str] = Field(None, description="Physical address")
    city: Optional[str] = Field(None, max_length=100, description="City")
    region_id: Optional[int] = Field(None, description="Region ID")
    rating: Optional[int] = Field(3, ge=1, le=5, description="Initial rating (1-5)")
    is_active: Optional[bool] = Field(True, description="Active status")

    @validator("name", "code")
    def strip_whitespace(cls, v):
        """Strip whitespace."""
        return v.strip() if v else v


class SupplierUpdateRequest(BaseModel):
    """Request schema for updating supplier."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Supplier name")
    code: Optional[str] = Field(None, min_length=1, max_length=20, description="Supplier code")
    contact_person: Optional[str] = Field(None, max_length=255, description="Contact person")
    email: Optional[str] = Field(None, max_length=255, description="Email address")
    phone_number: Optional[str] = Field(None, max_length=20, description="Phone number")
    address: Optional[str] = Field(None, description="Physical address")
    city: Optional[str] = Field(None, max_length=100, description="City")
    region_id: Optional[int] = Field(None, description="Region ID")
    is_active: Optional[bool] = Field(None, description="Active status")


class SupplierProductRequest(BaseModel):
    """Request schema for linking product to supplier."""

    supplier_id: int = Field(..., description="Supplier ID")
    product_id: int = Field(..., description="Product ID")
    supplier_product_code: Optional[str] = Field(None, max_length=50, description="Supplier's product code")
    unit_price: float = Field(..., gt=0, description="Unit price")
    minimum_order_quantity: Optional[float] = Field(None, gt=0, description="Minimum order qty")
    lead_time_days: Optional[int] = Field(None, ge=0, description="Lead time in days")
    is_available: Optional[bool] = Field(True, description="Availability status")


class SupplierResponse(BaseModel):
    """Response schema for supplier."""

    id: int = Field(..., description="Supplier ID")
    name: str = Field(..., description="Supplier name")
    code: str = Field(..., description="Supplier code")
    contact_person: Optional[str] = Field(None, description="Contact person")
    email: Optional[str] = Field(None, description="Email")
    phone_number: Optional[str] = Field(None, description="Phone")
    city: Optional[str] = Field(None, description="City")
    rating: Optional[int] = Field(None, description="Rating (1-5)")
    is_active: bool = Field(..., description="Active status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class SupplierListResponse(BaseModel):
    """Response schema for listing suppliers."""

    items: List[SupplierResponse] = Field(..., description="Suppliers")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


class SupplierProductResponse(BaseModel):
    """Response schema for supplier product."""

    id: int = Field(..., description="ID")
    supplier_id: int = Field(..., description="Supplier ID")
    product_id: int = Field(..., description="Product ID")
    supplier_product_code: Optional[str] = Field(None, description="Supplier code")
    unit_price: float = Field(..., description="Unit price")
    minimum_order_quantity: Optional[float] = Field(None, description="Minimum qty")
    lead_time_days: Optional[int] = Field(None, description="Lead time")
    is_available: bool = Field(..., description="Available status")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class SupplierRatingRequest(BaseModel):
    """Request schema for submitting a supplier rating."""

    rating: SupplierRatingEnum = Field(..., description="Supplier rating")
    notes: Optional[str] = Field(None, max_length=1000, description="Evaluation notes")


# ===== Purchase Order Schemas =====

class PurchaseOrderItemRequest(BaseModel):
    """Request schema for purchase order item."""

    product_id: int = Field(..., description="Product ID")
    quantity_ordered: float = Field(..., gt=0, description="Quantity")
    unit_price: float = Field(..., gt=0, description="Unit price")

    @validator("unit_price")
    def validate_price(cls, v):
        """Validate price."""
        if v < 0:
            raise ValueError("Unit price cannot be negative")
        return v


class PurchaseOrderCreateRequest(BaseModel):
    """Request schema for creating purchase order."""

    supplier_id: int = Field(..., description="Supplier ID")
    district_id: int = Field(..., description="District ID")
    season_id: int = Field(..., description="Season ID")
    forecast_id: Optional[int] = Field(None, description="Forecast ID (optional)")
    expected_delivery_date: date = Field(..., description="Expected delivery date")
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")


class PurchaseOrderUpdateRequest(BaseModel):
    """Request schema for updating purchase order."""

    expected_delivery_date: Optional[date] = Field(None, description="Expected delivery date")
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")


class PurchaseOrderStatusUpdateRequest(BaseModel):
    """Request schema for updating a purchase order status."""

    status: PurchaseOrderStatusEnum = Field(..., description="New order status")
    notes: Optional[str] = Field(None, max_length=1000, description="Status update notes")


class PurchaseOrderSearchRequest(BaseModel):
    """Request schema for searching purchase orders."""

    supplier_id: Optional[int] = Field(None, description="Supplier ID")
    district_id: Optional[int] = Field(None, description="District ID")
    season_id: Optional[int] = Field(None, description="Season ID")
    status: Optional[PurchaseOrderStatusEnum] = Field(None, description="Order status")


class PurchaseOrderItemResponse(BaseModel):
    """Response schema for order item."""

    id: int = Field(..., description="Item ID")
    order_id: int = Field(..., description="Order ID")
    product_id: int = Field(..., description="Product ID")
    quantity_ordered: float = Field(..., description="Quantity ordered")
    quantity_received: Optional[float] = Field(None, description="Quantity received")
    unit_price: float = Field(..., description="Unit price")
    total_price: float = Field(..., description="Total price")
    status: OrderItemStatusEnum = Field(..., description="Item status")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class PurchaseOrderResponse(BaseModel):
    """Response schema for purchase order."""

    id: int = Field(..., description="Order ID")
    order_number: str = Field(..., description="Order number")
    supplier_id: int = Field(..., description="Supplier ID")
    district_id: int = Field(..., description="District ID")
    season_id: int = Field(..., description="Season ID")
    order_date: date = Field(..., description="Order date")
    expected_delivery_date: date = Field(..., description="Expected delivery date")
    delivery_date: Optional[date] = Field(None, description="Actual delivery date")
    total_amount: float = Field(..., description="Total amount")
    status: PurchaseOrderStatusEnum = Field(..., description="Order status")
    payment_status: PaymentStatusEnum = Field(..., description="Payment status")
    notes: Optional[str] = Field(None, description="Notes")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class PurchaseOrderDetailResponse(BaseModel):
    """Detailed response schema for purchase order."""

    id: int = Field(..., description="Order ID")
    order_number: str = Field(..., description="Order number")
    supplier_id: int = Field(..., description="Supplier ID")
    district_id: int = Field(..., description="District ID")
    season_id: int = Field(..., description="Season ID")
    order_date: date = Field(..., description="Order date")
    expected_delivery_date: date = Field(..., description="Expected delivery")
    delivery_date: Optional[date] = Field(None, description="Actual delivery")
    total_amount: float = Field(..., description="Total amount")
    status: PurchaseOrderStatusEnum = Field(..., description="Order status")
    payment_status: PaymentStatusEnum = Field(..., description="Payment status")
    items: List[PurchaseOrderItemResponse] = Field(..., description="Line items")
    notes: Optional[str] = Field(None, description="Notes")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class PurchaseOrderListResponse(BaseModel):
    """Response schema for listing purchase orders."""

    items: List[PurchaseOrderResponse] = Field(..., description="Orders")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


# ===== Payment Schemas =====

class PaymentRecordRequest(BaseModel):
    """Request schema for recording payment."""

    order_id: int = Field(..., description="Order ID")
    amount: float = Field(..., gt=0, description="Payment amount")
    payment_method: PaymentMethodEnum = Field(..., description="Payment method")
    reference_number: Optional[str] = Field(None, max_length=100, description="Reference")


class PaymentResponse(BaseModel):
    """Response schema for payment."""

    id: int = Field(..., description="Payment ID")
    order_id: int = Field(..., description="Order ID")
    payment_date: date = Field(..., description="Payment date")
    amount: float = Field(..., description="Payment amount")
    payment_method: PaymentMethodEnum = Field(..., description="Payment method")
    reference_number: Optional[str] = Field(None, description="Reference")
    status: str = Field(..., description="Payment status")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class PaymentHistoryResponse(BaseModel):
    """Response schema for payment history."""

    items: List[PaymentResponse] = Field(..., description="Payments")
    total: int = Field(..., description="Total payments")
    total_paid: float = Field(..., description="Total amount paid")
    outstanding_balance: float = Field(..., description="Outstanding balance")


SupplierPaymentResponse = PaymentResponse


class PaymentReportResponse(BaseModel):
    """Response schema for a purchasing payment report."""

    total_paid: float = Field(..., description="Total payments")
    outstanding_balance: float = Field(..., description="Outstanding balance")
    payment_count: int = Field(..., description="Payment record count")
    by_method: Dict[str, float] = Field(default_factory=dict, description="Payments by method")


# ===== Budget Schemas =====

class BudgetAllocationRequest(BaseModel):
    """Request schema for budget allocation."""

    season_id: int = Field(..., description="Season ID")
    district_id: int = Field(..., description="District ID")
    product_id: Optional[int] = Field(None, description="Product ID (optional)")
    allocated_budget: float = Field(..., gt=0, description="Allocated budget")
    forecast_quantity: Optional[float] = Field(None, gt=0, description="Forecasted quantity")


class BudgetUpdateRequest(BaseModel):
    """Request schema for updating budget allocation."""

    allocated_budget: Optional[float] = Field(None, gt=0, description="Allocated budget")
    forecast_quantity: Optional[float] = Field(None, gt=0, description="Forecast quantity")
    status: Optional[BudgetStatusEnum] = Field(None, description="Budget status")


class BudgetAllocationResponse(BaseModel):
    """Response schema for budget allocation."""

    id: int = Field(..., description="Allocation ID")
    season_id: int = Field(..., description="Season ID")
    district_id: int = Field(..., description="District ID")
    product_id: Optional[int] = Field(None, description="Product ID")
    allocated_budget: float = Field(..., description="Allocated budget")
    spent_amount: float = Field(..., description="Amount spent")
    forecast_quantity: Optional[float] = Field(None, description="Forecasted qty")
    actual_quantity: Optional[float] = Field(None, description="Actual qty")
    status: BudgetStatusEnum = Field(..., description="Budget status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Update timestamp")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class BudgetStatusResponse(BaseModel):
    """Response schema for budget status."""

    allocation_id: int = Field(..., description="Allocation ID")
    allocated_budget: float = Field(..., description="Allocated amount")
    spent_amount: float = Field(..., description="Spent amount")
    remaining: float = Field(..., description="Remaining budget")
    percentage_used: float = Field(..., description="Percentage used (%)")
    is_compliant: bool = Field(..., description="Within budget")


BudgetComplianceResponse = BudgetStatusResponse


class BudgetReportResponse(BaseModel):
    """Response schema for a budget report."""

    total_allocated: float = Field(..., description="Total allocated budget")
    total_spent: float = Field(..., description="Total spent budget")
    remaining: float = Field(..., description="Remaining budget")
    allocation_count: int = Field(..., description="Allocation count")


class BudgetListResponse(BaseModel):
    """Response schema for listing budget allocations."""

    items: List[BudgetAllocationResponse] = Field(..., description="Allocations")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Records skipped")
    limit: int = Field(..., description="Records returned")


# ===== Performance Schemas =====

class SupplierPerformanceResponse(BaseModel):
    """Response schema for supplier performance."""

    id: int = Field(..., description="Performance record ID")
    supplier_id: int = Field(..., description="Supplier ID")
    evaluation_date: date = Field(..., description="Evaluation date")
    on_time_delivery_percentage: Optional[float] = Field(None, description="On-time %")
    quality_score: Optional[float] = Field(None, description="Quality (1-10)")
    communication_score: Optional[float] = Field(None, description="Communication (1-10)")
    reliability_score: Optional[float] = Field(None, description="Reliability (1-10)")
    overall_score: Optional[float] = Field(None, description="Overall (1-10)")
    notes: Optional[str] = Field(None, description="Notes")

    class Config:
        """Pydantic configuration."""

        from_attributes = True


# ===== Search Schemas =====

class SupplierSearchRequest(BaseModel):
    """Request schema for searching suppliers."""

    search_term: Optional[str] = Field(None, description="Search term")
    is_active: Optional[bool] = Field(None, description="Filter by status")
    skip: int = Field(0, ge=0, description="Records to skip")
    limit: int = Field(20, ge=1, le=100, description="Records to return")


class OrderSearchRequest(BaseModel):
    """Request schema for searching orders."""

    supplier_id: Optional[int] = Field(None, description="Filter by supplier")
    status: Optional[PurchaseOrderStatusEnum] = Field(None, description="Filter by status")
    skip: int = Field(0, ge=0, description="Records to skip")
    limit: int = Field(20, ge=1, le=100, description="Records to return")


class BudgetSearchRequest(BaseModel):
    """Request schema for searching budget allocations."""

    season_id: Optional[int] = Field(None, description="Filter by season")
    district_id: Optional[int] = Field(None, description="Filter by district")
    status: Optional[BudgetStatusEnum] = Field(None, description="Filter by status")
    skip: int = Field(0, ge=0, description="Records to skip")
    limit: int = Field(20, ge=1, le=100, description="Records to return")

