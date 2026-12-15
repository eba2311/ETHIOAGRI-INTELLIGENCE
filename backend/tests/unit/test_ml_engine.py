"""
ML Forecasting Engine & Service Tests

Covers the pure engine (metrics, feature engineering, time-aware validation,
model selection, intervals) and the persistence service (engine → DB →
Forecast/Accuracy) against an in-memory SQLite database.
"""

import pytest
from sqlalchemy.orm import Session

from app.ml import dataset, metrics
from app.ml.engine import EngineConfig, run_forecast
from app.ml.models import MODEL_REGISTRY
from app.models import (
    Forecast,
    MLModel,
    PredictionJob,
    PredictionResult,
    HistoricalDemand,
)
from app.schemas.ml_forecast_schema import MLBacktestRequest, MLGenerateRequest
from app.services.ml_forecast_service import MLForecastService


# --------------------------------------------------------------------------- #
# Fixtures / helpers
# --------------------------------------------------------------------------- #
def _panel(district_ids=(1, 2), product_ids=(10,), years=range(2021, 2026)):
    """Synthetic district x product panel with a clean upward trend."""
    records = []
    for district in district_ids:
        for product in product_ids:
            base = 100.0 + district * 10.0 + product
            for step, year in enumerate(years):
                records.append(
                    {
                        "district_id": district,
                        "product_id": product,
                        "season_id": year,
                        "season_order": dataset.season_order(year, 1),
                        "actual": base * (1.0 + 0.1 * step),
                        "planned": None,
                    }
                )
    return records


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #
class TestMetrics:
    def test_basic_metrics(self):
        actual = [100, 200, 300]
        predicted = [110, 190, 330]
        assert metrics.mae(actual, predicted) == pytest.approx(16.6667, rel=1e-3)
        assert metrics.rmse(actual, predicted) == pytest.approx(19.1489, rel=1e-3)
        assert metrics.wape(actual, predicted) == pytest.approx(8.3333, rel=1e-3)
        assert metrics.bias(actual, predicted) == pytest.approx(5.0, rel=1e-3)

    def test_perfect_forecast(self):
        values = [10, 20, 30, 40]
        assert metrics.mae(values, values) == 0.0
        assert metrics.wape(values, values) == 0.0
        assert metrics.r2(values, values) == pytest.approx(1.0)

    def test_zero_actuals_do_not_break_wape_or_mape(self):
        # WAPE is volume-weighted so genuine zeros are safe.
        assert metrics.wape([0, 0, 100], [5, 5, 100]) == pytest.approx(10.0)
        # MAPE skips zero actuals rather than dividing by zero.
        assert metrics.mape([0, 100], [5, 110]) == pytest.approx(10.0)

    def test_evaluate_bundle(self):
        result = metrics.evaluate([100, 200], [90, 210])
        for key in ("mae", "rmse", "wape", "mape", "smape", "bias", "r2", "samples"):
            assert key in result
        assert result["samples"] == 2

    def test_interval_coverage(self):
        coverage = metrics.interval_coverage(
            [10, 20, 30], [8, 18, 100], [12, 22, 110]
        )
        assert coverage == pytest.approx(2 / 3)


# --------------------------------------------------------------------------- #
# Dataset / feature engineering
# --------------------------------------------------------------------------- #
class TestDataset:
    def test_season_order_is_monotonic(self):
        assert dataset.season_order(2024, 1) < dataset.season_order(2024, 2)
        assert dataset.season_order(2024, 2) < dataset.season_order(2025, 1)

    def test_supervised_rows_only_use_past_history(self):
        rows, seasons = dataset.build_supervised(_panel())
        assert seasons == sorted(seasons)
        for row in rows:
            assert len(row["features"]) == len(dataset.FEATURE_NAMES)
            last_history = max(h["season_order"] for h in row["history"])
            assert last_history < row["season_order"]

    def test_duplicate_observations_are_aggregated(self):
        records = [
            {"district_id": 1, "product_id": 1, "season_id": 1, "season_order": 20211, "actual": 50.0},
            {"district_id": 1, "product_id": 1, "season_id": 1, "season_order": 20211, "actual": 70.0},
            {"district_id": 1, "product_id": 1, "season_id": 2, "season_order": 20221, "actual": 150.0},
        ]
        rows, _ = dataset.build_supervised(records)
        assert len(rows) == 1
        assert rows[0]["history"][0]["actual"] == pytest.approx(120.0)
        assert rows[0]["target"] == pytest.approx(150.0)

    def test_prediction_rows_exclude_target_season(self):
        rows = dataset.build_prediction_rows(_panel(), target_season_order=20261)
        assert len(rows) == 2  # two districts
        for row in rows:
            assert all(h["season_order"] < 20261 for h in row["history"])
            assert len(row["features"]) == len(dataset.FEATURE_NAMES)

    def test_first_season_is_not_supervised(self):
        rows, _ = dataset.build_supervised(_panel(years=range(2024, 2025)))
        assert rows == []


# --------------------------------------------------------------------------- #
# Engine
# --------------------------------------------------------------------------- #
class TestEngine:
    def test_forward_forecast_shape_and_intervals(self):
        result = run_forecast(_panel(), target_season_order=20261)
        assert result["target_season_order"] == 20261
        assert len(result["predictions"]) == 2
        assert result["best_model"]["code"] in MODEL_REGISTRY
        for prediction in result["predictions"]:
            assert prediction["lower_bound"] <= prediction["predicted"] <= prediction["upper_bound"]
            assert prediction["predicted"] >= 0

    def test_backtest_reports_out_of_sample_accuracy(self):
        result = run_forecast(_panel(), target_season_order=20251)
        assert result["is_backtest"] is True
        assert result["metrics"]["backtest"] is not None
        assert result["metrics"]["backtest"]["samples"] == 2
        for prediction in result["predictions"]:
            assert "actual" in prediction

    def test_reproducible_with_fixed_seed(self):
        config = EngineConfig(candidates=["naive_previous", "linear_regression"], random_state=7)
        first = run_forecast(_panel(), target_season_order=20261, config=config)
        second = run_forecast(_panel(), target_season_order=20261, config=config)
        first_values = [p["predicted"] for p in first["predictions"]]
        second_values = [p["predicted"] for p in second["predictions"]]
        assert first_values == second_values

    def test_naive_fallback_with_insufficient_history(self):
        records = [
            {"district_id": 1, "product_id": 1, "season_id": 1, "season_order": 20241, "actual": 100.0},
            {"district_id": 1, "product_id": 1, "season_id": 2, "season_order": 20251, "actual": 120.0},
        ]
        result = run_forecast(records, target_season_order=20251)
        assert result["best_model"]["code"] == "naive_previous"
        assert result["metrics"]["backtest"]["samples"] == 1

    def test_empty_records_raise(self):
        with pytest.raises(ValueError):
            run_forecast([])

    def test_available_candidates_reported(self):
        result = run_forecast(_panel(), target_season_order=20261)
        codes = {c["code"] for c in result["candidate_models"]}
        assert "naive_previous" in codes
        assert "linear_regression" in codes


# --------------------------------------------------------------------------- #
# Service (DB integration)
# --------------------------------------------------------------------------- #
class TestMLForecastService:
    @staticmethod
    def _seed(db: Session, product_id, district_id, season_factory, user_id):
        seasons = []
        for year, qty in ((2022, 100.0), (2023, 110.0), (2024, 120.0), (2025, 130.0)):
            season = season_factory(
                name=f"Kiremt {year}",
                code=f"KIR{year}",
                year=year,
                season_number=1,
            )
            seasons.append(season)
            db.add(
                HistoricalDemand(
                    product_id=product_id,
                    season_id=season.id,
                    district_id=district_id,
                    quantity_purchased=qty,
                    record_date=season.start_date,
                    data_source="TEST",
                    is_verified=True,
                    created_by=user_id,
                )
            )
        db.commit()
        return seasons

    def test_backtest_and_generate_persist(
        self,
        db: Session,
        test_user_id: int,
        test_product_id: int,
        test_district_id: int,
        create_test_season,
    ):
        seasons = self._seed(
            db, test_product_id, test_district_id, create_test_season, test_user_id
        )

        backtest = MLForecastService.backtest(db, test_user_id, MLBacktestRequest())
        assert backtest["records_loaded"] == len(seasons)
        assert backtest["is_backtest"] is True
        assert len(backtest["predictions"]) == 1
        assert backtest["metrics"]["backtest"] is not None
        # Default backtest does not persist.
        assert db.query(PredictionJob).count() == 0

        future = create_test_season(name="Kiremt 2026", code="KIR2026", year=2026, season_number=1)
        generated = MLForecastService.generate(
            db,
            test_user_id,
            MLGenerateRequest(target_season_id=future.id, persist=True, persist_forecasts=True),
        )

        persisted = generated["persisted"]
        assert persisted["job_id"] is not None
        assert persisted["prediction_results"] == 1
        assert persisted["forecasts_created"] == 1

        forecast = db.query(Forecast).one()
        assert forecast.season_id == future.id
        assert forecast.district_id == test_district_id
        assert forecast.product_id == test_product_id
        assert forecast.predicted_quantity >= 0
        assert forecast.predicted_quantity == pytest.approx(
            generated["predictions"][0]["predicted"]
        )
        # Serialization fix: Forecast exposes the method code attribute.
        assert forecast.forecast_method == persisted["forecast_method_code"]

        assert db.query(MLModel).count() == 1
        assert db.query(PredictionJob).count() == 1
        assert db.query(PredictionResult).count() == 1

        # Re-running updates rather than duplicating.
        regenerated = MLForecastService.generate(
            db,
            test_user_id,
            MLGenerateRequest(target_season_id=future.id, persist=True, persist_forecasts=True),
        )
        assert regenerated["persisted"]["forecasts_updated"] == 1
        assert regenerated["persisted"]["forecasts_created"] == 0
        assert db.query(Forecast).count() == 1

        runs = MLForecastService.list_runs(db)
        assert runs["total"] == 2
        run_detail = MLForecastService.get_run(db, persisted["job_id"])
        assert run_detail["result_count"] == 1
        assert run_detail["metrics"] is not None

        results = MLForecastService.get_results(db, persisted["job_id"])
        assert results["total"] == 1
        assert results["items"][0]["product_id"] == test_product_id

        models = MLForecastService.list_models(db)
        # Each generate run registers a new versioned MLModel (first + rerun).
        assert models["total"] == 2

        summary = MLForecastService.district_summary(db, test_district_id)
        assert summary["forecast_count"] == 1
        assert summary["total_predicted_quantity"] >= 0

    def test_available_models_lists_naive(self):
        items = MLForecastService.available_models()
        by_code = {item["code"]: item for item in items}
        assert "naive_previous" in by_code
        assert by_code["naive_previous"]["available"] is True

    def test_generate_without_history_raises(self, db: Session, test_user_id: int, create_test_season):
        future = create_test_season(name="Belg 2027", code="BEL2027", year=2027, season_number=1)
        with pytest.raises(Exception):
            MLForecastService.generate(
                db,
                test_user_id,
                MLGenerateRequest(target_season_id=future.id, persist=False),
            )
