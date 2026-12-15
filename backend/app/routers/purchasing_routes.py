"""
Purchasing and Supply Chain Routes

API endpoints for supplier management, purchase orders, payments, and budgets.
"""

import logging
from typing import Optional, List
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth import verify_token
from app.models import User

from app.services.purchasing_service import (
    SupplierService,
    PurchaseOrderService,
    PaymentService,
    BudgetService,
)
from app.schemas.purchasing_schema import (
    # Supplier schemas
    SupplierCreateRequest,
    SupplierUpdateRequest,
    SupplierResponse,
    SupplierListResponse,
    SupplierSearchRequest,
    SupplierProductRequest,
    SupplierProductResponse,
    SupplierRatingRequest,
    SupplierPerformanceResponse,
    # Purchase Order schemas
    PurchaseOrderCreateRequest,
    PurchaseOrderUpdateRequest,
    PurchaseOrderResponse,
    PurchaseOrderListResponse,
    PurchaseOrderDetailResponse,
    PurchaseOrderItemRequest,
    PurchaseOrderItemResponse,
    PurchaseOrderStatusUpdateRequest,
    PurchaseOrderSearchRequest,
    # Payment schemas
    PaymentRecordRequest,
    SupplierPaymentResponse,
    PaymentHistoryResponse,
    PaymentReportResponse,
    # Budget schemas
    BudgetAllocationRequest,
    BudgetUpdateRequest,
    BudgetAllocationResponse,
    BudgetListResponse,
    BudgetComplianceResponse,
    BudgetReportResponse,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    DuplicateRecordError,
    OperationNotAllowedError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/purchasing", tags=["purchasing"])


# ===== SUPPLIER ENDPOINTS =====

@router.post(
    "/suppliers/",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Supplier",
    description="Create a new supplier",
)
def create_supplier(
    request: SupplierCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Create a new supplier.

    **Example Request:**
    ```json
    {
        "name": "Addis Cereals Ltd",
        "code": "ADD-CRL",
        "contact_person": "Alemayehu Getnet",
        "email": "contact@addiscereals.com",
        "phone_number": "+251911234567",
        "address": "Addis Ababa",
        "city": "Addis Ababa",
        "region_id": 1,
        "rating": 4,
        "is_active": true
    }
    ```

    **Returns:** Created supplier with all details
    """
    try:
        supplier = SupplierService.create_supplier(db, current_user.id, request)
        db.commit()
        return SupplierResponse.from_orm(supplier)
    except (ValidationError, DuplicateRecordError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating supplier: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating supplier",
        )


@router.get(
    "/suppliers/{supplier_id}",
    response_model=SupplierResponse,
    summary="Get Supplier",
    description="Retrieve supplier details",
)
def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get a specific supplier by ID."""
    try:
        supplier = SupplierService.get_supplier(db, supplier_id)
        return SupplierResponse.from_orm(supplier)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving supplier: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving supplier",
        )


@router.get(
    "/suppliers/",
    response_model=SupplierListResponse,
    summary="List Suppliers",
    description="List all suppliers with pagination",
)
def list_suppliers(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """List suppliers with optional filters."""
    try:
        suppliers, total = SupplierService.list_suppliers(
            db, skip=skip, limit=limit, is_active=is_active
        )
        return SupplierListResponse(
            total=total,
            skip=skip,
            limit=limit,
            items=[SupplierResponse.from_orm(s) for s in suppliers],
        )
    except Exception as e:
        logger.error(f"Error listing suppliers: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing suppliers",
        )


@router.post(
    "/suppliers/search/",
    response_model=SupplierListResponse,
    summary="Search Suppliers",
    description="Search suppliers by name or code",
)
def search_suppliers(
    request: SupplierSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Search suppliers by keyword."""
    try:
        suppliers, total = SupplierService.search_suppliers(
            db, request.keyword, skip=request.skip, limit=request.limit
        )
        return SupplierListResponse(
            total=total,
            skip=request.skip,
            limit=request.limit,
            suppliers=[SupplierResponse.from_orm(s) for s in suppliers],
        )
    except Exception as e:
        logger.error(f"Error searching suppliers: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error searching suppliers",
        )


@router.put(
    "/suppliers/{supplier_id}",
    response_model=SupplierResponse,
    summary="Update Supplier",
    description="Update supplier details",
)
def update_supplier(
    supplier_id: int,
    request: SupplierUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Update supplier details."""
    try:
        supplier = SupplierService.update_supplier(db, supplier_id, request)
        db.commit()
        return SupplierResponse.from_orm(supplier)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, DuplicateRecordError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating supplier: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating supplier",
        )


@router.delete(
    "/suppliers/{supplier_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Supplier",
    description="Soft delete a supplier",
)
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Soft delete a supplier."""
    try:
        SupplierService.delete_supplier(db, supplier_id)
        db.commit()
        return None
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting supplier: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting supplier",
        )


@router.post(
    "/suppliers/{supplier_id}/products/",
    response_model=SupplierProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Supplier Product",
    description="Add a product to supplier's catalog",
)
def add_supplier_product(
    supplier_id: int,
    request: SupplierProductRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Add a product to supplier's available offerings."""
    try:
        product = SupplierService.add_supplier_product(db, supplier_id, request)
        db.commit()
        return SupplierProductResponse.from_orm(product)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, DuplicateRecordError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error adding supplier product: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error adding supplier product",
        )


@router.put(
    "/suppliers/{supplier_id}/products/{product_id}",
    response_model=SupplierProductResponse,
    summary="Update Supplier Product",
    description="Update supplier product pricing and availability",
)
def update_supplier_product(
    supplier_id: int,
    product_id: int,
    request: SupplierProductRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Update supplier product details."""
    try:
        product = SupplierService.update_supplier_product(
            db, supplier_id, product_id, request
        )
        db.commit()
        return SupplierProductResponse.from_orm(product)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating supplier product: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating supplier product",
        )


@router.get(
    "/suppliers/{supplier_id}/products/",
    response_model=List[SupplierProductResponse],
    summary="List Supplier Products",
    description="Get all products available from a supplier",
)
def list_supplier_products(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """List all products available from a supplier."""
    try:
        products = SupplierService.list_supplier_products(db, supplier_id)
        return [SupplierProductResponse.from_orm(p) for p in products]
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error listing supplier products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing supplier products",
        )


@router.post(
    "/suppliers/{supplier_id}/rate/",
    response_model=SupplierResponse,
    summary="Rate Supplier",
    description="Rate a supplier's performance",
)
def rate_supplier(
    supplier_id: int,
    request: SupplierRatingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Rate a supplier (1-5 scale)."""
    try:
        supplier = SupplierService.rate_supplier(db, supplier_id, request.rating)
        db.commit()
        return SupplierResponse.from_orm(supplier)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error rating supplier: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error rating supplier",
        )


@router.get(
    "/suppliers/{supplier_id}/performance/",
    response_model=SupplierPerformanceResponse,
    summary="Get Supplier Performance",
    description="Get performance metrics for a supplier",
)
def get_supplier_performance(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get supplier performance metrics."""
    try:
        performance = SupplierService.get_supplier_performance(db, supplier_id)
        return SupplierPerformanceResponse.from_orm(performance)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving supplier performance: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving supplier performance",
        )


# ===== PURCHASE ORDER ENDPOINTS =====

@router.post(
    "/orders/",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Purchase Order",
    description="Create a new purchase order",
)
def create_purchase_order(
    request: PurchaseOrderCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Create a new purchase order.

    **Example Request:**
    ```json
    {
        "supplier_id": 1,
        "district_id": 1,
        "season_id": 1,
        "expected_delivery_date": "2024-02-15",
        "notes": "Required for spring planting"
    }
    ```

    **Returns:** Created purchase order
    """
    try:
        order = PurchaseOrderService.create_purchase_order(
            db, current_user.id, request
        )
        db.commit()
        return PurchaseOrderResponse.from_orm(order)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating purchase order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating purchase order",
        )


@router.get(
    "/orders/{order_id}",
    response_model=PurchaseOrderDetailResponse,
    summary="Get Purchase Order",
    description="Retrieve purchase order details with items",
)
def get_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get a specific purchase order with all items."""
    try:
        order = PurchaseOrderService.get_purchase_order(db, order_id)
        return PurchaseOrderDetailResponse.from_orm(order)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving purchase order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving purchase order",
        )


@router.get(
    "/orders/",
    response_model=PurchaseOrderListResponse,
    summary="List Purchase Orders",
    description="List purchase orders with pagination and filters",
)
def list_purchase_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    supplier_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """List purchase orders with optional filters."""
    try:
        orders, total = PurchaseOrderService.list_purchase_orders(
            db, skip=skip, limit=limit, status=status, supplier_id=supplier_id
        )
        return PurchaseOrderListResponse(
            total=total,
            skip=skip,
            limit=limit,
            orders=[PurchaseOrderResponse.from_orm(o) for o in orders],
        )
    except Exception as e:
        logger.error(f"Error listing purchase orders: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing purchase orders",
        )


@router.post(
    "/orders/search/",
    response_model=PurchaseOrderListResponse,
    summary="Search Purchase Orders",
    description="Search purchase orders by order number or supplier",
)
def search_purchase_orders(
    request: PurchaseOrderSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Search purchase orders."""
    try:
        orders, total = PurchaseOrderService.search_purchase_orders(
            db, request.keyword, skip=request.skip, limit=request.limit
        )
        return PurchaseOrderListResponse(
            total=total,
            skip=request.skip,
            limit=request.limit,
            orders=[PurchaseOrderResponse.from_orm(o) for o in orders],
        )
    except Exception as e:
        logger.error(f"Error searching purchase orders: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error searching purchase orders",
        )


@router.put(
    "/orders/{order_id}",
    response_model=PurchaseOrderResponse,
    summary="Update Purchase Order",
    description="Update purchase order (only in DRAFT status)",
)
def update_purchase_order(
    order_id: int,
    request: PurchaseOrderUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Update purchase order details."""
    try:
        order = PurchaseOrderService.update_purchase_order(db, order_id, request)
        db.commit()
        return PurchaseOrderResponse.from_orm(order)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating purchase order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating purchase order",
        )


@router.delete(
    "/orders/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancel Purchase Order",
    description="Cancel a purchase order",
)
def cancel_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Cancel a purchase order."""
    try:
        PurchaseOrderService.cancel_purchase_order(db, order_id)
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
        logger.error(f"Error canceling purchase order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error canceling purchase order",
        )


# ===== PURCHASE ORDER ITEM ENDPOINTS =====

@router.post(
    "/orders/{order_id}/items/",
    response_model=PurchaseOrderItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Order Item",
    description="Add an item to a purchase order",
)
def add_order_item(
    order_id: int,
    request: PurchaseOrderItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Add an item to a purchase order."""
    try:
        item = PurchaseOrderService.add_order_item(db, order_id, request)
        db.commit()
        return PurchaseOrderItemResponse.from_orm(item)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error adding order item: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error adding order item",
        )


@router.put(
    "/orders/{order_id}/items/{item_id}",
    response_model=PurchaseOrderItemResponse,
    summary="Update Order Item",
    description="Update an order item",
)
def update_order_item(
    order_id: int,
    item_id: int,
    request: PurchaseOrderItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Update an order item."""
    try:
        item = PurchaseOrderService.update_order_item(db, order_id, item_id, request)
        db.commit()
        return PurchaseOrderItemResponse.from_orm(item)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating order item: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating order item",
        )


@router.delete(
    "/orders/{order_id}/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove Order Item",
    description="Remove an item from a purchase order",
)
def remove_order_item(
    order_id: int,
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Remove an item from a purchase order."""
    try:
        PurchaseOrderService.remove_order_item(db, order_id, item_id)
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
        logger.error(f"Error removing order item: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error removing order item",
        )


# ===== PURCHASE ORDER STATUS ENDPOINTS =====

@router.post(
    "/orders/{order_id}/submit/",
    response_model=PurchaseOrderResponse,
    summary="Submit Purchase Order",
    description="Submit purchase order for approval",
)
def submit_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Submit a draft purchase order for approval."""
    try:
        order = PurchaseOrderService.submit_order(db, order_id)
        db.commit()
        return PurchaseOrderResponse.from_orm(order)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error submitting purchase order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error submitting purchase order",
        )


@router.post(
    "/orders/{order_id}/confirm/",
    response_model=PurchaseOrderResponse,
    summary="Confirm Purchase Order",
    description="Confirm purchase order (approve)",
)
def confirm_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Confirm a submitted purchase order."""
    try:
        order = PurchaseOrderService.confirm_order(db, order_id)
        db.commit()
        return PurchaseOrderResponse.from_orm(order)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error confirming purchase order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error confirming purchase order",
        )


@router.post(
    "/orders/{order_id}/receive/",
    response_model=PurchaseOrderResponse,
    summary="Mark as Received",
    description="Mark purchase order as received",
)
def receive_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Mark a purchase order as received."""
    try:
        order = PurchaseOrderService.mark_as_received(db, order_id)
        db.commit()
        return PurchaseOrderResponse.from_orm(order)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except OperationNotAllowedError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error marking order as received: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error marking order as received",
        )


@router.post(
    "/orders/{order_id}/complete/",
    response_model=PurchaseOrderResponse,
    summary="Complete Purchase Order",
    description="Mark purchase order as complete",
)
def complete_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Mark a purchase order as complete."""
    try:
        order = PurchaseOrderService.mark_as_completed(db, order_id)
        db.commit()
        return PurchaseOrderResponse.from_orm(order)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except OperationNotAllowedError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error completing purchase order: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error completing purchase order",
        )


# ===== PAYMENT ENDPOINTS =====

@router.post(
    "/payments/",
    response_model=SupplierPaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record Payment",
    description="Record a supplier payment",
)
def record_payment(
    request: PaymentRecordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Record a supplier payment.

    **Example Request:**
    ```json
    {
        "order_id": 1,
        "amount": 5000.00,
        "payment_method": "BANK_TRANSFER",
        "payment_date": "2024-02-15",
        "reference_number": "TXN123456",
        "notes": "Payment for order #PO001"
    }
    ```

    **Returns:** Recorded payment details
    """
    try:
        payment = PaymentService.record_payment(db, current_user.id, request)
        db.commit()
        return SupplierPaymentResponse.from_orm(payment)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording payment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error recording payment",
        )


@router.get(
    "/payments/{payment_id}",
    response_model=SupplierPaymentResponse,
    summary="Get Payment",
    description="Retrieve payment details",
)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get a specific payment record."""
    try:
        payment = PaymentService.get_payment(db, payment_id)
        return SupplierPaymentResponse.from_orm(payment)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving payment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving payment",
        )


@router.get(
    "/orders/{order_id}/payments/",
    response_model=PaymentHistoryResponse,
    summary="Get Order Payment History",
    description="Get all payments for a purchase order",
)
def get_order_payment_history(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get payment history for a specific purchase order."""
    try:
        payments, total_paid, outstanding = PaymentService.get_payment_history(
            db, order_id
        )
        return PaymentHistoryResponse(
            order_id=order_id,
            payments=[SupplierPaymentResponse.from_orm(p) for p in payments],
            total_paid=total_paid,
            outstanding_balance=outstanding,
        )
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving payment history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving payment history",
        )


@router.get(
    "/suppliers/{supplier_id}/balance/",
    response_model=dict,
    summary="Get Outstanding Balance",
    description="Get supplier's outstanding balance",
)
def get_supplier_balance(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get outstanding balance for a supplier."""
    try:
        balance = PaymentService.calculate_outstanding_balance(db, supplier_id)
        return {"supplier_id": supplier_id, "outstanding_balance": balance}
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error calculating balance: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error calculating balance",
        )


@router.get(
    "/payments/report/",
    response_model=PaymentReportResponse,
    summary="Payment Report",
    description="Generate payment report with filters",
)
def get_payment_report(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    supplier_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Generate a payment report with optional filters."""
    try:
        payments, total_amount, avg_payment = PaymentService.get_payment_report(
            db, start_date=start_date, end_date=end_date, supplier_id=supplier_id,
            skip=skip, limit=limit
        )
        return PaymentReportResponse(
            payments=[SupplierPaymentResponse.from_orm(p) for p in payments],
            total_amount=total_amount,
            average_payment=avg_payment,
            count=len(payments),
        )
    except Exception as e:
        logger.error(f"Error generating payment report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating payment report",
        )


# ===== BUDGET ENDPOINTS =====

@router.post(
    "/budgets/",
    response_model=BudgetAllocationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Allocate Budget",
    description="Allocate budget to a district for a season",
)
def allocate_budget(
    request: BudgetAllocationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Allocate budget for a district.

    **Example Request:**
    ```json
    {
        "district_id": 1,
        "season_id": 1,
        "category": "SEEDS",
        "allocated_amount": 50000.00,
        "notes": "Budget for spring planting"
    }
    ```

    **Returns:** Budget allocation details
    """
    try:
        budget = BudgetService.allocate_budget(db, current_user.id, request)
        db.commit()
        return BudgetAllocationResponse.from_orm(budget)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, DuplicateRecordError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error allocating budget: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error allocating budget",
        )


@router.get(
    "/budgets/{budget_id}",
    response_model=BudgetAllocationResponse,
    summary="Get Budget Allocation",
    description="Retrieve budget allocation details",
)
def get_budget_allocation(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Get a specific budget allocation."""
    try:
        budget = BudgetService.get_budget_allocation(db, budget_id)
        return BudgetAllocationResponse.from_orm(budget)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving budget: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving budget",
        )


@router.get(
    "/budgets/",
    response_model=BudgetListResponse,
    summary="List Budget Allocations",
    description="List budget allocations with pagination",
)
def list_budgets(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    district_id: Optional[int] = None,
    season_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """List budget allocations with filters."""
    try:
        budgets, total = BudgetService.list_budgets(
            db, skip=skip, limit=limit, district_id=district_id,
            season_id=season_id, status=status
        )
        return BudgetListResponse(
            total=total,
            skip=skip,
            limit=limit,
            budgets=[BudgetAllocationResponse.from_orm(b) for b in budgets],
        )
    except Exception as e:
        logger.error(f"Error listing budgets: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing budgets",
        )


@router.put(
    "/budgets/{budget_id}",
    response_model=BudgetAllocationResponse,
    summary="Update Budget Allocation",
    description="Update budget allocation details",
)
def update_budget(
    budget_id: int,
    request: BudgetUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Update budget allocation."""
    try:
        budget = BudgetService.update_budget(db, budget_id, request)
        db.commit()
        return BudgetAllocationResponse.from_orm(budget)
    except ResourceNotFoundError as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ValidationError, OperationNotAllowedError) as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating budget: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating budget",
        )


@router.post(
    "/budgets/{budget_id}/check-compliance/",
    response_model=BudgetComplianceResponse,
    summary="Check Budget Compliance",
    description="Check if expenses comply with budget allocation",
)
def check_budget_compliance(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Check budget compliance for a specific allocation."""
    try:
        budget = BudgetService.get_budget_allocation(db, budget_id)
        is_compliant, used_amount, remaining = BudgetService.check_budget_compliance(
            db, budget_id
        )
        return BudgetComplianceResponse(
            budget_id=budget_id,
            allocated_amount=budget.allocated_amount,
            used_amount=used_amount,
            remaining_amount=remaining,
            is_compliant=is_compliant,
            compliance_percentage=(used_amount / budget.allocated_amount * 100)
            if budget.allocated_amount > 0 else 0,
        )
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error checking budget compliance: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error checking budget compliance",
        )


@router.get(
    "/budgets/report/",
    response_model=BudgetReportResponse,
    summary="Budget Report",
    description="Generate budget report with compliance status",
)
def get_budget_report(
    district_id: Optional[int] = None,
    season_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Generate a budget report with compliance analysis."""
    try:
        budgets, total = BudgetService.list_budgets(
            db, skip=skip, limit=limit, district_id=district_id, season_id=season_id
        )
        
        budget_details = []
        total_allocated = 0
        total_used = 0
        
        for budget in budgets:
            is_compliant, used, remaining = BudgetService.check_budget_compliance(
                db, budget.id
            )
            budget_details.append({
                "budget_id": budget.id,
                "allocated": budget.allocated_amount,
                "used": used,
                "remaining": remaining,
                "is_compliant": is_compliant,
            })
            total_allocated += budget.allocated_amount
            total_used += used
        
        return BudgetReportResponse(
            budgets=budget_details,
            total_allocated=total_allocated,
            total_used=total_used,
            total_remaining=total_allocated - total_used,
            overall_compliance=(total_used / total_allocated * 100)
            if total_allocated > 0 else 0,
        )
    except Exception as e:
        logger.error(f"Error generating budget report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating budget report",
        )
