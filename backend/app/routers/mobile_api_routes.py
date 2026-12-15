"""
Mobile API & Access Control Routes — Phase 12

API key management, mobile device registration,
push notification subscriptions, and mobile-optimised endpoints.
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, EmailStr, Field, validator
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth_middleware import verify_token
from app.services.mobile_api_service import APIKeyService, MobileDeviceService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mobile", tags=["Mobile & API Keys"])


# ==================== SCHEMAS ====================

class APIKeyCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    scopes: List[str] = Field(..., min_items=1)
    allowed_ips: Optional[List[str]] = None
    rate_limit_per_minute: int = Field(60, ge=1, le=10000)
    expires_days: Optional[int] = Field(None, gt=0, le=3650)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Mobile App v1",
                "scopes": ["read:dashboard", "read:reports", "read:inventory"],
                "rate_limit_per_minute": 60,
                "expires_days": 365,
            }
        }


class APIKeyResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    key_prefix: str
    scopes: List[str]
    is_active: bool
    expires_at: Optional[Any]
    requests_total: int
    last_used_at: Optional[Any]
    created_at: Any

    class Config:
        from_attributes = True


class APIKeyCreateResponse(BaseModel):
    key_id: int
    raw_key: str   # shown only once
    prefix: str
    message: str = "Store this key securely — it will not be shown again."


class DeviceRegisterRequest(BaseModel):
    device_token: str = Field(..., min_length=10, max_length=500)
    platform: str = Field(..., pattern="^(ios|android|web)$")
    device_name: Optional[str] = None
    app_version: Optional[str] = None
    os_version: Optional[str] = None


class DevicePreferencesRequest(BaseModel):
    notify_low_stock: Optional[bool] = None
    notify_expiration: Optional[bool] = None
    notify_new_po: Optional[bool] = None
    notify_forecast_alerts: Optional[bool] = None
    notify_financial_alerts: Optional[bool] = None


# ==================== API KEY ENDPOINTS ====================

@router.post(
    "/api-keys/",
    response_model=APIKeyCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create API Key",
    description="Create a new API key with specified scopes. The raw key is returned only once.",
)
async def create_api_key(
    request: APIKeyCreateRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> APIKeyCreateResponse:
    """Create a new API key for the authenticated user."""
    logger.info(f"User {current_user['user_id']} creating API key '{request.name}'")
    try:
        result = APIKeyService.create_key(
            db=db,
            owner_id=current_user["user_id"],
            name=request.name,
            scopes=request.scopes,
            description=request.description,
            allowed_ips=request.allowed_ips,
            rate_limit_per_minute=request.rate_limit_per_minute,
            expires_days=request.expires_days,
        )
        db.commit()
        return APIKeyCreateResponse(**result)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/geographic/regions",
    summary="Mobile geographic regions",
)
async def mobile_regions(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    from app.models.geographic import Region

    regions = db.query(Region).filter(
        Region.is_active == True
    ).order_by(Region.name.asc()).all()
    return [
        {"id": region.id, "name": region.name, "code": region.code}
        for region in regions
    ]


@router.get(
    "/geographic/regions/{region_id}/zones",
    summary="Mobile zones for a region",
)
async def mobile_zones(
    region_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    from app.models.geographic import Zone

    zones = db.query(Zone).filter(
        Zone.region_id == region_id,
        Zone.is_active == True,
    ).order_by(Zone.name.asc()).all()
    return [
        {"id": zone.id, "name": zone.name, "code": zone.code}
        for zone in zones
    ]


@router.get(
    "/geographic/zones/{zone_id}/districts",
    summary="Mobile districts for a zone",
)
async def mobile_districts(
    zone_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    from app.models.geographic import District

    districts = db.query(District).filter(
        District.zone_id == zone_id,
        District.is_active == True,
    ).order_by(District.name.asc()).all()
    return [
        {
            "id": district.id,
            "name": district.name,
            "code": district.code,
            "population_estimate": district.population_estimate,
        }
        for district in districts
    ]


@router.get(
    "/geographic/districts/{district_id}/kebeles",
    summary="Mobile kebeles/gandas for a district",
)
async def mobile_kebeles(
    district_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    from app.models.geographic import Kebele

    kebeles = db.query(Kebele).filter(
        Kebele.district_id == district_id,
        Kebele.is_active == True,
    ).order_by(Kebele.name.asc()).all()
    return [
        {
            "id": kebele.id,
            "name": kebele.name,
            "code": kebele.code,
            "name_om": kebele.name_om,
            "name_am": kebele.name_am,
            "population_estimate": kebele.population_estimate,
        }
        for kebele in kebeles
    ]


@router.get(
    "/api-keys/",
    response_model=List[APIKeyResponse],
    summary="List API Keys",
    description="List all API keys owned by the authenticated user.",
)
async def list_api_keys(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[APIKeyResponse]:
    keys = APIKeyService.list_keys(db=db, owner_id=current_user["user_id"])
    return [APIKeyResponse.from_orm(k) for k in keys]


@router.post(
    "/api-keys/{key_id}/rotate",
    response_model=APIKeyCreateResponse,
    summary="Rotate API Key",
    description="Invalidate the current key and generate a new one with the same settings.",
)
async def rotate_api_key(
    key_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> APIKeyCreateResponse:
    try:
        result = APIKeyService.rotate_key(db, key_id, current_user["user_id"])
        db.commit()
        return APIKeyCreateResponse(**result)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.delete(
    "/api-keys/{key_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke API Key",
)
async def revoke_api_key(
    key_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    try:
        APIKeyService.revoke_key(db, key_id, current_user["user_id"])
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ==================== DEVICE ENDPOINTS ====================

@router.post(
    "/devices/register",
    status_code=status.HTTP_201_CREATED,
    summary="Register Mobile Device",
    description="Register or update a mobile device token for push notifications.",
)
async def register_device(
    request: DeviceRegisterRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    try:
        device = MobileDeviceService.register(
            db=db,
            user_id=current_user["user_id"],
            device_token=request.device_token,
            platform=request.platform,
            device_name=request.device_name,
            app_version=request.app_version,
            os_version=request.os_version,
        )
        db.commit()
        return {"device_id": device.id, "status": "registered"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.delete(
    "/devices/{device_token}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deregister Device",
)
async def deregister_device(
    device_token: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    try:
        MobileDeviceService.deregister(db, device_token, current_user["user_id"])
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.patch(
    "/devices/{device_id}/preferences",
    summary="Update Notification Preferences",
)
async def update_device_preferences(
    device_id: int,
    request: DevicePreferencesRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
):
    try:
        prefs = {k: v for k, v in request.dict().items() if v is not None}
        device = MobileDeviceService.update_preferences(
            db, device_id, current_user["user_id"], prefs
        )
        db.commit()
        return {"device_id": device.id, "preferences_updated": list(prefs.keys())}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ==================== MOBILE-OPTIMISED ENDPOINTS ====================

@router.get(
    "/quick-summary",
    response_model=Dict[str, Any],
    summary="Mobile Quick Summary",
    description="Lightweight dashboard summary for mobile home screen.",
)
async def mobile_quick_summary(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    """Return a compact summary suitable for mobile home screen widgets."""
    from app.models.purchasing import PurchaseOrder
    from app.models.inventory import InventoryStock
    from datetime import date

    today = date.today()
    orders_today = db.query(PurchaseOrder).filter(
        PurchaseOrder.created_at >= today
    ).all()
    total_today = sum((o.total_amount or 0) for o in orders_today)

    low_stock_count = db.query(InventoryStock).filter(
        InventoryStock.quantity_in_stock <= InventoryStock.reorder_point,
        InventoryStock.is_active == True,
    ).count()

    return {
        "revenue_today": total_today,
        "orders_today":  len(orders_today),
        "low_stock_alerts": low_stock_count,
        "timestamp":     __import__("datetime").datetime.utcnow().isoformat(),
    }


@router.get(
    "/alerts",
    response_model=List[Dict[str, Any]],
    summary="Mobile Alerts",
    description="Critical alerts for mobile notification centre.",
)
async def mobile_alerts(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    """Return actionable alerts: low stock, expiring items, delayed POs."""
    from app.models.inventory import InventoryStock
    from app.models.purchasing import PurchaseOrder
    from datetime import date, timedelta

    alerts: List[Dict[str, Any]] = []

    # Low stock
    low = db.query(InventoryStock).filter(
        InventoryStock.quantity_in_stock <= InventoryStock.reorder_point,
        InventoryStock.is_active == True,
    ).limit(limit // 2).all()

    for s in low:
        alerts.append({
            "type":     "low_stock",
            "severity": "HIGH",
            "title":    "Low Stock Alert",
            "message":  f"Stock ID {s.id}: qty {s.quantity_in_stock} ≤ reorder point {s.reorder_point}",
            "entity":   {"stock_id": s.id, "product_id": s.product_id},
        })

    # Overdue POs
    overdue = db.query(PurchaseOrder).filter(
        PurchaseOrder.status == "CONFIRMED",
        PurchaseOrder.expected_delivery_date < date.today(),
    ).limit(limit // 2).all() if hasattr(PurchaseOrder, "expected_delivery_date") else []

    for po in overdue:
        alerts.append({
            "type":     "overdue_po",
            "severity": "MEDIUM",
            "title":    "Overdue Purchase Order",
            "message":  f"PO {po.order_number} is overdue",
            "entity":   {"po_id": po.id, "order_number": po.order_number},
        })

    return alerts[:limit]


@router.get(
    "/forecasts",
    response_model=List[Dict[str, Any]],
    summary="Mobile Forecast List",
    description="Recent demand forecasts with product and district context.",
)
async def mobile_forecasts(
    limit: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    """Return the latest forecasts for mobile review screens."""
    from app.models.forecast import Forecast

    query = db.query(Forecast)
    if status_filter:
        query = query.filter(Forecast.status == status_filter.upper())

    forecasts = query.order_by(Forecast.forecast_date.desc()).limit(limit).all()

    return [
        {
            "id": f.id,
            "product": f.product.name if f.product else None,
            "district": f.district.name if f.district else None,
            "predicted_quantity": f.predicted_quantity,
            "confidence_level": f.confidence_level,
            "status": f.status,
            "forecast_start_date": (
                f.forecast_start_date.isoformat() if f.forecast_start_date else None
            ),
            "forecast_end_date": (
                f.forecast_end_date.isoformat() if f.forecast_end_date else None
            ),
            "generated_at": f.forecast_date.isoformat() if f.forecast_date else None,
        }
        for f in forecasts
    ]
