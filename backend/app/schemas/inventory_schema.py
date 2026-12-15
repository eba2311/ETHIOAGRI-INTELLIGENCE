"""
Inventory Management Request and Response Schemas

Pydantic models for validating inventory operations.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime, date
from enum import Enum


# ===== ENUMS =====

class InventoryTransactionTypeEnum(str, Enum):
    """Inventory transaction types."""
    IN = "IN"
    OUT = "OUT"
    ADJUST = "ADJUST"
    DAMAGED = "DAMAGED"
    EXPIRED = "EXPIRED"
    RETURN = "RETURN"
    LOSS = "LOSS"


class AdjustmentStatusEnum(str, Enum):
    """Adjustment approval status."""
    DRAFT = "DRAFT"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class AdjustmentTypeEnum(str, Enum):
    """Type of adjustment."""
    DAMAGE = "DAMAGE"
    LOSS = "LOSS"
    GAIN = "GAIN"
    RECOUNT = "RECOUNT"


# ===== WAREHOUSE SCHEMAS =====

class WarehouseCreateRequest(BaseModel):
    """Request to create a warehouse."""
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=20)
    location: str = Field(..., min_length=1, max_length=255)
    district_id: Optional[int] = None
    capacity_tons: float = Field(..., gt=0)
    temperature_controlled: Optional[bool] = False
    humidity_controlled: Optional[bool] = False
    is_active: Optional[bool] = True

    @validator('code')
    def code_uppercase(cls, v):
        return v.upper()


class WarehouseUpdateRequest(BaseModel):
    """Request to update a warehouse."""
    name: Optional[str] = None
    location: Optional[str] = None
    district_id: Optional[int] = None
    capacity_tons: Optional[float] = None
    temperature_controlled: Optional[bool] = None
    humidity_controlled: Optional[bool] = None
    is_active: Optional[bool] = None

    @validator('capacity_tons')
    def capacity_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError('Capacity must be positive')
        return v


class WarehouseResponse(BaseModel):
    """Warehouse response."""
    id: int
    name: str
    code: str
    location: str
    district_id: Optional[int]
    capacity_tons: float
    current_usage_tons: float
    temperature_controlled: bool
    humidity_controlled: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WarehouseListResponse(BaseModel):
    """List of warehouses."""
    total: int
    skip: int
    limit: int
    warehouses: List[WarehouseResponse]


class WarehouseCapacityResponse(BaseModel):
    """Warehouse capacity status."""
    warehouse_id: int
    total_capacity_tons: float
    used_capacity_tons: float
    available_capacity_tons: float
    capacity_percentage: float
    is_at_capacity: bool


# ===== INVENTORY STOCK SCHEMAS =====

class InventoryStockUpdateRequest(BaseModel):
    """Request to update inventory stock."""
    quantity_change: float
    reason: str = Field(..., min_length=1)


class InventoryStockResponse(BaseModel):
    """Inventory stock response."""
    id: int
    product_id: int
    warehouse_id: int
    quantity_in_stock: float
    unit_of_measure: str
    reorder_point: float
    reorder_quantity: float
    last_stock_check: Optional[datetime]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InventoryStockListResponse(BaseModel):
    """List of inventory stocks."""
    total: int
    skip: int
    limit: int
    stocks: List[InventoryStockResponse]


# ===== INVENTORY TRANSACTION SCHEMAS =====

class InventoryTransactionRequest(BaseModel):
    """Request to record an inventory transaction."""
    product_id: int
    warehouse_id: int
    transaction_type: InventoryTransactionTypeEnum
    quantity: float = Field(..., gt=0)
    unit_price: Optional[float] = None
    reference_id: Optional[int] = None
    reference_type: Optional[str] = None
    notes: Optional[str] = None


class InventoryTransactionResponse(BaseModel):
    """Inventory transaction response."""
    id: int
    product_id: int
    warehouse_id: int
    transaction_type: str
    quantity: float
    unit_price: Optional[float]
    total_value: Optional[float]
    reference_id: Optional[int]
    reference_type: Optional[str]
    notes: Optional[str]
    recorded_by: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class InventoryTransactionListResponse(BaseModel):
    """List of inventory transactions."""
    total: int
    skip: int
    limit: int
    transactions: List[InventoryTransactionResponse]


# ===== STOCK TRANSFER SCHEMAS =====

class StockTransferRequest(BaseModel):
    """Request to transfer stock between warehouses."""
    product_id: int
    from_warehouse_id: int
    to_warehouse_id: int
    quantity: float = Field(..., gt=0)


class StockTransferResponse(BaseModel):
    """Response after stock transfer."""
    product_id: int
    from_warehouse_id: int
    to_warehouse_id: int
    quantity: float
    from_warehouse_quantity: float
    to_warehouse_quantity: float
    created_at: datetime


# ===== EXPIRATION BATCH SCHEMAS =====

class ExpirationBatchRequest(BaseModel):
    """Request to add an expiration batch."""
    inventory_stock_id: int
    batch_number: str = Field(..., min_length=1, max_length=100)
    expiration_date: date
    quantity: float = Field(..., gt=0)
    alert_days: int = Field(30, ge=1, le=365)


class ExpirationBatchResponse(BaseModel):
    """Expiration batch response."""
    id: int
    inventory_stock_id: int
    batch_number: str
    expiration_date: date
    quantity: float
    alert_days: int
    is_expired: bool
    expiration_noted_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ExpiringItemResponse(BaseModel):
    """Response for items nearing expiration."""
    batch_id: int
    batch_number: str
    product_id: int
    product_name: str
    warehouse_id: int
    warehouse_name: str
    quantity: float
    expiration_date: date
    days_until_expiration: int
    urgency: str  # CRITICAL, HIGH, MEDIUM


class ExpiringItemListResponse(BaseModel):
    """List of expiring items."""
    total: int
    items: List[ExpiringItemResponse]


# ===== INVENTORY ADJUSTMENT SCHEMAS =====

class InventoryAdjustmentRequest(BaseModel):
    """Request to create an inventory adjustment."""
    product_id: int
    warehouse_id: int
    adjustment_type: AdjustmentTypeEnum
    quantity: float = Field(..., gt=0)
    reason: str = Field(..., min_length=1)


class InventoryAdjustmentResponse(BaseModel):
    """Inventory adjustment response."""
    id: int
    product_id: int
    warehouse_id: int
    adjustment_type: str
    quantity: float
    reason: str
    status: str
    requested_by: Optional[int]
    approved_by: Optional[int]
    approval_date: Optional[datetime]
    rejection_date: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class InventoryAdjustmentListResponse(BaseModel):
    """List of inventory adjustments."""
    total: int
    skip: int
    limit: int
    adjustments: List[InventoryAdjustmentResponse]


class AdjustmentApprovalRequest(BaseModel):
    """Request to approve/reject adjustment."""
    action: str = Field(..., pattern="^(APPROVE|REJECT)$")
    reason: Optional[str] = None


# ===== REORDER SCHEMAS =====

class ReorderPointResponse(BaseModel):
    """Stock needing reorder."""
    product_id: int
    product_name: str
    warehouse_id: int
    warehouse_name: str
    current_quantity: float
    reorder_point: float
    reorder_quantity: float


class ReorderPointListResponse(BaseModel):
    """List of reorder points."""
    total: int
    items: List[ReorderPointResponse]


class ReorderSuggestionResponse(BaseModel):
    """Automatic reorder suggestion."""
    product_id: int
    product_name: str
    warehouse_id: int
    warehouse_name: str
    suggested_quantity: float
    urgency: str  # HIGH, MEDIUM, LOW


class ReorderSuggestionListResponse(BaseModel):
    """List of reorder suggestions."""
    total: int
    suggestions: List[ReorderSuggestionResponse]


# ===== REPORTING SCHEMAS =====

class InventorySummaryResponse(BaseModel):
    """Inventory summary statistics."""
    total_warehouses: int
    total_products: int
    total_stock_value: float
    low_stock_items: int
    near_expiration_items: int
    pending_adjustments: int


class StockValuationResponse(BaseModel):
    """Stock valuation by warehouse."""
    warehouse_id: int
    warehouse_name: str
    total_value: float
    total_quantity: float


class StockValuationListResponse(BaseModel):
    """List of stock valuations."""
    items: List[StockValuationResponse]
    total_value: float


class WarehouseUtilizationResponse(BaseModel):
    """Warehouse utilization statistics."""
    warehouse_id: int
    warehouse_name: str
    total_capacity_tons: float
    used_capacity_tons: float
    available_capacity_tons: float
    utilization_percentage: float


class WarehouseUtilizationListResponse(BaseModel):
    """List of warehouse utilizations."""
    items: List[WarehouseUtilizationResponse]
    average_utilization: float


class StockMovementResponse(BaseModel):
    """Stock movement report."""
    product_id: int
    product_name: str
    warehouse_id: int
    warehouse_name: str
    beginning_balance: float
    total_in: float
    total_out: float
    total_adjustments: float
    ending_balance: float
    movement_days: int


class StockMovementListResponse(BaseModel):
    """List of stock movements."""
    items: List[StockMovementResponse]
    report_period_days: int


class LowStockAlertResponse(BaseModel):
    """Low stock alert."""
    product_id: int
    product_name: str
    warehouse_id: int
    warehouse_name: str
    current_quantity: float
    reorder_point: float
    days_until_stockout: Optional[int]


class LowStockAlertListResponse(BaseModel):
    """List of low stock alerts."""
    total: int
    critical_items: int
    warning_items: int
    items: List[LowStockAlertResponse]


class HistoryResponse(BaseModel):
    """Stock level history entry."""
    id: int
    snapshot_date: datetime
    quantity_on_hand: float
    value: Optional[float]


class HistoryListResponse(BaseModel):
    """List of historical records."""
    stock_id: int
    total: int
    history: List[HistoryResponse]
