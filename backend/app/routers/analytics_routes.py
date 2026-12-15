"""
Advanced Analytics Routes — Phase 13

Demand forecasting, anomaly detection, customer segmentation,
ML model registry, and what-if scenario analysis.
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth_middleware import verify_token
from app.services.analytics_service import (
    AnomalyDetectionService,
    DemandForecastService,
    ModelRegistryService,
    SegmentationService,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["Advanced Analytics"])


# ==================== SCHEMAS ====================

class ForecastRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    horizon_days: int = Field(30, ge=1, le=365)
    alpha: float = Field(0.3, ge=0.01, le=0.99)


class SegmentationRequest(BaseModel):
    num_clusters: int = Field(4, ge=2, le=20)


class ModelRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    version: str = Field(..., min_length=1, max_length=50)
    model_type: str = Field(...)
    metrics: Dict[str, float]
    hyperparameters: Optional[Dict[str, Any]] = None
    artifact_path: Optional[str] = None


# ==================== DEMAND FORECASTING ====================

@router.post(
    "/forecast/product",
    response_model=Dict[str, Any],
    summary="Forecast Single Product Demand",
    description="Generate a statistical demand forecast for one product.",
)
async def forecast_product(
    request: ForecastRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    """Generate demand forecast using SES for a single product."""
    try:
        return DemandForecastService.forecast_product(
            db=db,
            product_id=request.product_id,
            horizon_days=request.horizon_days,
            alpha=request.alpha,
        )
    except Exception as e:
        logger.error(f"Forecast error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/forecast/all-products",
    response_model=List[Dict[str, Any]],
    summary="Forecast All Products",
    description="Run demand forecasting across all active products.",
)
async def forecast_all_products(
    horizon_days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    try:
        return DemandForecastService.forecast_all_products(db=db, horizon_days=horizon_days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/forecast/accuracy",
    response_model=Dict[str, Any],
    summary="Forecast Accuracy Evaluation",
    description="Evaluate forecast accuracy over a lookback window.",
)
async def evaluate_forecast_accuracy(
    lookback_days: int = Query(30, ge=7, le=365),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    try:
        return DemandForecastService.evaluate_accuracy(db=db, lookback_days=lookback_days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== ANOMALY DETECTION ====================

@router.get(
    "/anomalies/demand",
    response_model=List[Dict[str, Any]],
    summary="Detect Demand Anomalies",
    description="Identify days with statistically unusual demand using z-score analysis.",
)
async def detect_demand_anomalies(
    lookback_days: int = Query(60, ge=7, le=365),
    threshold: float = Query(2.5, ge=1.0, le=5.0),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    try:
        return AnomalyDetectionService.detect_demand_anomalies(
            db=db, lookback_days=lookback_days, threshold=threshold
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/anomalies/inventory",
    response_model=List[Dict[str, Any]],
    summary="Detect Inventory Anomalies",
    description="Identify stock items with abnormally high or low quantities.",
)
async def detect_inventory_anomalies(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    try:
        return AnomalyDetectionService.detect_inventory_anomalies(db=db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/anomalies/all",
    response_model=Dict[str, Any],
    summary="All Anomalies",
    description="Return all detected anomaly types in a single call.",
)
async def get_all_anomalies(
    lookback_days: int = Query(30, ge=7, le=365),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    try:
        demand    = AnomalyDetectionService.detect_demand_anomalies(db, lookback_days)
        inventory = AnomalyDetectionService.detect_inventory_anomalies(db)
        return {
            "demand_anomalies":    demand,
            "inventory_anomalies": inventory,
            "total":               len(demand) + len(inventory),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== SEGMENTATION ====================

@router.post(
    "/segmentation/products",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    summary="Segment Products",
    description="Run k-means clustering to group products by demand characteristics.",
)
async def segment_products(
    request: SegmentationRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    try:
        segment = SegmentationService.segment_products(
            db=db,
            num_clusters=request.num_clusters,
            created_by=current_user["user_id"],
        )
        db.commit()
        return {
            "segment_id":  segment.id,
            "name":        segment.name,
            "num_clusters": segment.num_clusters,
            "features":    segment.features_used,
            "centroids":   segment.cluster_centers,
            "members":     [
                {
                    "entity_type": m.entity_type,
                    "entity_id":   m.entity_id,
                    "cluster_id":  m.cluster_id,
                    "distance":    m.distance,
                }
                for m in segment.members
            ],
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ==================== ML MODEL REGISTRY ====================

@router.post(
    "/models/register",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    summary="Register ML Model",
    description="Add a new model version to the registry.",
)
async def register_model(
    request: ModelRegisterRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    try:
        model = ModelRegistryService.register(
            db=db,
            name=request.name,
            version=request.version,
            model_type=request.model_type,
            metrics=request.metrics,
            hyperparameters=request.hyperparameters,
            artifact_path=request.artifact_path,
            trained_by=current_user["user_id"],
        )
        db.commit()
        return {
            "model_id": model.id,
            "name":     model.name,
            "version":  model.version,
            "is_active": model.is_active,
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/models/{model_id}/activate",
    response_model=Dict[str, Any],
    summary="Activate Model",
    description="Set a model version as the active deployment.",
)
async def activate_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    try:
        model = ModelRegistryService.activate(db, model_id)
        db.commit()
        return {"model_id": model.id, "is_active": True}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/models/",
    response_model=List[Dict[str, Any]],
    summary="List Models",
    description="List all registered ML models.",
)
async def list_models(
    active_only: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> List[Dict[str, Any]]:
    from app.models.analytics import MLModel
    q = db.query(MLModel)
    if active_only:
        q = q.filter(MLModel.is_active == True)
    models = q.all()
    return [
        {
            "id":          m.id,
            "name":        m.name,
            "version":     m.version,
            "model_type":  m.model_type,
            "metrics":     m.metrics,
            "is_active":   m.is_active,
            "training_end": str(m.training_end) if m.training_end else None,
        }
        for m in models
    ]


# ==================== WHAT-IF SIMULATION ====================

@router.post(
    "/simulation/demand-scenario",
    response_model=Dict[str, Any],
    summary="Demand Scenario Simulation",
    description="Simulate demand impact of a percentage change in input variables.",
)
async def simulate_demand_scenario(
    base_demand: float = Query(..., gt=0),
    change_percent: float = Query(..., ge=-100, le=500),
    horizon_days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(verify_token),
) -> Dict[str, Any]:
    """
    Simple what-if: apply a % change to a base demand
    and project the effect over the horizon.
    """
    multiplier     = 1 + change_percent / 100
    new_demand     = base_demand * multiplier
    daily_increase = new_demand - base_demand

    projections = [
        {
            "day":           i + 1,
            "baseline":      round(base_demand, 2),
            "simulated":     round(new_demand, 2),
            "cumulative_diff": round(daily_increase * (i + 1), 2),
        }
        for i in range(min(horizon_days, 90))
    ]

    return {
        "base_demand":     base_demand,
        "change_percent":  change_percent,
        "new_daily_demand": round(new_demand, 2),
        "total_impact_30d": round(daily_increase * 30, 2),
        "projections":     projections,
    }
