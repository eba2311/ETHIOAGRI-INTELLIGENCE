"""
ML Forecast Routes — Phase 18

REST surface for the machine-learning demand-forecasting engine.

Endpoints
---------
POST /ml-forecast/generate              Generate (and persist) forward forecasts
POST /ml-forecast/backtest              Backtest the latest observed season
GET  /ml-forecast/runs                  List forecast runs (jobs)
GET  /ml-forecast/runs/{job_id}         Run detail (model, metrics, params)
GET  /ml-forecast/runs/{job_id}/results Per-series prediction results
GET  /ml-forecast/models                Registered, versioned ML models
GET  /ml-forecast/models/available      Engine model codes + backend availability
GET  /ml-forecast/district/{district_id} District forecast/accuracy summary
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth import verify_token
from app.schemas.ml_forecast_schema import MLBacktestRequest, MLGenerateRequest
from app.services.ml_forecast_service import MLForecastService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ml-forecast", tags=["ml-forecast"])


@router.post(
    "/generate",
    summary="Generate ML demand forecasts",
    description=(
        "Train and select the best model (naive, linear, random forest, "
        "gradient boosting, XGBoost) on district x product season history, "
        "predict the target season, and persist the model, job, results and "
        "Forecast rows with prediction intervals."
    ),
)
def generate_ml_forecast(
    request: MLGenerateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
):
    """Generate forward forecasts for the target/active season."""
    logger.info("ML forecast generate requested by user %s", current_user.id)
    return MLForecastService.generate(db, user_id=current_user.id, request=request)


@router.post(
    "/backtest",
    summary="Backtest ML demand forecasts",
    description=(
        "Hold out the latest observed season, compare every candidate model, "
        "and return out-of-sample accuracy (MAE/RMSE/WAPE/MAPE/bias/R²), "
        "interval coverage and actual-vs-predicted rows."
    ),
)
def backtest_ml_forecast(
    request: MLBacktestRequest,
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
):
    """Backtest the latest observed season and report accuracy."""
    logger.info("ML forecast backtest requested by user %s", current_user.id)
    return MLForecastService.backtest(db, user_id=current_user.id, request=request)


@router.get(
    "/runs",
    summary="List ML forecast runs",
    description="Paginated history of demand-forecast prediction jobs.",
)
def list_ml_forecast_runs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    model_code: Optional[str] = Query(None, description="Filter by model code"),
    status: Optional[str] = Query(None, description="Filter by job status"),
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
):
    return MLForecastService.list_runs(
        db, skip=skip, limit=limit, model_code=model_code, status=status
    )


@router.get(
    "/runs/{job_id}",
    summary="Get ML forecast run detail",
    description="Model metadata, metrics and run parameters for a job.",
)
def get_ml_forecast_run(
    job_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
):
    return MLForecastService.get_run(db, job_id)


@router.get(
    "/runs/{job_id}/results",
    summary="Get per-series forecast results",
    description="Predicted values, bounds, actuals and errors for a run.",
)
def get_ml_forecast_results(
    job_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    district_id: Optional[int] = Query(None, description="Filter by district"),
    product_id: Optional[int] = Query(None, description="Filter by product"),
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
):
    return MLForecastService.get_results(
        db,
        job_id,
        skip=skip,
        limit=limit,
        district_id=district_id,
        product_id=product_id,
    )


@router.get(
    "/models/available",
    summary="List available ML model backends",
    description="Engine candidate codes with runtime backend availability.",
)
def list_available_ml_models(current_user=Depends(verify_token)):
    return {"items": MLForecastService.available_models()}


@router.get(
    "/models",
    summary="List registered ML models",
    description="Versioned ML models trained by the forecasting engine.",
)
def list_ml_models(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    model_type: Optional[str] = Query(None, description="Filter by model type/code"),
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
):
    return MLForecastService.list_models(
        db, skip=skip, limit=limit, model_type=model_type
    )


@router.get(
    "/district/{district_id}",
    summary="District ML forecast summary",
    description="Aggregated forecasts and accuracy for a district (optional season).",
)
def get_district_ml_summary(
    district_id: int,
    season_id: Optional[int] = Query(None, description="Filter by season"),
    db: Session = Depends(get_db),
    current_user=Depends(verify_token),
):
    return MLForecastService.district_summary(db, district_id, season_id=season_id)
