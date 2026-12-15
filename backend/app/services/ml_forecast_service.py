"""
ML Forecast Service — Phase 18

Bridges the pure-NumPy forecasting engine (:mod:`app.ml`) to persistent storage:

- loads and filters historical demand from ``historical_demand`` and attaches
  the monotonic season ordering required by the engine;
- runs model selection / backtesting and persists a versioned ``MLModel``;
- records every prediction as a ``PredictionJob`` + ``PredictionResult``;
- materialises ``Forecast`` rows (with assumptions and accuracy) that the rest
  of the platform (dashboards, approvals, purchasing) already consumes;
- exposes read APIs for run history, results, models and district summaries.

The service is deliberately additive: it reuses the existing tables and never
mutates the legacy ``ForecastService`` behaviour.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ml import models as ml_models
from app.ml.dataset import FEATURE_NAMES, season_order
from app.ml.engine import EngineConfig, run_forecast
from app.models import (
    Forecast,
    ForecastAccuracy,
    ForecastAssumption,
    ForecastMethod,
    HistoricalDemand,
    MLModel,
    PredictionJob,
    PredictionResult,
    Season,
)
from app.exceptions import ResourceNotFoundError, ValidationError

logger = logging.getLogger(__name__)


# Stable mapping from engine model codes to persisted ForecastMethod codes.
# ForecastMethod.code is String(20), so codes are kept short.
MODEL_METHOD_META: Dict[str, Dict[str, str]] = {
    "naive_previous": {
        "code": "NAIVE",
        "name": "Naive (Previous Season)",
        "description": "Seasonal persistence baseline: next season equals the most recent observed season.",
    },
    "linear_regression": {
        "code": "LINEAR_REG",
        "name": "Linear Regression",
        "description": "Ordinary least squares on lag, rolling, trend and series features.",
    },
    "random_forest": {
        "code": "RANDOM_FOREST",
        "name": "Random Forest",
        "description": "Bagged decision trees capturing non-linear seasonality and interactions.",
    },
    "hist_gradient_boosting": {
        "code": "GRADIENT_BOOST",
        "name": "Gradient Boosting (Hist)",
        "description": "Histogram-based gradient boosting for tabular demand.",
    },
    "xgboost": {
        "code": "XGBOOST",
        "name": "XGBoost",
        "description": "Extreme gradient boosting (optional backend).",
    },
}

DEFAULT_CONFIDENCE = 0.95


def _iso(value) -> Optional[str]:
    """Serialise a date/datetime to ISO-8601, tolerating ``None``."""
    return value.isoformat() if value is not None else None


def _serialize_season(season: Optional[Season]) -> Optional[Dict[str, Any]]:
    if season is None:
        return None
    return {
        "id": season.id,
        "name": season.name,
        "code": season.code,
        "year": season.year,
        "season_number": season.season_number,
        "season_order": season_order(season.year, season.season_number),
        "start_date": _iso(season.start_date),
        "end_date": _iso(season.end_date),
        "status": season.status,
        "is_active": season.is_active,
    }


class MLForecastService:
    """District x product ML demand forecasting, persistence and reporting."""

    # ------------------------------------------------------------------ #
    # Data loading
    # ------------------------------------------------------------------ #
    @staticmethod
    def _load_records(
        db: Session,
        product_ids: Optional[List[int]] = None,
        district_ids: Optional[List[int]] = None,
        season_ids: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Load historical demand as engine-ready records.

        Each record carries ``district_id``, ``product_id``, ``season_id``, a
        monotonic ``season_order`` and the observed ``actual`` quantity.
        ``planned`` is intentionally ``None`` because ``HistoricalDemand`` does
        not store an operational plan — the engine falls back to lag-1 actual.
        """
        query = (
            db.query(HistoricalDemand, Season)
            .join(Season, HistoricalDemand.season_id == Season.id)
            .filter(HistoricalDemand.deleted_at.is_(None))
        )
        if product_ids:
            query = query.filter(HistoricalDemand.product_id.in_(product_ids))
        if district_ids:
            query = query.filter(HistoricalDemand.district_id.in_(district_ids))
        if season_ids:
            query = query.filter(HistoricalDemand.season_id.in_(season_ids))

        records: List[Dict[str, Any]] = []
        for demand, season in query.all():
            records.append(
                {
                    "district_id": demand.district_id,
                    "product_id": demand.product_id,
                    "season_id": demand.season_id,
                    "season_order": season_order(season.year, season.season_number),
                    "actual": float(demand.quantity_purchased or 0.0),
                    "planned": None,
                }
            )

        logger.info("ML forecast loaded %s historical rows for engine", len(records))
        return records

    @staticmethod
    def _resolve_target_season(db: Session, target_season_id: Optional[int]) -> Season:
        """Resolve the season to forecast (explicit → active → latest)."""
        if target_season_id is not None:
            season = db.query(Season).filter(Season.id == target_season_id).first()
            if not season:
                raise ResourceNotFoundError("Season", str(target_season_id))
            return season

        season = (
            db.query(Season)
            .filter(Season.is_active.is_(True))
            .order_by(Season.year.desc(), Season.season_number.desc())
            .first()
        )
        if season:
            return season

        season = db.query(Season).order_by(Season.year.desc(), Season.season_number.desc()).first()
        if not season:
            raise ValidationError("No agricultural season is configured; seed seasons first")
        return season

    @staticmethod
    def _find_season_by_order(db: Session, order: int) -> Optional[Season]:
        """Look up a season by ``year*10 + season_number``."""
        year, number = divmod(int(order), 10)
        return (
            db.query(Season)
            .filter(Season.year == year, Season.season_number == number)
            .first()
        )

    # ------------------------------------------------------------------ #
    # Persistence helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _get_or_create_method(db: Session, model_code: str) -> ForecastMethod:
        meta = MODEL_METHOD_META.get(
            model_code,
            {"code": model_code.upper()[:20], "name": model_code, "description": ""},
        )
        method = db.query(ForecastMethod).filter(ForecastMethod.code == meta["code"]).first()
        if method:
            return method
        method = ForecastMethod(
            name=meta["name"],
            code=meta["code"],
            description=meta["description"],
            parameters={"engine": "app.ml", "model_code": model_code},
            is_active=True,
        )
        db.add(method)
        db.flush()
        logger.info("Created forecast method %s for model %s", method.code, model_code)
        return method

    @staticmethod
    def _register_model(
        db: Session,
        user_id: Optional[int],
        result: Dict[str, Any],
        method: ForecastMethod,
    ) -> MLModel:
        code = result["best_model"]["code"]
        version = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        metrics_payload = {
            "validation": result["metrics"].get("validation"),
            "naive_validation": result["metrics"].get("naive_validation"),
            "training_fit": result["metrics"].get("training_fit"),
            "backtest": result["metrics"].get("backtest"),
        }
        model = MLModel(
            name=f"demand_forecast_{code}",
            version=version,
            model_type=code,
            description=MODEL_METHOD_META.get(code, {}).get("description"),
            training_rows=result["counts"].get("final_fit_rows"),
            hyperparameters={
                "config": result.get("config"),
                "counts": result.get("counts"),
                "intervals": result.get("intervals"),
                "feature_importances": result.get("feature_importances"),
                "forecast_method_code": method.code,
            },
            metrics=metrics_payload,
            feature_names=FEATURE_NAMES,
            is_active=True,
            trained_by=user_id,
        )
        db.add(model)
        db.flush()

        # Enforce a single active version per model name.
        db.query(MLModel).filter(
            MLModel.name == model.name,
            MLModel.id != model.id,
        ).update({MLModel.is_active: False}, synchronize_session=False)

        return model

    @staticmethod
    def _upsert_forecast(
        db: Session,
        target: Season,
        method_id: int,
        prediction: Dict[str, Any],
        user_id: Optional[int],
        notes: Optional[str],
    ) -> tuple[Forecast, bool]:
        """Create or update a Forecast for the given series/season/method."""
        existing = (
            db.query(Forecast)
            .filter(
                Forecast.product_id == prediction["product_id"],
                Forecast.season_id == target.id,
                Forecast.district_id == prediction["district_id"],
                Forecast.method_id == method_id,
                Forecast.deleted_at.is_(None),
            )
            .first()
        )

        if existing is not None:
            existing.predicted_quantity = float(prediction["predicted"])
            existing.confidence_level = DEFAULT_CONFIDENCE
            existing.forecast_start_date = target.start_date
            existing.forecast_end_date = target.end_date
            existing.notes = notes or existing.notes
            existing.updated_by = user_id
            existing.updated_at = datetime.utcnow()
            db.add(existing)
            return existing, False

        forecast = Forecast(
            product_id=prediction["product_id"],
            season_id=target.id,
            district_id=prediction["district_id"],
            method_id=method_id,
            predicted_quantity=float(prediction["predicted"]),
            confidence_level=DEFAULT_CONFIDENCE,
            forecast_start_date=target.start_date,
            forecast_end_date=target.end_date,
            status="DRAFT",
            notes=notes,
            created_by=user_id,
            updated_by=user_id,
        )
        db.add(forecast)
        db.flush()
        return forecast, True

    @staticmethod
    def _write_assumptions(
        db: Session,
        forecast: Forecast,
        result: Dict[str, Any],
        method: ForecastMethod,
        user_id: Optional[int],
    ) -> int:
        """Replace the forecast's assumptions with the current run's metadata."""
        db.query(ForecastAssumption).filter(
            ForecastAssumption.forecast_id == forecast.id
        ).delete(synchronize_session=False)

        validation = result["metrics"].get("validation") or {}
        intervals = result.get("intervals") or {}
        counts = result.get("counts") or {}
        items = [
            ("model_code", result["best_model"]["code"], "Winning model selected by lowest WAPE"),
            ("validation_wape", str(validation.get("wape", 0.0)), "Holdout WAPE (%)"),
            ("validation_mae", str(validation.get("mae", 0.0)), "Holdout MAE"),
            (
                "interval",
                "z={z}; sigma_abs={sa}; sigma_rel={sr}".format(
                    z=intervals.get("z"),
                    sa=intervals.get("sigma_abs"),
                    sr=intervals.get("sigma_rel"),
                ),
                "Prediction interval parameters (absolute + relative residual spread)",
            ),
            ("training_rows", str(counts.get("final_fit_rows", 0)), "Supervised rows used for final fit"),
            ("forecast_method", method.code, "Persisted ForecastMethod code"),
        ]

        created = 0
        for key, value, description in items:
            db.add(
                ForecastAssumption(
                    forecast_id=forecast.id,
                    assumption_key=key[:100],
                    assumption_value=str(value)[:500],
                    description=description,
                    created_by=user_id,
                    updated_by=user_id,
                )
            )
            created += 1
        return created

    @staticmethod
    def _upsert_accuracy(
        db: Session,
        forecast: Forecast,
        prediction: Dict[str, Any],
        user_id: Optional[int],
    ) -> None:
        """Store actual-vs-forecast accuracy when the target season is observed."""
        actual = prediction.get("actual")
        if actual is None:
            return
        error = float(actual) - float(prediction["predicted"])
        mae = abs(error)
        mape = (mae / float(actual) * 100.0) if actual else 0.0

        record = (
            db.query(ForecastAccuracy)
            .filter(ForecastAccuracy.forecast_id == forecast.id)
            .first()
        )
        if record is None:
            record = ForecastAccuracy(forecast_id=forecast.id, created_by=user_id, updated_by=user_id)
            db.add(record)

        record.actual_quantity = float(actual)
        record.mae = round(mae, 4)
        record.rmse = round(mae, 4)
        record.mape = round(mape, 4)
        record.r_squared = None
        record.calculated_at = datetime.utcnow()

    @staticmethod
    def _persist(
        db: Session,
        user_id: Optional[int],
        target: Season,
        result: Dict[str, Any],
        rows_in: int,
        request,
        duration: float,
    ) -> Dict[str, Any]:
        """Persist a completed forecast run and its outputs."""
        predictions = result.get("predictions", [])
        method = MLForecastService._get_or_create_method(db, result["best_model"]["code"])
        model = MLForecastService._register_model(db, user_id, result, method)

        finished = datetime.utcnow()
        job = PredictionJob(
            ml_model_id=model.id,
            job_type="demand_forecast",
            status="COMPLETED",
            input_params={
                "target_season_id": target.id,
                "target_season_order": result["target_season_order"],
                "best_model": result["best_model"],
                "selection_holdout_season": result["selection_holdout_season"],
                "candidates": result["config"].get("candidates"),
                "is_backtest": result["is_backtest"],
            },
            rows_in=rows_in,
            rows_out=len(predictions),
            started_at=finished,
            finished_at=finished,
            duration_seconds=round(duration, 3),
            triggered_by=user_id,
        )
        db.add(job)
        db.flush()

        persist_forecasts = getattr(request, "persist_forecasts", True)
        notes = getattr(request, "notes", None) or (
            f"ML forecast via {result['best_model']['label']}"
        )

        prediction_results = 0
        forecasts_created = 0
        forecasts_updated = 0
        assumptions_written = 0
        accuracy_written = 0

        for prediction in predictions:
            db.add(
                PredictionResult(
                    job_id=job.id,
                    entity_type="district_product",
                    entity_id=int(prediction["district_id"]),
                    prediction_date=target.start_date,
                    predicted_value=float(prediction["predicted"]),
                    lower_bound=float(prediction["lower_bound"]),
                    upper_bound=float(prediction["upper_bound"]),
                    confidence=DEFAULT_CONFIDENCE,
                    extra={
                        "product_id": prediction["product_id"],
                        "season_id": target.id,
                        "season_order": result["target_season_order"],
                        "interval_width": prediction.get("interval_width"),
                        "actual": prediction.get("actual"),
                        "error": prediction.get("error"),
                    },
                )
            )
            prediction_results += 1

            if not persist_forecasts:
                continue

            forecast, is_new = MLForecastService._upsert_forecast(
                db, target, method.id, prediction, user_id, notes
            )
            if is_new:
                forecasts_created += 1
            else:
                forecasts_updated += 1

            assumptions_written += MLForecastService._write_assumptions(
                db, forecast, result, method, user_id
            )
            if prediction.get("actual") is not None:
                MLForecastService._upsert_accuracy(db, forecast, prediction, user_id)
                accuracy_written += 1

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(job)
        db.refresh(model)

        logger.info(
            "ML forecast persisted: job=%s model=%s predictions=%s forecasts(+%s/~%s)",
            job.id,
            model.id,
            prediction_results,
            forecasts_created,
            forecasts_updated,
        )

        return {
            "job_id": job.id,
            "ml_model_id": model.id,
            "model_version": model.version,
            "forecast_method_id": method.id,
            "forecast_method_code": method.code,
            "prediction_results": prediction_results,
            "forecasts_created": forecasts_created,
            "forecasts_updated": forecasts_updated,
            "assumptions_written": assumptions_written,
            "accuracy_records": accuracy_written,
        }

    # ------------------------------------------------------------------ #
    # Commands
    # ------------------------------------------------------------------ #
    @staticmethod
    def generate(
        db: Session,
        user_id: Optional[int],
        request,
    ) -> Dict[str, Any]:
        """Generate forward forecasts for a target season and persist them."""
        target = MLForecastService._resolve_target_season(db, getattr(request, "target_season_id", None))
        target_order = season_order(target.year, target.season_number)

        records = MLForecastService._load_records(
            db,
            product_ids=getattr(request, "product_ids", None),
            district_ids=getattr(request, "district_ids", None),
            season_ids=getattr(request, "history_season_ids", None),
        )
        if not records:
            raise ValidationError("No historical demand records match the requested filters")

        config = EngineConfig(
            candidates=getattr(request, "candidates", None),
            random_state=getattr(request, "random_state", 42),
            interval_z=getattr(request, "interval_z", 1.96),
        )

        started = time.perf_counter()
        try:
            result = run_forecast(
                records,
                target_season_order=target_order,
                config=config,
                target_season_id=target.id,
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        duration = time.perf_counter() - started

        result["target_season"] = _serialize_season(target)
        result["records_loaded"] = len(records)
        result["duration_seconds"] = round(duration, 3)
        result["mode"] = "generate"

        if getattr(request, "persist", True):
            result["persisted"] = MLForecastService._persist(
                db, user_id, target, result, len(records), request, duration
            )

        return result

    @staticmethod
    def backtest(
        db: Session,
        user_id: Optional[int],
        request,
    ) -> Dict[str, Any]:
        """Backtest the latest (or a specified) observed season."""
        records = MLForecastService._load_records(
            db,
            product_ids=getattr(request, "product_ids", None),
            district_ids=getattr(request, "district_ids", None),
            season_ids=getattr(request, "history_season_ids", None),
        )
        if not records:
            raise ValidationError("No historical demand records match the requested filters")

        explicit_id = getattr(request, "target_season_id", None)
        if explicit_id is not None:
            target = MLForecastService._resolve_target_season(db, explicit_id)
            target_order = season_order(target.year, target.season_number)
        else:
            target_order = max(int(r["season_order"]) for r in records)
            target = MLForecastService._find_season_by_order(db, target_order)

        config = EngineConfig(
            candidates=getattr(request, "candidates", None),
            random_state=getattr(request, "random_state", 42),
            interval_z=getattr(request, "interval_z", 1.96),
        )

        started = time.perf_counter()
        try:
            result = run_forecast(
                records,
                target_season_order=target_order,
                config=config,
                target_season_id=(target.id if target else None),
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        duration = time.perf_counter() - started

        result["target_season"] = _serialize_season(target)
        result["records_loaded"] = len(records)
        result["duration_seconds"] = round(duration, 3)
        result["mode"] = "backtest"

        if getattr(request, "persist", False) and target is not None:
            result["persisted"] = MLForecastService._persist(
                db, user_id, target, result, len(records), request, duration
            )

        return result

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #
    @staticmethod
    def _serialize_job(job: PredictionJob) -> Dict[str, Any]:
        model = job.model
        return {
            "id": job.id,
            "status": job.status,
            "model_id": job.ml_model_id,
            "model_code": model.model_type if model else None,
            "model_name": model.name if model else None,
            "model_version": model.version if model else None,
            "rows_in": job.rows_in,
            "rows_out": job.rows_out,
            "duration_seconds": job.duration_seconds,
            "created_at": _iso(job.created_at),
            "started_at": _iso(job.started_at),
            "finished_at": _iso(job.finished_at),
            "triggered_by": job.triggered_by,
            "input_params": job.input_params,
        }

    @staticmethod
    def list_runs(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        model_code: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        query = db.query(PredictionJob).filter(PredictionJob.job_type == "demand_forecast")
        if model_code:
            query = query.join(
                MLModel, MLModel.id == PredictionJob.ml_model_id
            ).filter(MLModel.model_type == model_code)
        if status:
            query = query.filter(PredictionJob.status == status)

        total = query.count()
        jobs = query.order_by(PredictionJob.id.desc()).offset(skip).limit(limit).all()
        return {
            "items": [MLForecastService._serialize_job(job) for job in jobs],
            "total": total,
            "skip": skip,
            "limit": limit,
        }

    @staticmethod
    def get_run(db: Session, job_id: int) -> Dict[str, Any]:
        job = db.query(PredictionJob).filter(PredictionJob.id == job_id).first()
        if not job:
            raise ResourceNotFoundError("Prediction job", str(job_id))

        payload = MLForecastService._serialize_job(job)
        model = job.model
        if model is not None:
            payload["metrics"] = model.metrics
            payload["feature_names"] = model.feature_names
            payload["hyperparameters"] = model.hyperparameters
        payload["result_count"] = (
            db.query(PredictionResult).filter(PredictionResult.job_id == job.id).count()
        )
        return payload

    @staticmethod
    def get_results(
        db: Session,
        job_id: int,
        skip: int = 0,
        limit: int = 100,
        district_id: Optional[int] = None,
        product_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        job = db.query(PredictionJob).filter(PredictionJob.id == job_id).first()
        if not job:
            raise ResourceNotFoundError("Prediction job", str(job_id))

        query = db.query(PredictionResult).filter(PredictionResult.job_id == job_id)
        if district_id is not None:
            query = query.filter(PredictionResult.entity_id == district_id)

        rows = query.order_by(PredictionResult.id).all()

        items: List[Dict[str, Any]] = []
        for row in rows:
            extra = row.extra or {}
            if product_id is not None and extra.get("product_id") != product_id:
                continue
            items.append(
                {
                    "id": row.id,
                    "district_id": row.entity_id,
                    "product_id": extra.get("product_id"),
                    "season_id": extra.get("season_id"),
                    "season_order": extra.get("season_order"),
                    "prediction_date": _iso(row.prediction_date),
                    "predicted_value": row.predicted_value,
                    "lower_bound": row.lower_bound,
                    "upper_bound": row.upper_bound,
                    "confidence": row.confidence,
                    "actual": extra.get("actual"),
                    "error": extra.get("error"),
                    "interval_width": extra.get("interval_width"),
                }
            )

        total = len(items)
        return {
            "job_id": job_id,
            "items": items[skip: skip + limit],
            "total": total,
            "skip": skip,
            "limit": limit,
        }

    @staticmethod
    def list_models(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        model_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        query = db.query(MLModel).filter(
            MLModel.model_type.in_(list(MODEL_METHOD_META.keys()))
        )
        if model_type:
            query = query.filter(MLModel.model_type == model_type)

        total = query.count()
        rows = query.order_by(MLModel.id.desc()).offset(skip).limit(limit).all()

        items = [
            {
                "id": model.id,
                "name": model.name,
                "version": model.version,
                "model_type": model.model_type,
                "description": model.description,
                "is_active": model.is_active,
                "training_rows": model.training_rows,
                "metrics": model.metrics,
                "feature_names": model.feature_names,
                "hyperparameters": model.hyperparameters,
                "created_at": _iso(model.created_at),
                "trained_by": model.trained_by,
            }
            for model in rows
        ]
        return {"items": items, "total": total, "skip": skip, "limit": limit}

    @staticmethod
    def available_models() -> List[Dict[str, Any]]:
        """List engine model codes and whether their backend is importable."""
        available = set(ml_models.available_model_codes())
        out: List[Dict[str, Any]] = []
        for code, cls in ml_models.MODEL_REGISTRY.items():
            meta = MODEL_METHOD_META.get(code, {})
            out.append(
                {
                    "code": code,
                    "forecast_method_code": meta.get("code"),
                    "label": getattr(cls, "label", code),
                    "description": meta.get("description"),
                    "available": code in available,
                    "default_candidate": True,
                }
            )
        return out

    @staticmethod
    def district_summary(
        db: Session,
        district_id: int,
        season_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Aggregate persisted forecasts and accuracy for one district."""
        query = (
            db.query(Forecast)
            .filter(
                Forecast.district_id == district_id,
                Forecast.deleted_at.is_(None),
            )
        )
        if season_id is not None:
            query = query.filter(Forecast.season_id == season_id)
        forecasts = query.all()

        methods: Dict[str, Dict[str, Any]] = {}
        total_predicted = 0.0
        confidence_total = 0.0
        for forecast in forecasts:
            total_predicted += float(forecast.predicted_quantity or 0.0)
            confidence_total += float(forecast.confidence_level or 0.0)
            method = forecast.method
            code = method.code if method else "UNKNOWN"
            bucket = methods.setdefault(code, {"method_code": code, "count": 0, "total_predicted": 0.0})
            bucket["count"] += 1
            bucket["total_predicted"] = round(
                bucket["total_predicted"] + float(forecast.predicted_quantity or 0.0), 4
            )

        accuracy_query = (
            db.query(ForecastAccuracy)
            .join(Forecast, Forecast.id == ForecastAccuracy.forecast_id)
            .filter(
                Forecast.district_id == district_id,
                Forecast.deleted_at.is_(None),
            )
        )
        if season_id is not None:
            accuracy_query = accuracy_query.filter(Forecast.season_id == season_id)
        accuracies = accuracy_query.all()

        def _avg(values: List[float]) -> float:
            return round(sum(values) / len(values), 4) if values else 0.0

        mae_values = [float(a.mae) for a in accuracies if a.mae is not None]
        rmse_values = [float(a.rmse) for a in accuracies if a.rmse is not None]
        mape_values = [float(a.mape) for a in accuracies if a.mape is not None]
        r2_values = [float(a.r_squared) for a in accuracies if a.r_squared is not None]
        mape_avg = _avg(mape_values)

        return {
            "district_id": district_id,
            "season_id": season_id,
            "forecast_count": len(forecasts),
            "total_predicted_quantity": round(total_predicted, 4),
            "average_confidence": round(confidence_total / len(forecasts), 4) if forecasts else 0.0,
            "methods": sorted(methods.values(), key=lambda m: m["total_predicted"], reverse=True),
            "accuracy": {
                "count": len(accuracies),
                "mae": _avg(mae_values),
                "rmse": _avg(rmse_values),
                "mape": mape_avg,
                "accuracy_percent": round(max(0.0, 100.0 - mape_avg), 2),
                "r_squared": _avg(r2_values),
            },
        }
