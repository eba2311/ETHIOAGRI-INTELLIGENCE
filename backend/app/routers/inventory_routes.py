"""
Inventory Management Routes

API endpoints for warehouse management, stock tracking, expiration management, and inventory adjustments.
"""

import logging
from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth import verify_token
from app.models import User

from app.services.inventory_service import (
    WarehouseService,
    InventoryService,
    ExpirationService,
    AdjustmentService,
)
from app.schemas.inventory_schema import (
    WarehouseCreateRequest,
    WarehouseUpdateRequest,
    WarehouseResponse,
    WarehouseListResponse,
    WarehouseCapacityResponse,
    InventoryStockUpdateRequest,
    InventoryStockResponse,
    InventoryTransactionRequest,
    InventoryTransactionResponse,
    InventoryTransactionListResponse,
    StockTransferRequest,
    StockTransferResponse,
    ExpirationBatchRequest,
    ExpirationBatchResponse,
    ExpiringItemListResponse,
    InventoryAdjustmentRequest,
    InventoryAdjustmentResponse,
    InventoryAdjustmentListResponse,
    AdjustmentApprovalRequest,
    ReorderPointListResponse,
    ReorderSuggestionListResponse,
    InventorySummaryResponse,
    StockMovementListResponse,
    LowStockAlertListResponse,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
    OperationNotAllowedError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/inventory", tags=["inventory"])


# ===== WAREHOUSE MANAGEMENT ENDPOINTS =====

@router.post(
    "/warehouses/",
    response_model=WarehouseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Warehouse",
    description="Create a new storage warehouse",
)
def create_warehouse(
    request: WarehouseCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Create a new warehouse."""
    try:
        warehouse = WarehouseService.create_warehouse(db, current_user.id, request)
        db.commit()
        return WarehouseResponse.from_orm(warehouse)
    except (ValidationError, DuplicateRecordError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating warehouse: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating warehouse",
        )


@router.get(
    "/warehouses/{warehouse_id}",
    response_model=WarehouseResponse,
    summary="Get Warehouse",
    description="Retrieve warehouse details",
)
def get_warehouse(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get a specific warehouse."""
    try:
        warehouse = WarehouseService.get_warehouse(db, warehouse_id)
        return WarehouseResponse.from_orm(warehouse)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving warehouse: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving warehouse",
        )


@router.get(
    "/warehouses/",
    response_model=WarehouseListResponse,
    summary="List Warehouses",
    description="List all warehouses with pagination",
)
def list_warehouses(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """List warehouses."""
    try:
        warehouses, total = WarehouseService.list_warehouses(
            db, skip=skip, limit=limit, is_active=is_active
        )
        return WarehouseListResponse(
            total=total,
            skip=skip,
            limit=limit,
            warehouses=[WarehouseResponse.from_orm(w) for w in warehouses],
        )
    except Exception as e:
        logger.error(f"Error listing warehouses: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing warehouses",
        )


@router.put(
    "/warehouses/{warehouse_id}",
    response_model=WarehouseResponse,
    summary="Update Warehouse",
    description="Update warehouse details",
)
def update_warehouse(
    warehouse_id: int,
    request: WarehouseUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Update warehouse."""
    try:
        warehouse = WarehouseService.update_warehouse(db, warehouse_id, request)
        db.commit()
        return WarehouseResponse.from_orm(warehouse)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating warehouse: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating warehouse",
        )


@router.delete(
    "/warehouses/{warehouse_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Warehouse",
    description="Delete a warehouse",
)
def delete_warehouse(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Delete warehouse."""
    try:
        WarehouseService.delete_warehouse(db, warehouse_id)
        db.commit()
        return None
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except OperationNotAllowedError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting warehouse: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting warehouse",
        )


@router.get(
    "/warehouses/{warehouse_id}/capacity/",
    response_model=WarehouseCapacityResponse,
    summary="Get Warehouse Capacity",
    description="Get warehouse capacity status",
)
def get_warehouse_capacity(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get warehouse capacity status."""
    try:
        capacity = WarehouseService.get_capacity_status(db, warehouse_id)
        return WarehouseCapacityResponse(**capacity)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting capacity: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting capacity",
        )


@router.get(
    "/warehouses/{warehouse_id}/inventory-value/",
    summary="Get Warehouse Inventory Value",
    description="Get total inventory value for warehouse",
)
def get_warehouse_inventory_value(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get warehouse inventory value."""
    try:
        value = WarehouseService.get_warehouse_inventory_value(db, warehouse_id)
        return {"warehouse_id": warehouse_id, "total_value": value}
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting inventory value: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting inventory value",
        )


# ===== STOCK MANAGEMENT ENDPOINTS =====

@router.get(
    "/stock/{product_id}/warehouse/{warehouse_id}",
    response_model=InventoryStockResponse,
    summary="Get Stock Level",
    description="Get stock level for a product in a warehouse",
)
def get_stock_level(
    product_id: int,
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get stock level."""
    try:
        stock = InventoryService.get_stock_level(db, product_id, warehouse_id)
        return InventoryStockResponse.from_orm(stock)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting stock level: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting stock level",
        )


@router.put(
    "/stock/{stock_id}",
    response_model=InventoryStockResponse,
    summary="Update Stock Quantity",
    description="Update stock quantity",
)
def update_stock_quantity(
    stock_id: int,
    request: InventoryStockUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Update stock quantity."""
    try:
        stock = InventoryService.update_stock_quantity(
            db, stock_id, request.quantity_change, request.reason, current_user.id
        )
        db.commit()
        return InventoryStockResponse.from_orm(stock)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating stock: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating stock",
        )


@router.post(
    "/transfer/",
    response_model=StockTransferResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Transfer Stock",
    description="Transfer stock between warehouses",
)
def transfer_stock(
    request: StockTransferRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Transfer stock between warehouses."""
    try:
        from_stock, to_stock = InventoryService.transfer_stock(
            db, request.product_id, request.from_warehouse_id, request.to_warehouse_id,
            request.quantity, current_user.id
        )
        db.commit()
        return StockTransferResponse(
            product_id=request.product_id,
            from_warehouse_id=request.from_warehouse_id,
            to_warehouse_id=request.to_warehouse_id,
            quantity=request.quantity,
            from_warehouse_quantity=from_stock.quantity_in_stock,
            to_warehouse_quantity=to_stock.quantity_in_stock,
            created_at=from_stock.updated_at,
        )
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error transferring stock: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error transferring stock",
        )


@router.post(
    "/receive-order/{order_id}",
    summary="Receive Purchase Order",
    description="Receive a purchase order and add to inventory",
)
def receive_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Receive purchase order."""
    try:
        stocks = InventoryService.receive_purchase_order(db, order_id, current_user.id)
        db.commit()
        return {
            "order_id": order_id,
            "items_received": len(stocks),
            "message": f"Purchase order received with {len(stocks)} items",
        }
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except OperationNotAllowedError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error receiving order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error receiving order",
        )


@router.post(
    "/issue/",
    response_model=InventoryTransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Issue Stock",
    description="Issue stock from warehouse",
)
def issue_stock(
    request: InventoryTransactionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Issue stock."""
    try:
        transaction = InventoryService.issue_stock(
            db, request.product_id, request.warehouse_id, request.quantity,
            request.notes or "Stock issuance", current_user.id
        )
        db.commit()
        return InventoryTransactionResponse.from_orm(transaction)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error issuing stock: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error issuing stock",
        )


@router.get(
    "/transactions/",
    response_model=InventoryTransactionListResponse,
    summary="Get Transaction History",
    description="Get inventory transaction history",
)
def get_transaction_history(
    product_id: Optional[int] = None,
    warehouse_id: Optional[int] = None,
    days: int = Query(90, ge=1, le=365),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get transaction history."""
    try:
        transactions, total = InventoryService.get_transaction_history(
            db, product_id=product_id, warehouse_id=warehouse_id, days=days,
            skip=skip, limit=limit
        )
        return InventoryTransactionListResponse(
            total=total,
            skip=skip,
            limit=limit,
            transactions=[InventoryTransactionResponse.from_orm(t) for t in transactions],
        )
    except Exception as e:
        logger.error(f"Error getting transaction history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting transaction history",
        )


@router.get(
    "/reorder-points/",
    response_model=ReorderPointListResponse,
    summary="Get Reorder Points",
    description="Get products that need reordering",
)
def get_reorder_points(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get reorder points."""
    try:
        low_stocks = InventoryService.check_reorder_points(db)
        return ReorderPointListResponse(total=len(low_stocks), items=low_stocks)
    except Exception as e:
        logger.error(f"Error getting reorder points: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting reorder points",
        )


@router.get(
    "/reorder-suggestions/",
    response_model=ReorderSuggestionListResponse,
    summary="Get Reorder Suggestions",
    description="Get automatic reorder suggestions",
)
def get_reorder_suggestions(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get reorder suggestions."""
    try:
        suggestions = InventoryService.auto_generate_reorder_suggestions(db)
        return ReorderSuggestionListResponse(total=len(suggestions), suggestions=suggestions)
    except Exception as e:
        logger.error(f"Error generating reorder suggestions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating reorder suggestions",
        )


# ===== EXPIRATION MANAGEMENT ENDPOINTS =====

@router.post(
    "/expiration/batch/",
    response_model=ExpirationBatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Expiration Batch",
    description="Add a product batch with expiration date",
)
def add_expiration_batch(
    request: ExpirationBatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Add expiration batch."""
    try:
        batch = ExpirationService.add_batch(
            db, request.inventory_stock_id, request.batch_number,
            request.expiration_date, request.quantity, request.alert_days
        )
        db.commit()
        return ExpirationBatchResponse.from_orm(batch)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error adding batch: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error adding batch",
        )


@router.get(
    "/expiration/expiring/",
    response_model=ExpiringItemListResponse,
    summary="Get Expiring Items",
    description="Get items nearing expiration",
)
def get_expiring_items(
    days: int = Query(30, ge=1, le=365),
    warehouse_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get expiring items."""
    try:
        items = ExpirationService.get_expiring_items(db, days, warehouse_id)
        return ExpiringItemListResponse(total=len(items), items=items)
    except Exception as e:
        logger.error(f"Error getting expiring items: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting expiring items",
        )


@router.post(
    "/expiration/{expiration_id}/mark-expired/",
    summary="Mark as Expired",
    description="Mark a batch as expired",
)
def mark_as_expired(
    expiration_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Mark batch as expired."""
    try:
        transaction = ExpirationService.mark_expired(db, expiration_id, current_user.id)
        db.commit()
        return {"message": "Batch marked as expired", "transaction_id": transaction.id}
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except OperationNotAllowedError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error marking as expired: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error marking as expired",
        )


@router.put(
    "/expiration/{expiration_id}/extend/",
    response_model=ExpirationBatchResponse,
    summary="Extend Expiration",
    description="Extend expiration date",
)
def extend_expiration(
    expiration_id: int,
    new_expiration_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Extend expiration date."""
    try:
        batch = ExpirationService.extend_expiration(db, expiration_id, new_expiration_date)
        db.commit()
        return ExpirationBatchResponse.from_orm(batch)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error extending expiration: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error extending expiration",
        )


# ===== ADJUSTMENT WORKFLOW ENDPOINTS =====

@router.post(
    "/adjustments/",
    response_model=InventoryAdjustmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Adjustment",
    description="Create an inventory adjustment",
)
def create_adjustment(
    request: InventoryAdjustmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Create adjustment."""
    try:
        adjustment = AdjustmentService.create_adjustment(db, current_user.id, request)
        db.commit()
        return InventoryAdjustmentResponse.from_orm(adjustment)
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating adjustment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating adjustment",
        )


@router.get(
    "/adjustments/{adjustment_id}",
    response_model=InventoryAdjustmentResponse,
    summary="Get Adjustment",
    description="Get adjustment details",
)
def get_adjustment(
    adjustment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get adjustment."""
    try:
        adjustment = AdjustmentService.get_adjustment(db, adjustment_id)
        return InventoryAdjustmentResponse.from_orm(adjustment)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting adjustment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting adjustment",
        )


@router.get(
    "/adjustments/",
    response_model=InventoryAdjustmentListResponse,
    summary="List Adjustments",
    description="List inventory adjustments",
)
def list_adjustments(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """List adjustments."""
    try:
        adjustments, total = AdjustmentService.list_adjustments(
            db, skip, limit, status
        )
        return InventoryAdjustmentListResponse(
            total=total,
            skip=skip,
            limit=limit,
            adjustments=[InventoryAdjustmentResponse.from_orm(a) for a in adjustments],
        )
    except Exception as e:
        logger.error(f"Error listing adjustments: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing adjustments",
        )


@router.post(
    "/adjustments/{adjustment_id}/approve/",
    response_model=InventoryAdjustmentResponse,
    summary="Approve Adjustment",
    description="Approve an inventory adjustment",
)
def approve_adjustment(
    adjustment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Approve adjustment."""
    try:
        adjustment = AdjustmentService.approve_adjustment(
            db, adjustment_id, current_user.id, current_user.id
        )
        db.commit()
        return InventoryAdjustmentResponse.from_orm(adjustment)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except OperationNotAllowedError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error approving adjustment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error approving adjustment",
        )


@router.post(
    "/adjustments/{adjustment_id}/reject/",
    response_model=InventoryAdjustmentResponse,
    summary="Reject Adjustment",
    description="Reject an inventory adjustment",
)
def reject_adjustment(
    adjustment_id: int,
    reason: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Reject adjustment."""
    try:
        adjustment = AdjustmentService.reject_adjustment(db, adjustment_id, reason)
        db.commit()
        return InventoryAdjustmentResponse.from_orm(adjustment)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except OperationNotAllowedError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error rejecting adjustment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error rejecting adjustment",
        )


# ===== REPORTING ENDPOINTS =====

@router.get(
    "/summary/",
    response_model=InventorySummaryResponse,
    summary="Inventory Summary",
    description="Get inventory summary statistics",
)
def get_inventory_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get inventory summary."""
    try:
        # Implement summary calculation
        return {
            "total_warehouses": 0,
            "total_products": 0,
            "total_stock_value": 0,
            "low_stock_items": 0,
            "near_expiration_items": 0,
            "pending_adjustments": 0,
        }
    except Exception as e:
        logger.error(f"Error getting summary: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting summary",
        )


@router.get(
    "/alerts/low-stock/",
    response_model=LowStockAlertListResponse,
    summary="Low Stock Alerts",
    description="Get low stock alerts",
)
def get_low_stock_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get low stock alerts."""
    try:
        low_stocks = InventoryService.check_reorder_points(db)
        
        critical = sum(1 for s in low_stocks if s["current_quantity"] == 0)
        warning = sum(1 for s in low_stocks if s["current_quantity"] > 0 and s["current_quantity"] <= s["reorder_point"])
        
        return LowStockAlertListResponse(
            total=len(low_stocks),
            critical_items=critical,
            warning_items=warning,
            items=[],  # Format items as needed
        )
    except Exception as e:
        logger.error(f"Error getting low stock alerts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error getting low stock alerts",
        )
