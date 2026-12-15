"""
Forecasting Service

Demand forecasting, historical analysis, and accuracy metrics.
"""

import logging
import numpy as np
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models import (
    Forecast,
    ForecastAccuracy,
    ForecastAssumption,
    HistoricalDemand,
    ForecastMethod,
    Product,
    Season,
    District,
)
from app.schemas.forecast_schema import (
    ForecastCreateRequest,
    ForecastUpdateRequest,
    HistoricalDataImportRequest,
    ForecastAssumptionRequest,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)

logger = logging.getLogger(__name__)


class HistoricalDataService:
    """Service for managing historical demand data."""

    @staticmethod
    def import_historical_data(
        db: Session,
        user_id: int,
        request: HistoricalDataImportRequest,
    ) -> List[HistoricalDemand]:
        """
        Import historical demand data.

        Args:
            db: Database session
            user_id: User importing data
            request: Import request with data

        Returns:
            List of imported HistoricalDemand records

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If product/season/district not found
        """
        logger.info(f"Importing {len(request.records)} historical records by user {user_id}")

        imported_records = []

        try:
            for record in request.records:
                # Validate references
                product = db.query(Product).filter(Product.id == record.product_id).first()
                if not product:
                    raise ValidationError(f"Product {record.product_id} not found")

                season = db.query(Season).filter(Season.id == record.season_id).first()
                if not season:
                    raise ValidationError(f"Season {record.season_id} not found")

                district = db.query(District).filter(District.id == record.district_id).first()
                if not district:
                    raise ValidationError(f"District {record.district_id} not found")

                # Create historical record
                historical = HistoricalDemand(
                    product_id=record.product_id,
                    season_id=record.season_id,
                    district_id=record.district_id,
                    quantity_purchased=record.quantity_purchased,
                    quantity_used=record.quantity_used,
                    record_date=record.record_date,
                    data_source=record.data_source or "IMPORT",
                    is_verified=record.is_verified if record.is_verified is not None else False,
                    created_by=user_id,
                    updated_by=user_id,
                )

                db.add(historical)
                imported_records.append(historical)

            db.commit()
            logger.info(f"Successfully imported {len(imported_records)} records")
            return imported_records

        except Exception as e:
            db.rollback()
            logger.error(f"Error importing historical data: {str(e)}")
            raise

    @staticmethod
    def get_historical_data(
        db: Session,
        product_id: int,
        season_id: Optional[int] = None,
        district_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[HistoricalDemand]:
        """
        Retrieve historical demand data.

        Args:
            db: Database session
            product_id: Product ID
            season_id: Optional season filter
            district_id: Optional district filter
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            List of HistoricalDemand records
        """
        query = db.query(HistoricalDemand).filter(
            HistoricalDemand.product_id == product_id,
            HistoricalDemand.deleted_at.is_(None),
        )

        if season_id:
            query = query.filter(HistoricalDemand.season_id == season_id)
        if district_id:
            query = query.filter(HistoricalDemand.district_id == district_id)
        if start_date:
            query = query.filter(HistoricalDemand.record_date >= start_date)
        if end_date:
            query = query.filter(HistoricalDemand.record_date <= end_date)

        records = query.order_by(HistoricalDemand.record_date).all()
        logger.info(f"Retrieved {len(records)} historical records for product {product_id}")
        return records

    @staticmethod
    def calculate_average_demand(
        db: Session,
        product_id: int,
        district_id: Optional[int] = None,
        months: int = 12,
    ) -> float:
        """
        Calculate average historical demand.

        Args:
            db: Database session
            product_id: Product ID
            district_id: Optional district filter
            months: Number of months to look back

        Returns:
            Average quantity
        """
        cutoff_date = date.today() - timedelta(days=months * 30)

        query = db.query(HistoricalDemand).filter(
            and_(
                HistoricalDemand.product_id == product_id,
                HistoricalDemand.record_date >= cutoff_date,
                HistoricalDemand.deleted_at.is_(None),
            )
        )

        if district_id:
            query = query.filter(HistoricalDemand.district_id == district_id)

        records = query.all()

        if not records:
            logger.warning(f"No historical data found for product {product_id}")
            return 0.0

        quantities = [r.quantity_purchased for r in records]
        average = sum(quantities) / len(quantities)

        logger.info(f"Calculated average demand for product {product_id}: {average}")
        return average

    @staticmethod
    def get_seasonal_factors(
        db: Session,
        product_id: int,
        district_id: Optional[int] = None,
    ) -> Dict[int, float]:
        """
        Calculate seasonal factors (month-to-average ratios).

        Args:
            db: Database session
            product_id: Product ID
            district_id: Optional district filter

        Returns:
            Dict mapping month (1-12) to seasonal factor
        """
        # Get 24+ months of data
        cutoff_date = date.today() - timedelta(days=730)

        query = db.query(HistoricalDemand).filter(
            and_(
                HistoricalDemand.product_id == product_id,
                HistoricalDemand.record_date >= cutoff_date,
                HistoricalDemand.deleted_at.is_(None),
            )
        )

        if district_id:
            query = query.filter(HistoricalDemand.district_id == district_id)

        records = query.all()

        if not records or len(records) < 12:
            logger.warning(f"Insufficient data for seasonal analysis of product {product_id}")
            return {i: 1.0 for i in range(1, 13)}

        # Group by month
        monthly_data = {}
        for record in records:
            month = record.record_date.month
            if month not in monthly_data:
                monthly_data[month] = []
            monthly_data[month].append(record.quantity_purchased)

        # Calculate average per month
        overall_average = sum(r.quantity_purchased for r in records) / len(records)

        seasonal_factors = {}
        for month in range(1, 13):
            if month in monthly_data:
                monthly_avg = sum(monthly_data[month]) / len(monthly_data[month])
                seasonal_factors[month] = monthly_avg / overall_average if overall_average > 0 else 1.0
            else:
                seasonal_factors[month] = 1.0

        logger.info(f"Calculated seasonal factors for product {product_id}")
        return seasonal_factors

    @staticmethod
    def validate_historical_data(
        db: Session,
        product_id: int,
        min_records: int = 12,
    ) -> Dict[str, Any]:
        """
        Validate historical data quality.

        Args:
            db: Database session
            product_id: Product ID
            min_records: Minimum records required

        Returns:
            Dict with validation results
        """
        records = db.query(HistoricalDemand).filter(
            and_(
                HistoricalDemand.product_id == product_id,
                HistoricalDemand.deleted_at.is_(None),
            )
        ).all()

        result = {
            "is_valid": True,
            "total_records": len(records),
            "verified_records": 0,
            "unverified_records": 0,
            "data_gaps": [],
            "outliers": [],
            "messages": [],
        }

        if len(records) < min_records:
            result["is_valid"] = False
            result["messages"].append(f"Insufficient data: {len(records)} records (need {min_records})")
            return result

        # Check verified status
        verified = [r for r in records if r.is_verified]
        result["verified_records"] = len(verified)
        result["unverified_records"] = len(records) - len(verified)

        if result["unverified_records"] > 0:
            result["messages"].append(f"{result['unverified_records']} unverified records")

        # Check for gaps
        sorted_records = sorted(records, key=lambda x: x.record_date)
        for i in range(len(sorted_records) - 1):
            gap = (sorted_records[i + 1].record_date - sorted_records[i].record_date).days
            if gap > 90:  # More than 3 months
                result["data_gaps"].append({
                    "from": sorted_records[i].record_date,
                    "to": sorted_records[i + 1].record_date,
                    "days": gap,
                })

        if result["data_gaps"]:
            result["messages"].append(f"Found {len(result['data_gaps'])} data gaps")

        # Check for outliers (values > 3 std deviations)
        quantities = [r.quantity_purchased for r in records]
        mean = sum(quantities) / len(quantities)
        variance = sum((x - mean) ** 2 for x in quantities) / len(quantities)
        std_dev = variance ** 0.5

        for record in records:
            if abs(record.quantity_purchased - mean) > 3 * std_dev:
                result["outliers"].append({
                    "date": record.record_date,
                    "quantity": record.quantity_purchased,
                    "deviation": (record.quantity_purchased - mean) / std_dev,
                })

        if result["outliers"]:
            result["messages"].append(f"Found {len(result['outliers'])} potential outliers")

        logger.info(f"Historical data validation for product {product_id}: {'PASS' if result['is_valid'] else 'FAIL'}")
        return result


class ForecastMethodService:
    """Service for forecasting methods."""

    @staticmethod
    def forecast_simple_average(
        quantities: List[float],
        forecast_periods: int = 1,
    ) -> Tuple[float, float]:
        """
        Simple average forecasting method.

        Args:
            quantities: Historical quantities
            forecast_periods: Number of periods to forecast

        Returns:
            Tuple of (forecast_value, confidence)
        """
        if not quantities:
            logger.warning("Empty quantities for simple average forecast")
            return 0.0, 0.0

        average = sum(quantities) / len(quantities)
        confidence = min(0.9, 0.5 + (len(quantities) / 100))  # More data = higher confidence

        logger.info(f"Simple average forecast: {average} (confidence: {confidence})")
        return average, confidence

    @staticmethod
    def forecast_exponential_smoothing(
        quantities: List[float],
        alpha: float = 0.3,
        forecast_periods: int = 1,
    ) -> Tuple[float, float]:
        """
        Exponential smoothing forecasting method.

        Args:
            quantities: Historical quantities
            alpha: Smoothing parameter (0.0-1.0)
            forecast_periods: Number of periods to forecast

        Returns:
            Tuple of (forecast_value, confidence)
        """
        if not quantities or len(quantities) < 2:
            return ForecastMethodService.forecast_simple_average(quantities, forecast_periods)

        # Simple exponential smoothing
        s = quantities[0]
        for t in range(1, len(quantities)):
            s = alpha * quantities[t] + (1 - alpha) * s

        confidence = min(0.85, 0.4 + (len(quantities) / 150))

        logger.info(f"Exponential smoothing forecast: {s} (alpha={alpha}, confidence={confidence})")
        return s, confidence

    @staticmethod
    def forecast_weighted_average(
        quantities: List[float],
        weights: Optional[List[float]] = None,
        forecast_periods: int = 1,
    ) -> Tuple[float, float]:
        """
        Weighted average forecasting method.

        Args:
            quantities: Historical quantities
            weights: Optional weights (defaults to recency)
            forecast_periods: Number of periods to forecast

        Returns:
            Tuple of (forecast_value, confidence)
        """
        if not quantities:
            return 0.0, 0.0

        if weights is None:
            # Default: recency-weighted
            weights = [i + 1 for i in range(len(quantities))]

        if len(weights) != len(quantities):
            raise ValidationError("Weights and quantities must have same length")

        weighted_sum = sum(q * w for q, w in zip(quantities, weights))
        total_weight = sum(weights)
        forecast = weighted_sum / total_weight if total_weight > 0 else 0

        confidence = min(0.88, 0.45 + (len(quantities) / 120))

        logger.info(f"Weighted average forecast: {forecast} (confidence={confidence})")
        return forecast, confidence

    @staticmethod
    def forecast_linear_regression(
        quantities: List[float],
        forecast_periods: int = 1,
    ) -> Tuple[float, float]:
        """
        Linear regression forecasting method.

        Args:
            quantities: Historical quantities
            forecast_periods: Number of periods to forecast

        Returns:
            Tuple of (forecast_value, confidence)
        """
        if not quantities or len(quantities) < 2:
            return ForecastMethodService.forecast_simple_average(quantities, forecast_periods)

        try:
            n = len(quantities)
            x = np.arange(1, n + 1)
            y = np.array(quantities)

            # Calculate slope and intercept
            x_mean = np.mean(x)
            y_mean = np.mean(y)

            slope = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n)) / \
                    sum((x[i] - x_mean) ** 2 for i in range(n))
            intercept = y_mean - slope * x_mean

            # Forecast
            forecast_x = n + forecast_periods
            forecast = intercept + slope * forecast_x

            # R-squared
            ss_tot = sum((y[i] - y_mean) ** 2 for i in range(n))
            ss_res = sum((y[i] - (intercept + slope * x[i])) ** 2 for i in range(n))
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

            confidence = min(0.9, max(0.3, r_squared))

            logger.info(f"Linear regression forecast: {forecast} (r²={r_squared}, confidence={confidence})")
            return forecast, confidence

        except Exception as e:
            logger.error(f"Error in linear regression: {str(e)}")
            return ForecastMethodService.forecast_simple_average(quantities, forecast_periods)

    @staticmethod
    def select_best_method(
        db: Session,
        quantities: List[float],
    ) -> Tuple[str, float, float]:
        """
        Select best forecasting method based on data characteristics.

        Args:
            db: Database session
            quantities: Historical quantities

        Returns:
            Tuple of (method_code, forecast_value, confidence)
        """
        if not quantities or len(quantities) < 2:
            method_code = "SIMPLE_AVG"
            forecast, confidence = ForecastMethodService.forecast_simple_average(quantities)
            return method_code, forecast, confidence

        # Try different methods
        methods = {
            "SIMPLE_AVG": ForecastMethodService.forecast_simple_average(quantities),
            "EXP_SMOOTH": ForecastMethodService.forecast_exponential_smoothing(quantities),
            "WEIGHTED_AVG": ForecastMethodService.forecast_weighted_average(quantities),
            "LINEAR_REG": ForecastMethodService.forecast_linear_regression(quantities),
        }

        # For now, select based on data size and characteristics
        if len(quantities) >= 24:
            best_method = "LINEAR_REG"
        elif len(quantities) >= 12:
            best_method = "EXP_SMOOTH"
        else:
            best_method = "SIMPLE_AVG"

        forecast, confidence = methods[best_method]
        logger.info(f"Selected method: {best_method}")
        return best_method, forecast, confidence


class ForecastAccuracyService:
    """Service for forecast accuracy calculation."""

    @staticmethod
    def calculate_mae(
        forecasts: List[float],
        actuals: List[float],
    ) -> float:
        """
        Calculate Mean Absolute Error.

        Args:
            forecasts: Forecasted values
            actuals: Actual values

        Returns:
            MAE value
        """
        if not forecasts or len(forecasts) != len(actuals):
            return 0.0

        mae = sum(abs(f - a) for f, a in zip(forecasts, actuals)) / len(forecasts)
        logger.info(f"MAE: {mae}")
        return mae

    @staticmethod
    def calculate_rmse(
        forecasts: List[float],
        actuals: List[float],
    ) -> float:
        """
        Calculate Root Mean Square Error.

        Args:
            forecasts: Forecasted values
            actuals: Actual values

        Returns:
            RMSE value
        """
        if not forecasts or len(forecasts) != len(actuals):
            return 0.0

        rmse = (sum((f - a) ** 2 for f, a in zip(forecasts, actuals)) / len(forecasts)) ** 0.5
        logger.info(f"RMSE: {rmse}")
        return rmse

    @staticmethod
    def calculate_mape(
        forecasts: List[float],
        actuals: List[float],
    ) -> float:
        """
        Calculate Mean Absolute Percentage Error.

        Args:
            forecasts: Forecasted values
            actuals: Actual values

        Returns:
            MAPE value (percentage)
        """
        if not forecasts or len(forecasts) != len(actuals):
            return 0.0

        # Avoid division by zero
        mape = sum(abs((a - f) / a) for f, a in zip(forecasts, actuals)
                  if a != 0) / len(forecasts) * 100

        logger.info(f"MAPE: {mape}%")
        return mape

    @staticmethod
    def calculate_r_squared(
        forecasts: List[float],
        actuals: List[float],
    ) -> float:
        """
        Calculate R-squared metric.

        Args:
            forecasts: Forecasted values
            actuals: Actual values

        Returns:
            R-squared value (0 to 1)
        """
        if not forecasts or len(forecasts) != len(actuals):
            return 0.0

        actual_mean = sum(actuals) / len(actuals)
        ss_tot = sum((a - actual_mean) ** 2 for a in actuals)
        ss_res = sum((a - f) ** 2 for a, f in zip(actuals, forecasts))

        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        logger.info(f"R²: {r_squared}")
        return r_squared


class ForecastService:
    """Main forecast service."""

    @staticmethod
    def backtest_product_district(
        db: Session,
        product_id: int,
        district_id: int,
        season_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Backtest forecasting methods using historical district demand."""
        records = db.query(HistoricalDemand).filter(
            HistoricalDemand.product_id == product_id,
            HistoricalDemand.district_id == district_id,
            HistoricalDemand.deleted_at.is_(None),
        )
        if season_id:
            records = records.filter(HistoricalDemand.season_id == season_id)
        records = records.order_by(HistoricalDemand.record_date).all()
        quantities = [float(record.quantity_purchased or 0) for record in records]

        if len(quantities) < 3:
            return {
                "product_id": product_id,
                "district_id": district_id,
                "data_points": len(quantities),
                "sufficient_data": False,
                "models": [],
                "best_model": None,
            }

        training = quantities[:-1]
        actual = quantities[-1]
        candidates = []

        simple, simple_confidence = ForecastMethodService.forecast_simple_average(training)
        exp, exp_confidence = ForecastMethodService.forecast_exponential_smoothing(training)
        weighted, weighted_confidence = ForecastMethodService.forecast_weighted_average(training)
        linear, linear_confidence = ForecastMethodService.forecast_linear_regression(training)

        for name, forecast, confidence in (
            ("SIMPLE_AVG", simple, simple_confidence),
            ("EXP_SMOOTH", exp, exp_confidence),
            ("WEIGHTED_AVG", weighted, weighted_confidence),
            ("LINEAR_REG", linear, linear_confidence),
        ):
            mae = abs(forecast - actual)
            mape = (mae / actual * 100) if actual else 0.0
            rmse = mae
            candidates.append({
                "method": name,
                "forecast": round(float(forecast), 2),
                "actual": round(float(actual), 2),
                "mae": round(float(mae), 2),
                "mape": round(float(mape), 2),
                "rmse": round(float(rmse), 2),
                "confidence_level": round(float(confidence), 4),
                "accuracy_percent": round(max(0.0, 100.0 - mape), 2),
            })

        candidates.sort(key=lambda item: (item["mape"], item["mae"]))
        best = candidates[0]
        values = np.array(quantities)
        mean = float(np.mean(values))
        std = float(np.std(values))
        forecast_value = float(best["forecast"])

        return {
            "product_id": product_id,
            "district_id": district_id,
            "season_id": season_id,
            "data_points": len(quantities),
            "sufficient_data": True,
            "historical_mean": round(mean, 2),
            "historical_std": round(std, 2),
            "models": candidates,
            "best_model": best["method"],
            "forecast": forecast_value,
            "lower_bound": round(max(0.0, forecast_value - 1.96 * std), 2),
            "upper_bound": round(forecast_value + 1.96 * std, 2),
            "accuracy_percent": best["accuracy_percent"],
            "mape": best["mape"],
        }

    @staticmethod
    def district_accuracy_summary(
        db: Session,
        product_id: Optional[int] = None,
        district_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Summarize forecast accuracy for detailed district reporting."""
        query = db.query(ForecastAccuracy).join(
            Forecast,
            Forecast.id == ForecastAccuracy.forecast_id,
        )
        if product_id:
            query = query.filter(Forecast.product_id == product_id)
        if district_id:
            query = query.filter(Forecast.district_id == district_id)
        accuracies = query.all()

        mae_values = [float(row.mae) for row in accuracies if row.mae is not None]
        rmse_values = [float(row.rmse) for row in accuracies if row.rmse is not None]
        mape_values = [float(row.mape) for row in accuracies if row.mape is not None]
        r_squared_values = [float(row.r_squared) for row in accuracies if row.r_squared is not None]

        average = lambda values: round(sum(values) / len(values), 4) if values else 0.0
        mape = average(mape_values)
        return {
            "forecast_count": len(accuracies),
            "mae": average(mae_values),
            "rmse": average(rmse_values),
            "mape": mape,
            "accuracy_percent": round(max(0.0, 100.0 - mape), 2),
            "r_squared": average(r_squared_values),
        }

    @staticmethod
    def create_forecast(
        db: Session,
        user_id: int,
        request: ForecastCreateRequest,
    ) -> Forecast:
        """
        Create a new forecast.

        Args:
            db: Database session
            user_id: User creating forecast
            request: Forecast creation request

        Returns:
            Created Forecast instance

        Raises:
            ValidationError: If validation fails
            ResourceNotFoundError: If references not found
        """
        logger.info(
            f"Creating forecast for product {request.product_id}, "
            f"season {request.season_id}, district {request.district_id}"
        )

        # Validate references
        product = db.query(Product).filter(Product.id == request.product_id).first()
        if not product:
            raise ResourceNotFoundError(f"Product {request.product_id} not found")

        season = db.query(Season).filter(Season.id == request.season_id).first()
        if not season:
            raise ResourceNotFoundError(f"Season {request.season_id} not found")

        district = db.query(District).filter(District.id == request.district_id).first()
        if not district:
            raise ResourceNotFoundError(f"District {request.district_id} not found")

        # Get forecast method
        method = db.query(ForecastMethod).filter(
            ForecastMethod.code == request.forecast_method
        ).first()
        if not method:
            method_names = {
                "SIMPLE_AVG": "Simple Average",
                "EXP_SMOOTH": "Exponential Smoothing",
                "WEIGHTED_AVG": "Weighted Average",
                "LINEAR_REG": "Linear Regression",
                "ARIMA": "ARIMA Time Series",
                "AUTO": "Automatic Model Selection",
            }
            method = ForecastMethod(
                name=method_names.get(str(request.forecast_method), str(request.forecast_method)),
                code=str(request.forecast_method),
                description="Automatically provisioned forecasting method",
                parameters={},
                is_active=True,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(method)
            db.flush()

        try:
            forecast = Forecast(
                product_id=request.product_id,
                season_id=request.season_id,
                district_id=request.district_id,
                method_id=method.id,
                predicted_quantity=request.predicted_quantity,
                confidence_level=request.confidence_level or 0.5,
                forecast_start_date=request.forecast_start_date,
                forecast_end_date=request.forecast_end_date,
                status="DRAFT",
                notes=request.notes,
                created_by=user_id,
                updated_by=user_id,
            )

            db.add(forecast)
            db.flush()

            # Add assumptions
            if request.assumptions:
                for assumption in request.assumptions:
                    forecast_assumption = ForecastAssumption(
                        forecast_id=forecast.id,
                        assumption_key=assumption.assumption_key,
                        assumption_value=assumption.assumption_value,
                        description=assumption.description,
                        created_by=user_id,
                        updated_by=user_id,
                    )
                    db.add(forecast_assumption)

            db.commit()
            db.refresh(forecast)
            logger.info(f"Forecast created successfully: {forecast.id}")
            return forecast

        except Exception as e:
            db.rollback()
            logger.error(f"Error creating forecast: {str(e)}")
            raise

    @staticmethod
    def get_forecast(db: Session, forecast_id: int) -> Forecast:
        """
        Get forecast by ID.

        Args:
            db: Database session
            forecast_id: Forecast ID

        Returns:
            Forecast instance

        Raises:
            ResourceNotFoundError: If not found
        """
        forecast = db.query(Forecast).filter(
            and_(
                Forecast.id == forecast_id,
                Forecast.deleted_at.is_(None),
            )
        ).first()

        if not forecast:
            raise ResourceNotFoundError(f"Forecast {forecast_id} not found")

        return forecast

    @staticmethod
    def list_forecasts(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        product_id: Optional[int] = None,
        season_id: Optional[int] = None,
        district_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> Tuple[List[Forecast], int]:
        """
        List forecasts with filtering.

        Args:
            db: Database session
            skip: Records to skip
            limit: Records to return
            product_id: Filter by product
            season_id: Filter by season
            district_id: Filter by district
            status: Filter by status

        Returns:
            Tuple of (forecasts list, total count)
        """
        query = db.query(Forecast).filter(Forecast.deleted_at.is_(None))

        if product_id:
            query = query.filter(Forecast.product_id == product_id)
        if season_id:
            query = query.filter(Forecast.season_id == season_id)
        if district_id:
            query = query.filter(Forecast.district_id == district_id)
        if status:
            query = query.filter(Forecast.status == status)

        total = query.count()
        forecasts = query.offset(skip).limit(limit).all()

        logger.info(f"Listed {len(forecasts)} forecasts (total: {total})")
        return forecasts, total

    @staticmethod
    def approve_forecast(
        db: Session,
        forecast_id: int,
        user_id: int,
    ) -> Forecast:
        """
        Approve a forecast (change status to APPROVED).

        Args:
            db: Database session
            forecast_id: Forecast ID
            user_id: User approving

        Returns:
            Updated Forecast

        Raises:
            ResourceNotFoundError: If not found
            OperationNotAllowedError: If invalid status transition
        """
        logger.info(f"Approving forecast {forecast_id}")

        forecast = ForecastService.get_forecast(db, forecast_id)

        if forecast.status not in ["DRAFT", "ACTIVE"]:
            raise OperationNotAllowedError(
                f"Cannot approve forecast in {forecast.status} status"
            )

        try:
            forecast.status = "APPROVED"
            forecast.updated_by = user_id
            forecast.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(forecast)
            logger.info(f"Forecast {forecast_id} approved")
            return forecast
        except Exception as e:
            db.rollback()
            logger.error(f"Error approving forecast: {str(e)}")
            raise

    @staticmethod
    def delete_forecast(db: Session, forecast_id: int) -> None:
        """
        Soft delete forecast.

        Args:
            db: Database session
            forecast_id: Forecast ID

        Raises:
            ResourceNotFoundError: If not found
        """
        logger.info(f"Deleting forecast {forecast_id}")

        forecast = ForecastService.get_forecast(db, forecast_id)

        try:
            forecast.deleted_at = datetime.utcnow()
            db.commit()
            logger.info(f"Forecast {forecast_id} deleted")
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting forecast: {str(e)}")
            raise

