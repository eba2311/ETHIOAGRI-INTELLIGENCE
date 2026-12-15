"""
Forecasting Routes

API endpoints for demand forecasting and analysis.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.middleware.auth import verify_token
from app.models import User

from app.services.forecast_service import (
    HistoricalDataService,
    ForecastMethodService,
    ForecastAccuracyService,
    ForecastService,
)
from app.schemas.forecast_schema import (
    HistoricalDataImportRequest,
    HistoricalDataRecordRequest,
    HistoricalDataResponse,
    HistoricalDataListResponse,
    ForecastCreateRequest,
    ForecastUpdateRequest,
    ForecastApprovalRequest,
    ForecastSearchRequest,
    ForecastResponse,
    ForecastDetailResponse,
    ForecastListResponse,
    ForecastMethodResponse,
    ForecastMethodListResponse,
    ForecastAccuracyResponse,
    AccuracyMetricsResponse,
    ForecastComparisonResponse,
    ForecastTrendResponse,
    SeasonalityAnalysisResponse,
    GeographicPatternResponse,
    ForecastSummaryResponse,
    BulkGenerationResultResponse,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/forecasts", tags=["forecasts"])


@router.get(
    "/backtest/",
    summary="Backtest Forecast Models",
    description="Compare forecasting methods for a product-district pair",
)
def backtest_forecast_models(
    product_id: int,
    district_id: int,
    season_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Return model comparison and uncertainty bounds."""
    try:
        return ForecastService.backtest_product_district(
            db=db,
            product_id=product_id,
            district_id=district_id,
            season_id=season_id,
        )
    except Exception as e:
        logger.error(f"Error backtesting forecast: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error backtesting forecast",
        )


@router.get(
    "/accuracy-detail/",
    summary="Detailed Forecast Accuracy",
    description="Get MAE, RMSE, MAPE, R-squared and accuracy for optional filters",
)
def detailed_forecast_accuracy(
    product_id: Optional[int] = None,
    district_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """Return detailed forecast accuracy metrics."""
    return ForecastService.district_accuracy_summary(
        db=db,
        product_id=product_id,
        district_id=district_id,
    )


# ===== Historical Data Endpoints =====

@router.post(
    "/historical/",
    response_model=HistoricalDataResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record Historical Data",
    description="Record a historical demand data point",
)
def record_historical_data(
    request: HistoricalDataRecordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Record historical demand data.

    **Example Request:**
    ```json
    {
        "product_id": 1,
        "season_id": 1,
        "district_id": 1,
        "quantity_purchased": 500.0,
        "quantity_used": 480.0,
        "record_date": "2024-01-15",
        "data_source": "MANUAL",
        "is_verified": true
    }
    ```

    **Returns:** Recorded historical data
    """
    try:
        import_request = HistoricalDataImportRequest(records=[request])
        imported = HistoricalDataService.import_historical_data(db, current_user.id, import_request)
        return imported[0]
    except (ValidationError, ResourceNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error recording historical data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error recording data",
        )


@router.post(
    "/historical/import/",
    response_model=HistoricalDataListResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Bulk Import Historical Data",
    description="Import multiple historical demand records",
)
def bulk_import_historical_data(
    request: HistoricalDataImportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Bulk import historical demand data.

    **Example Request:**
    ```json
    {
        "records": [
            {
                "product_id": 1,
                "season_id": 1,
                "district_id": 1,
                "quantity_purchased": 500.0,
                "record_date": "2024-01-15"
            },
            {
                "product_id": 2,
                "season_id": 1,
                "district_id": 1,
                "quantity_purchased": 300.0,
                "record_date": "2024-01-15"
            }
        ]
    }
    ```

    **Returns:** List of imported records
    """
    try:
        imported = HistoricalDataService.import_historical_data(db, current_user.id, request)
        return HistoricalDataListResponse(
            items=imported,
            total=len(imported),
            skip=0,
            limit=len(imported),
        )
    except (ValidationError, ResourceNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error importing historical data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error importing data",
        )


@router.get(
    "/historical/product/{product_id}/",
    response_model=HistoricalDataListResponse,
    summary="Get Historical Data by Product",
    description="Retrieve historical demand for a specific product",
)
def get_historical_data_by_product(
    product_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get historical demand data for a product.

    **Query Parameters:**
    - **skip:** Records to skip (default: 0)
    - **limit:** Records to return (default: 100, max: 1000)

    **Returns:** Paginated historical data
    """
    try:
        data = HistoricalDataService.get_historical_data(db, product_id)
        paginated = data[skip : skip + limit]
        return HistoricalDataListResponse(
            items=paginated,
            total=len(data),
            skip=skip,
            limit=limit,
        )
    except Exception as e:
        logger.error(f"Error retrieving historical data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving data",
        )


@router.post(
    "/historical/validate/",
    response_model=dict,
    summary="Validate Historical Data",
    description="Validate historical data quality for a product",
)
def validate_historical_data(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Validate historical data quality.

    **Query Parameters:**
    - **product_id:** Product ID to validate

    **Returns:** Validation result with quality metrics
    """
    try:
        result = HistoricalDataService.validate_historical_data(db, product_id)
        return result
    except Exception as e:
        logger.error(f"Error validating historical data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error validating data",
        )


# ===== Forecasting Methods Endpoints =====

@router.get(
    "/methods/",
    response_model=ForecastMethodListResponse,
    summary="List Forecasting Methods",
    description="Get available forecasting methods",
)
def list_forecast_methods(
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    List available forecasting methods.

    **Returns:** Available forecasting methods
    """
    try:
        from app.models import ForecastMethod
        methods = db.query(ForecastMethod).filter(ForecastMethod.is_active == True).all()
        return ForecastMethodListResponse(
            items=methods,
            total=len(methods),
        )
    except Exception as e:
        logger.error(f"Error listing methods: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing methods",
        )


@router.post(
    "/methods/calculate/",
    response_model=dict,
    summary="Calculate Forecast",
    description="Calculate forecast using specified method",
)
def calculate_forecast(
    product_id: int,
    method: str = "AUTO",
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Calculate forecast for a product.

    **Query Parameters:**
    - **product_id:** Product ID
    - **method:** Forecasting method (SIMPLE_AVG, EXP_SMOOTH, LINEAR_REG, AUTO)

    **Returns:** Forecast value and confidence score
    """
    try:
        from app.models import HistoricalDemand
        
        # Get historical data
        records = db.query(HistoricalDemand).filter(
            HistoricalDemand.product_id == product_id,
            HistoricalDemand.deleted_at.is_(None),
        ).all()

        if not records:
            raise ValidationError("No historical data found for product")

        quantities = [r.quantity_purchased for r in records]

        if method == "AUTO":
            method_code, forecast, confidence = ForecastMethodService.select_best_method(db, quantities)
        elif method == "SIMPLE_AVG":
            forecast, confidence = ForecastMethodService.forecast_simple_average(quantities)
            method_code = "SIMPLE_AVG"
        elif method == "EXP_SMOOTH":
            forecast, confidence = ForecastMethodService.forecast_exponential_smoothing(quantities)
            method_code = "EXP_SMOOTH"
        elif method == "WEIGHTED_AVG":
            forecast, confidence = ForecastMethodService.forecast_weighted_average(quantities)
            method_code = "WEIGHTED_AVG"
        elif method == "LINEAR_REG":
            forecast, confidence = ForecastMethodService.forecast_linear_regression(quantities)
            method_code = "LINEAR_REG"
        elif method == "ARIMA":
            forecast, confidence = ForecastMethodService.forecast_linear_regression(quantities)
            method_code = "ARIMA"
        else:
            raise ValidationError(f"Unknown forecasting method: {method}")

        return {
            "product_id": product_id,
            "method": method_code,
            "forecast_value": forecast,
            "confidence_level": confidence,
            "data_points": len(quantities),
        }

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error calculating forecast: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error calculating forecast",
        )


# ===== Forecast Endpoints =====

@router.post(
    "/",
    response_model=ForecastResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Forecast",
    description="Create a new forecast record",
)
def create_forecast(
    request: ForecastCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Create a new forecast.

    **Example Request:**
    ```json
    {
        "product_id": 1,
        "season_id": 1,
        "district_id": 1,
        "forecast_method": "LINEAR_REG",
        "predicted_quantity": 550.0,
        "confidence_level": 0.85,
        "forecast_start_date": "2024-02-01",
        "forecast_end_date": "2024-04-30",
        "notes": "Based on 24 months of historical data",
        "assumptions": [
            {
                "assumption_key": "weather",
                "assumption_value": "normal_rainfall",
                "description": "Assuming normal rainfall patterns"
            }
        ]
    }
    ```

    **Returns:** Created forecast
    """
    try:
        forecast = ForecastService.create_forecast(db, current_user.id, request)
        return forecast
    except (ValidationError, ResourceNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating forecast: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating forecast",
        )


@router.get(
    "/{forecast_id}/",
    response_model=ForecastDetailResponse,
    summary="Get Forecast",
    description="Retrieve forecast details",
)
def get_forecast(
    forecast_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Get forecast details including assumptions and accuracy.

    **Returns:** Detailed forecast information
    """
    try:
        forecast = ForecastService.get_forecast(db, forecast_id)
        return forecast
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving forecast: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving forecast",
        )


@router.get(
    "/",
    response_model=ForecastListResponse,
    summary="List Forecasts",
    description="List forecasts with filtering and pagination",
)
def list_forecasts(
    skip: int = 0,
    limit: int = 20,
    product_id: Optional[int] = None,
    season_id: Optional[int] = None,
    district_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    List forecasts with optional filtering.

    **Query Parameters:**
    - **skip:** Records to skip (default: 0)
    - **limit:** Records to return (default: 20, max: 100)
    - **product_id:** Filter by product (optional)
    - **season_id:** Filter by season (optional)
    - **district_id:** Filter by district (optional)
    - **status:** Filter by status (optional)

    **Returns:** Paginated list of forecasts
    """
    if limit > 100:
        limit = 100
    try:
        forecasts, total = ForecastService.list_forecasts(
            db,
            skip=skip,
            limit=limit,
            product_id=product_id,
            season_id=season_id,
            district_id=district_id,
            status=status,
        )
        return ForecastListResponse(
            items=forecasts,
            total=total,
            skip=skip,
            limit=limit,
        )
    except Exception as e:
        logger.error(f"Error listing forecasts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error listing forecasts",
        )


@router.put(
    "/{forecast_id}/",
    response_model=ForecastResponse,
    summary="Update Forecast",
    description="Update forecast information",
)
def update_forecast(
    forecast_id: int,
    request: ForecastUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Update forecast details.

    **Returns:** Updated forecast
    """
    try:
        forecast = ForecastService.get_forecast(db, forecast_id)
        
        if request.predicted_quantity is not None:
            forecast.predicted_quantity = request.predicted_quantity
        if request.confidence_level is not None:
            forecast.confidence_level = request.confidence_level
        if request.notes is not None:
            forecast.notes = request.notes

        forecast.updated_by = current_user.id
        from datetime import datetime
        forecast.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(forecast)
        return forecast

    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating forecast: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating forecast",
        )


@router.delete(
    "/{forecast_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Forecast",
    description="Soft delete a forecast",
)
def delete_forecast(
    forecast_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Delete (soft delete) forecast.

    **Note:** Returns 204 No Content on success
    """
    try:
        ForecastService.delete_forecast(db, forecast_id)
    except ResourceNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting forecast: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting forecast",
        )


@router.post(
    "/{forecast_id}/approve/",
    response_model=ForecastResponse,
    summary="Approve Forecast",
    description="Approve a forecast for use",
)
def approve_forecast(
    forecast_id: int,
    request: Optional[ForecastApprovalRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_token),
):
    """
    Approve a forecast.

    **Returns:** Approved forecast with updated status
    """
    try:
        forecast = ForecastService.approve_forecast(db, forecast_id, current_user.id)
        return forecast
    except (ResourceNotFoundError, ValidationError) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND if isinstance(e, ResourceNotFoundError) else status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error approving forecast: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error approving forecast",
        )

