"""
Forecast Service Unit Tests

Comprehensive tests for forecasting services.
"""

import pytest
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session

from app.models import (
    HistoricalDemand,
    ForecastMethod,
    Forecast,
    ForecastAccuracy,
    ForecastAssumption,
)
from app.services.forecast_service import (
    HistoricalDataService,
    ForecastMethodService,
    ForecastAccuracyService,
    ForecastService,
)
from app.schemas.forecast_schema import (
    HistoricalDataImportRequest,
    HistoricalDataRecordRequest,
    ForecastCreateRequest,
    ForecastAssumptionRequest,
)
from app.exceptions import (
    ValidationError,
    ResourceNotFoundError,
    OperationNotAllowedError,
)


# ===== Historical Data Tests =====

class TestHistoricalDataImport:
    """Tests for historical data import."""

    def test_import_valid_data(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test importing valid historical data."""
        records = [
            HistoricalDataRecordRequest(
                product_id=test_product_id,
                season_id=test_season_id,
                district_id=test_district_id,
                quantity_purchased=100.0,
                record_date=date.today() - timedelta(days=i),
            )
            for i in range(5)
        ]

        request = HistoricalDataImportRequest(records=records)
        imported = HistoricalDataService.import_historical_data(db, test_user_id, request)

        assert len(imported) == 5
        assert all(r.quantity_purchased == 100.0 for r in imported)

    def test_import_invalid_product(
        self,
        db: Session,
        test_user_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test import with invalid product."""
        record = HistoricalDataRecordRequest(
            product_id=99999,
            season_id=test_season_id,
            district_id=test_district_id,
            quantity_purchased=100.0,
            record_date=date.today(),
        )

        request = HistoricalDataImportRequest(records=[record])

        with pytest.raises(ValidationError):
            HistoricalDataService.import_historical_data(db, test_user_id, request)

    def test_import_multiple_batches(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test importing multiple batches."""
        for batch in range(3):
            records = [
                HistoricalDataRecordRequest(
                    product_id=test_product_id,
                    season_id=test_season_id,
                    district_id=test_district_id,
                    quantity_purchased=100.0 + batch * 10,
                    record_date=date.today() - timedelta(days=i + batch * 10),
                )
                for i in range(5)
            ]
            request = HistoricalDataImportRequest(records=records)
            HistoricalDataService.import_historical_data(db, test_user_id, request)

        # Verify all data imported
        all_data = db.query(HistoricalDemand).all()
        assert len(all_data) >= 15


class TestHistoricalDataRetrieval:
    """Tests for historical data retrieval."""

    def test_get_historical_data_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test retrieving historical data."""
        # Import data first
        records = [
            HistoricalDataRecordRequest(
                product_id=test_product_id,
                season_id=test_season_id,
                district_id=test_district_id,
                quantity_purchased=100.0 + i * 10,
                record_date=date.today() - timedelta(days=i),
            )
            for i in range(12)
        ]
        request = HistoricalDataImportRequest(records=records)
        HistoricalDataService.import_historical_data(db, test_user_id, request)

        # Retrieve data
        data = HistoricalDataService.get_historical_data(db, test_product_id)

        assert len(data) == 12
        assert all(d.product_id == test_product_id for d in data)

    def test_get_historical_data_filtered(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test filtering historical data."""
        records = [
            HistoricalDataRecordRequest(
                product_id=test_product_id,
                season_id=test_season_id,
                district_id=test_district_id,
                quantity_purchased=100.0,
                record_date=date.today() - timedelta(days=i),
            )
            for i in range(5)
        ]
        request = HistoricalDataImportRequest(records=records)
        HistoricalDataService.import_historical_data(db, test_user_id, request)

        # Filter by date range
        start = date.today() - timedelta(days=3)
        end = date.today()
        filtered = HistoricalDataService.get_historical_data(
            db, test_product_id, start_date=start, end_date=end
        )

        assert len(filtered) <= 5


class TestDataValidation:
    """Tests for data validation."""

    def test_validate_good_data(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test validation of good data."""
        # Import 24 months of data
        records = [
            HistoricalDataRecordRequest(
                product_id=test_product_id,
                season_id=test_season_id,
                district_id=test_district_id,
                quantity_purchased=100.0 + (i % 20) * 5,
                record_date=date.today() - timedelta(days=i),
                is_verified=True,
            )
            for i in range(24)
        ]
        request = HistoricalDataImportRequest(records=records)
        HistoricalDataService.import_historical_data(db, test_user_id, request)

        result = HistoricalDataService.validate_historical_data(db, test_product_id)

        assert result["is_valid"] is True
        assert result["total_records"] >= 24

    def test_validate_insufficient_data(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test validation with insufficient data."""
        # Import only 5 records (minimum is 12)
        records = [
            HistoricalDataRecordRequest(
                product_id=test_product_id,
                season_id=test_season_id,
                district_id=test_district_id,
                quantity_purchased=100.0,
                record_date=date.today() - timedelta(days=i),
            )
            for i in range(5)
        ]
        request = HistoricalDataImportRequest(records=records)
        HistoricalDataService.import_historical_data(db, test_user_id, request)

        result = HistoricalDataService.validate_historical_data(db, test_product_id)

        assert result["is_valid"] is False


# ===== Forecasting Method Tests =====

class TestSimpleAverageMethod:
    """Tests for simple average forecasting method."""

    def test_simple_average_basic(self):
        """Test basic simple average calculation."""
        quantities = [100.0, 110.0, 120.0, 115.0, 105.0]
        forecast, confidence = ForecastMethodService.forecast_simple_average(quantities)

        expected = sum(quantities) / len(quantities)
        assert forecast == expected
        assert 0.0 <= confidence <= 1.0

    def test_simple_average_confidence_increases_with_data(self):
        """Test confidence increases with more data."""
        small_data = [100.0, 110.0, 120.0]
        large_data = [100.0] * 100

        _, conf_small = ForecastMethodService.forecast_simple_average(small_data)
        _, conf_large = ForecastMethodService.forecast_simple_average(large_data)

        assert conf_large > conf_small

    def test_simple_average_empty_data(self):
        """Test with empty data."""
        forecast, confidence = ForecastMethodService.forecast_simple_average([])

        assert forecast == 0.0
        assert confidence == 0.0


class TestExponentialSmoothingMethod:
    """Tests for exponential smoothing method."""

    def test_exponential_smoothing_basic(self):
        """Test basic exponential smoothing."""
        quantities = [100.0, 110.0, 120.0, 115.0, 105.0]
        forecast, confidence = ForecastMethodService.forecast_exponential_smoothing(
            quantities, alpha=0.3
        )

        assert forecast > 0
        assert 0.0 <= confidence <= 1.0

    def test_exponential_smoothing_different_alphas(self):
        """Test with different smoothing parameters."""
        quantities = [100.0, 110.0, 120.0, 115.0, 105.0]

        forecast_low, _ = ForecastMethodService.forecast_exponential_smoothing(
            quantities, alpha=0.1
        )
        forecast_high, _ = ForecastMethodService.forecast_exponential_smoothing(
            quantities, alpha=0.9
        )

        # Both should be valid forecasts
        assert forecast_low > 0
        assert forecast_high > 0

    def test_exponential_smoothing_single_value(self):
        """Test with single value."""
        forecast, confidence = ForecastMethodService.forecast_exponential_smoothing([100.0])

        # Should fall back to simple average
        assert forecast == 100.0


class TestWeightedAverageMethod:
    """Tests for weighted average method."""

    def test_weighted_average_equal_weights(self):
        """Test weighted average with equal weights."""
        quantities = [100.0, 110.0, 120.0]
        weights = [1.0, 1.0, 1.0]

        forecast, _ = ForecastMethodService.forecast_weighted_average(quantities, weights)

        expected = sum(q * w for q, w in zip(quantities, weights)) / sum(weights)
        assert forecast == expected

    def test_weighted_average_recency_weights(self):
        """Test with recency-based weights."""
        quantities = [100.0, 110.0, 120.0]

        forecast, confidence = ForecastMethodService.forecast_weighted_average(quantities)

        assert forecast > 0
        assert 0.0 <= confidence <= 1.0


class TestLinearRegressionMethod:
    """Tests for linear regression method."""

    def test_linear_regression_increasing_trend(self):
        """Test linear regression with increasing trend."""
        quantities = [100.0, 110.0, 120.0, 130.0, 140.0]
        forecast, confidence = ForecastMethodService.forecast_linear_regression(quantities)

        assert forecast > quantities[-1]  # Should forecast higher than last value

    def test_linear_regression_stability(self):
        """Test linear regression with stable data."""
        quantities = [100.0] * 10
        forecast, _ = ForecastMethodService.forecast_linear_regression(quantities)

        assert forecast == pytest.approx(100.0, rel=0.01)

    def test_linear_regression_minimum_data(self):
        """Test with minimum data."""
        quantities = [100.0, 110.0]
        forecast, _ = ForecastMethodService.forecast_linear_regression(quantities)

        assert forecast > 0


# ===== Accuracy Metrics Tests =====

class TestAccuracyMetrics:
    """Tests for accuracy metric calculations."""

    def test_mae_calculation(self):
        """Test Mean Absolute Error calculation."""
        forecasts = [100.0, 110.0, 120.0]
        actuals = [105.0, 115.0, 118.0]

        mae = ForecastAccuracyService.calculate_mae(forecasts, actuals)

        expected = (5.0 + 5.0 + 2.0) / 3
        assert mae == pytest.approx(expected)

    def test_rmse_calculation(self):
        """Test Root Mean Square Error calculation."""
        forecasts = [100.0, 110.0, 120.0]
        actuals = [105.0, 115.0, 118.0]

        rmse = ForecastAccuracyService.calculate_rmse(forecasts, actuals)

        expected = ((5 ** 2 + 5 ** 2 + 2 ** 2) / 3) ** 0.5
        assert rmse == pytest.approx(expected)

    def test_mape_calculation(self):
        """Test Mean Absolute Percentage Error calculation."""
        forecasts = [100.0, 110.0]
        actuals = [110.0, 100.0]

        mape = ForecastAccuracyService.calculate_mape(forecasts, actuals)

        assert 0 <= mape <= 100  # Percentage

    def test_r_squared_perfect_fit(self):
        """Test R-squared with perfect fit."""
        forecasts = [100.0, 110.0, 120.0]
        actuals = [100.0, 110.0, 120.0]

        r_squared = ForecastAccuracyService.calculate_r_squared(forecasts, actuals)

        assert r_squared == pytest.approx(1.0)

    def test_r_squared_poor_fit(self):
        """Test R-squared with poor fit."""
        forecasts = [100.0, 100.0, 100.0]
        actuals = [50.0, 150.0, 200.0]

        r_squared = ForecastAccuracyService.calculate_r_squared(forecasts, actuals)

        assert r_squared < 0  # Worse than mean


# ===== Forecast Service Tests =====

class TestForecastCreation:
    """Tests for forecast creation."""

    def test_create_forecast_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test successful forecast creation."""
        # Create forecast method
        method = ForecastMethod(
            name="Simple Average",
            code="SIMPLE_AVG",
            is_active=True,
            created_by=test_user_id,
            updated_by=test_user_id,
        )
        db.add(method)
        db.commit()

        request = ForecastCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            district_id=test_district_id,
            forecast_method="SIMPLE_AVG",
            predicted_quantity=500.0,
            confidence_level=0.8,
            forecast_start_date=date.today(),
            forecast_end_date=date.today() + timedelta(days=30),
        )

        forecast = ForecastService.create_forecast(db, test_user_id, request)

        assert forecast.id is not None
        assert forecast.predicted_quantity == 500.0
        assert forecast.status == "DRAFT"

    def test_create_forecast_with_assumptions(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test forecast creation with assumptions."""
        method = ForecastMethod(
            name="Simple Average",
            code="SIMPLE_AVG",
            is_active=True,
            created_by=test_user_id,
            updated_by=test_user_id,
        )
        db.add(method)
        db.commit()

        assumptions = [
            ForecastAssumptionRequest(
                assumption_key="weather",
                assumption_value="normal",
            ),
            ForecastAssumptionRequest(
                assumption_key="market_conditions",
                assumption_value="stable",
            ),
        ]

        request = ForecastCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            district_id=test_district_id,
            forecast_method="SIMPLE_AVG",
            predicted_quantity=500.0,
            forecast_start_date=date.today(),
            forecast_end_date=date.today() + timedelta(days=30),
            assumptions=assumptions,
        )

        forecast = ForecastService.create_forecast(db, test_user_id, request)

        assert len(forecast.assumptions) == 2

    def test_create_forecast_invalid_product(
        self,
        db: Session,
        test_user_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test forecast creation with invalid product."""
        method = ForecastMethod(
            name="Simple Average",
            code="SIMPLE_AVG",
            is_active=True,
            created_by=test_user_id,
            updated_by=test_user_id,
        )
        db.add(method)
        db.commit()

        request = ForecastCreateRequest(
            product_id=99999,
            season_id=test_season_id,
            district_id=test_district_id,
            forecast_method="SIMPLE_AVG",
            predicted_quantity=500.0,
            forecast_start_date=date.today(),
            forecast_end_date=date.today() + timedelta(days=30),
        )

        with pytest.raises(ResourceNotFoundError):
            ForecastService.create_forecast(db, test_user_id, request)


class TestForecastRetrieval:
    """Tests for forecast retrieval."""

    def test_get_forecast_success(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test retrieving forecast."""
        method = ForecastMethod(
            name="Simple Average",
            code="SIMPLE_AVG",
            is_active=True,
            created_by=test_user_id,
            updated_by=test_user_id,
        )
        db.add(method)
        db.commit()

        request = ForecastCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            district_id=test_district_id,
            forecast_method="SIMPLE_AVG",
            predicted_quantity=500.0,
            forecast_start_date=date.today(),
            forecast_end_date=date.today() + timedelta(days=30),
        )

        created = ForecastService.create_forecast(db, test_user_id, request)
        retrieved = ForecastService.get_forecast(db, created.id)

        assert retrieved.id == created.id

    def test_get_nonexistent_forecast(self, db: Session):
        """Test retrieving non-existent forecast."""
        with pytest.raises(ResourceNotFoundError):
            ForecastService.get_forecast(db, 99999)


class TestForecastApproval:
    """Tests for forecast approval."""

    def test_approve_draft_forecast(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test approving a draft forecast."""
        method = ForecastMethod(
            name="Simple Average",
            code="SIMPLE_AVG",
            is_active=True,
            created_by=test_user_id,
            updated_by=test_user_id,
        )
        db.add(method)
        db.commit()

        request = ForecastCreateRequest(
            product_id=test_product_id,
            season_id=test_season_id,
            district_id=test_district_id,
            forecast_method="SIMPLE_AVG",
            predicted_quantity=500.0,
            forecast_start_date=date.today(),
            forecast_end_date=date.today() + timedelta(days=30),
        )

        forecast = ForecastService.create_forecast(db, test_user_id, request)
        approved = ForecastService.approve_forecast(db, forecast.id, test_user_id)

        assert approved.status == "APPROVED"


class TestForecastListing:
    """Tests for forecast listing."""

    def test_list_forecasts(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_season_id: int,
        test_district_id: int,
    ):
        """Test listing forecasts."""
        # Create method
        method = ForecastMethod(
            name="Simple Average",
            code="SIMPLE_AVG",
            is_active=True,
            created_by=test_user_id,
            updated_by=test_user_id,
        )
        db.add(method)
        db.commit()

        # Create multiple forecasts
        for i in range(5):
            request = ForecastCreateRequest(
                product_id=test_product_id,
                season_id=test_season_id,
                district_id=test_district_id,
                forecast_method="SIMPLE_AVG",
                predicted_quantity=500.0 + i * 10,
                forecast_start_date=date.today(),
                forecast_end_date=date.today() + timedelta(days=30),
            )
            ForecastService.create_forecast(db, test_user_id, request)

        forecasts, total = ForecastService.list_forecasts(db)

        assert total >= 5

