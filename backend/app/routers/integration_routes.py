"""
External Integration Routes — Phase 16

Manage integration configurations, webhooks, sync jobs,
and inbound external events.
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth_middleware import verify_token
from app.services.integration_service import (
    ExternalEventService,
    IntegrationConfigService,
    SyncJobService,
    WebhookService,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations", tags=["External Integrations"])


# ==================== SCHEMAS ====================

class IntegrationCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    integration_type: str
    provider: str
    credentials: Optional[Dict[str, Any]] = None
    settings: Optional[Dict[str, Any]] = None
    description: Optional[str] = None


class IntegrationResponse(BaseModel):
    id: int
    name: str
    code: str
    integration_type: str
    provider: str
    is_active: bool
    last_tested_at: Optional[Any]
    last_test_ok: Optional[bool]
    created_at: Any

    class Config:
        from_attributes = True


class WebhookCreateRequest(BaseModel):
    integration_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=1, max_length=255)
    url: str = Field(..., min_length=1)
    events: List[str] = Field(..., min_items=1)
    secret: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    retry_count: int = Field(3, ge=0, le=10)
    timeout_seconds: int = Field(30, ge=5, le=120)


class WebhookResponse(BaseModel):
    id: int
    integration_id: int
    name: str
    url: str
    events: List[str]
    is_active: bool
    failure_count: int
    last_triggered_at: Optional[Any]
    created_at: Any

    class Config:
        from_attributes = True


class WebhookDispatchRequest(BaseModel):
    event_type: str = Field(..., min_length=1)
    payload: Dict[str, Any]


class SyncJobCreateRequest(BaseModel):
    integration_id: int = Field(..., gt=0)
    job_type: str = Field(...)


# ==================== INTEGRATION CONFIG ====================

@router.post(
    "/",
    response_model=IntegrationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Integration",
    description="Register a new external system integration configuration.",
)
async def create_integration(
    request: IntegrationCreateRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> IntegrationResponse:
    try:
        config = IntegrationConfigService.create(
            db=db,
            name=request.name,
            code=request.code,
            integration_type=request.integration_type,
            provider=request.provider,
            credentials=request.credentials,
            settings=request.settings,
            description=request.description,
            created_by=current_user["user_id"],
        )
        db.commit()
        return IntegrationResponse.from_orm(config)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/",
    response_model=List[IntegrationResponse],
    summary="List Integrations",
)
async def list_integrations(
    active_only: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[IntegrationResponse]:
    configs = IntegrationConfigService.list_all(db, active_only=active_only)
    return [IntegrationResponse.from_orm(c) for c in configs]


@router.get(
    "/{config_id}",
    response_model=IntegrationResponse,
    summary="Get Integration",
)
async def get_integration(
    config_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> IntegrationResponse:
    try:
        config = IntegrationConfigService.get(db, config_id)
        return IntegrationResponse.from_orm(config)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/{config_id}/activate",
    response_model=IntegrationResponse,
    summary="Activate Integration",
)
async def activate_integration(
    config_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> IntegrationResponse:
    try:
        config = IntegrationConfigService.activate(db, config_id)
        db.commit()
        return IntegrationResponse.from_orm(config)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{config_id}/deactivate",
    response_model=IntegrationResponse,
    summary="Deactivate Integration",
)
async def deactivate_integration(
    config_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> IntegrationResponse:
    try:
        config = IntegrationConfigService.deactivate(db, config_id)
        db.commit()
        return IntegrationResponse.from_orm(config)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ==================== WEBHOOKS ====================

@router.post(
    "/webhooks/",
    response_model=WebhookResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register Webhook",
    description="Register an outbound webhook URL to receive events.",
)
async def register_webhook(
    request: WebhookCreateRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> WebhookResponse:
    try:
        wh = WebhookService.register(
            db=db,
            integration_id=request.integration_id,
            name=request.name,
            url=request.url,
            events=request.events,
            secret=request.secret,
            headers=request.headers,
            retry_count=request.retry_count,
            timeout_seconds=request.timeout_seconds,
        )
        db.commit()
        return WebhookResponse.from_orm(wh)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/webhooks/dispatch",
    response_model=Dict[str, Any],
    summary="Dispatch Webhook Event",
    description="Trigger an outbound webhook event to all subscribed URLs.",
)
async def dispatch_webhook(
    request: WebhookDispatchRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    try:
        deliveries = WebhookService.dispatch(
            db=db,
            event_type=request.event_type,
            payload=request.payload,
        )
        db.commit()
        return {
            "event_type":    request.event_type,
            "deliveries":    len(deliveries),
            "delivery_ids":  [d.id for d in deliveries],
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/webhooks/",
    response_model=List[WebhookResponse],
    summary="List Webhooks",
)
async def list_webhooks(
    integration_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[WebhookResponse]:
    from app.models.integration import WebhookRegistration
    q = db.query(WebhookRegistration)
    if integration_id:
        q = q.filter(WebhookRegistration.integration_id == integration_id)
    return [WebhookResponse.from_orm(wh) for wh in q.all()]


# ==================== SYNC JOBS ====================

@router.post(
    "/sync-jobs/",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    summary="Create Sync Job",
    description="Queue a background synchronisation job.",
)
async def create_sync_job(
    request: SyncJobCreateRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    try:
        job = SyncJobService.create_job(
            db=db,
            integration_id=request.integration_id,
            job_type=request.job_type,
            triggered_by=current_user["user_id"],
        )
        db.commit()
        return {"job_id": job.id, "status": job.status, "job_type": job.job_type}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/sync-jobs/",
    response_model=List[Dict[str, Any]],
    summary="List Sync Jobs",
)
async def list_sync_jobs(
    integration_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    from app.models.integration import IntegrationSyncJob
    q = db.query(IntegrationSyncJob)
    if integration_id:
        q = q.filter(IntegrationSyncJob.integration_id == integration_id)
    if status_filter:
        q = q.filter(IntegrationSyncJob.status == status_filter)
    jobs = q.order_by(IntegrationSyncJob.created_at.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id":              j.id,
            "job_type":        j.job_type,
            "status":          j.status,
            "records_synced":  j.records_synced,
            "started_at":      str(j.started_at) if j.started_at else None,
            "finished_at":     str(j.finished_at) if j.finished_at else None,
        }
        for j in jobs
    ]


# ==================== EXTERNAL EVENTS ====================

@router.get(
    "/external-events/unprocessed",
    response_model=List[Dict[str, Any]],
    summary="Unprocessed Events",
    description="List inbound external events waiting to be processed.",
)
async def get_unprocessed_events(
    integration_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    events = ExternalEventService.list_unprocessed(db, integration_id, limit)
    return [
        {
            "id":           e.id,
            "event_type":   e.event_type,
            "external_id":  e.external_id,
            "received_at":  str(e.received_at),
        }
        for e in events
    ]
