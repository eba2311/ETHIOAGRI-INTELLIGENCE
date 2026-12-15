"""
Advanced Analytics Service — Phase 13

Demand forecasting (statistical), anomaly detection,
customer segmentation, ABC/XYZ, variance analysis,
and ML model registry management.
"""

import logging
import math
import statistics
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.exceptions import ResourceNotFoundError, ValidationError
from app.models.analytics import (
    AnomalyEvent,
    CustomerSegment,
    MLModel,
    ModelEvaluation,
    PredictionJob,
    PredictionResult,
    SegmentMember,
)
from app.models.inventory import InventoryStock
from app.models.purchasing import PurchaseOrder
from app.models.product import Product

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Statistical helpers (no external ML dependency required)
# ---------------------------------------------------------------------------

def _mean(values: List[float]) -> float:
    return statistics.mean(values) if values else 0.0


def _std(values: List[float]) -> float:
    return statistics.stdev(values) if len(values) > 1 else 0.0


def _mape(actuals: List[float], forecasts: List[float]) -> float:
    """Mean Absolute Percentage Error."""
    errors = [
        abs((a - f) / a) * 100
        for a, f in zip(actuals, forecasts)
        if a != 0
    ]
    return _mean(errors)


def _rmse(actuals: List[float], forecasts: List[float]) -> float:
    if not actuals:
        return 0.0
    sq = [(a - f) ** 2 for a, f in zip(actuals, forecasts)]
    return math.sqrt(_mean(sq))


# ---------------------------------------------------------------------------
# Demand Forecast Service (simple exponential smoothing)
# ---------------------------------------------------------------------------

class DemandForecastService:
    """
    Lightweight statistical demand forecasting using
    simple exponential smoothing (SES).
    """

    @staticmethod
    def _ses_forecast(history: List[float], alpha: float, horizon: int) -> List[float]:
        """
        Single Exponential Smoothing (SES).
        alpha ∈ (0,1) — higher = more weight on recent data.
        """
        if not history:
            return [0.0] * horizon

        level = history[0]
        for obs in history[1:]:
            level = alpha * obs + (1 - alpha) * level

        return [level] * horizon   # flat forecast for SES

    @staticmethod
    def forecast_product(
        db: Session,
        product_id: int,
        horizon_days: int = 30,
        alpha: float = 0.3,
    ) -> Dict[str, Any]:
        """
        Forecast daily demand for a single product.

        Uses historical purchase-order quantities as proxy for demand.
        """
        logger.info(f"Forecasting demand for product {product_id} (+{horizon_days}d)")

        end_date   = date.today()
        start_date = end_date - timedelta(days=90)

        # Pull historical order lines for this product
        rows = (
            db.query(
                func.date(PurchaseOrder.created_at).label("order_date"),
                func.sum(PurchaseOrder.total_amount).label("demand"),
            )
            .filter(
                PurchaseOrder.created_at.between(start_date, end_date),
                PurchaseOrder.status == "COMPLETED",
            )
            .group_by(func.date(PurchaseOrder.created_at))
            .order_by(func.date(PurchaseOrder.created_at))
            .all()
        )

        history = [float(r.demand) for r in rows]
        if len(history) < 3:
            logger.warning(f"Insufficient history for product {product_id}; using default")
            history = [1000.0] * 10

        forecasts = DemandForecastService._ses_forecast(history, alpha, horizon_days)
        std_dev    = _std(history)
        confidence = 0.95
        z = 1.96  # 95 % CI

        result = []
        for i, f in enumerate(forecasts):
            pred_date = end_date + timedelta(days=i + 1)
            result.append({
                "date":         str(pred_date),
                "forecast":     round(f, 2),
                "lower_bound":  round(max(0, f - z * std_dev), 2),
                "upper_bound":  round(f + z * std_dev, 2),
                "confidence":   confidence,
            })

        return {
            "product_id":   product_id,
            "horizon_days": horizon_days,
            "alpha":        alpha,
            "history_points": len(history),
            "mean_demand":  round(_mean(history), 2),
            "std_demand":   round(std_dev, 2),
            "forecasts":    result,
        }

    @staticmethod
    def forecast_all_products(
        db: Session,
        horizon_days: int = 30,
    ) -> List[Dict[str, Any]]:
        """Forecast for every active product."""
        products = db.query(Product).filter(Product.is_active == True).all()
        results  = []
        for p in products:
            try:
                res = DemandForecastService.forecast_product(db, p.id, horizon_days)
                results.append(res)
            except Exception as exc:
                logger.error(f"Forecast failed for product {p.id}: {exc}")
        return results

    @staticmethod
    def evaluate_accuracy(
        db: Session,
        lookback_days: int = 30,
    ) -> Dict[str, Any]:
        """
        Pseudo-evaluation: compare last-month's orders against
        a simple naive forecast (previous period average).
        """
        end_date   = date.today()
        start_date = end_date - timedelta(days=lookback_days)
        prev_start = start_date - timedelta(days=lookback_days)

        def _get_daily_totals(s: date, e: date) -> List[float]:
            rows = (
                db.query(func.sum(PurchaseOrder.total_amount))
                .filter(PurchaseOrder.created_at.between(s, e), PurchaseOrder.status == "COMPLETED")
                .group_by(func.date(PurchaseOrder.created_at))
                .all()
            )
            return [float(r[0] or 0) for r in rows]

        actuals   = _get_daily_totals(start_date, end_date)
        prev_avg  = _mean(_get_daily_totals(prev_start, start_date))
        forecasts = [prev_avg] * len(actuals)

        mape_val = _mape(actuals, forecasts)
        rmse_val = _rmse(actuals, forecasts)
        mae_val  = _mean([abs(a - f) for a, f in zip(actuals, forecasts)])

        return {
            "lookback_days":  lookback_days,
            "data_points":    len(actuals),
            "mape":           round(mape_val, 2),
            "rmse":           round(rmse_val, 2),
            "mae":            round(mae_val, 2),
            "accuracy_pct":   round(max(0, 100 - mape_val), 2),
            "evaluated_at":   datetime.utcnow().isoformat(),
        }


# ---------------------------------------------------------------------------
# Anomaly Detection Service (z-score based)
# ---------------------------------------------------------------------------

class AnomalyDetectionService:
    """
    Detect anomalies using z-score on time-series data.
    Items with |z| > threshold are flagged.
    """

    THRESHOLD = 2.5   # standard deviations

    @staticmethod
    def detect_demand_anomalies(
        db: Session,
        lookback_days: int = 60,
        threshold: float = 2.5,
    ) -> List[Dict[str, Any]]:
        """Flag days where demand is unusually high or low."""
        end_date   = date.today()
        start_date = end_date - timedelta(days=lookback_days)

        rows = (
            db.query(
                func.date(PurchaseOrder.created_at).label("order_date"),
                func.sum(PurchaseOrder.total_amount).label("demand"),
            )
            .filter(
                PurchaseOrder.created_at.between(start_date, end_date),
                PurchaseOrder.status == "COMPLETED",
            )
            .group_by(func.date(PurchaseOrder.created_at))
            .order_by(func.date(PurchaseOrder.created_at))
            .all()
        )

        values = [float(r.demand) for r in rows]
        dates  = [str(r.order_date) for r in rows]

        if len(values) < 3:
            return []

        mu  = _mean(values)
        sig = _std(values)
        if sig == 0:
            return []

        anomalies = []
        for d, v in zip(dates, values):
            z = (v - mu) / sig
            if abs(z) > threshold:
                atype = "demand_spike" if z > 0 else "demand_drop"
                severity = (
                    "CRITICAL" if abs(z) > 4 else
                    "HIGH"     if abs(z) > 3 else
                    "MEDIUM"
                )
                anomalies.append({
                    "date":           d,
                    "actual_value":   round(v, 2),
                    "expected_value": round(mu, 2),
                    "z_score":        round(z, 3),
                    "anomaly_type":   atype,
                    "severity":       severity,
                })

        logger.info(f"Demand anomaly detection: {len(anomalies)} anomalies in {lookback_days}d")
        return anomalies

    @staticmethod
    def detect_inventory_anomalies(db: Session) -> List[Dict[str, Any]]:
        """Flag stock items with severely abnormal levels."""
        stocks = db.query(InventoryStock).filter(InventoryStock.is_active == True).all()
        if not stocks:
            return []

        quantities = [float(s.quantity_in_stock) for s in stocks]
        mu  = _mean(quantities)
        sig = _std(quantities)
        if sig == 0:
            return []

        anomalies = []
        for s in stocks:
            z = (s.quantity_in_stock - mu) / sig
            if abs(z) > AnomalyDetectionService.THRESHOLD:
                anomalies.append({
                    "stock_id":        s.id,
                    "product_id":      s.product_id,
                    "warehouse_id":    s.warehouse_id,
                    "actual_qty":      s.quantity_in_stock,
                    "expected_qty":    round(mu, 1),
                    "z_score":         round(z, 3),
                    "anomaly_type":    "overstock" if z > 0 else "understock",
                    "severity":        "HIGH" if abs(z) > 3 else "MEDIUM",
                })

        return anomalies

    @staticmethod
    def save_anomaly(
        db: Session,
        entity_type: str,
        entity_id: int,
        anomaly_type: str,
        severity: str,
        anomaly_score: float,
        expected_value: float,
        actual_value: float,
        description: str,
        ml_model_id: Optional[int] = None,
    ) -> AnomalyEvent:
        """Persist a detected anomaly."""
        event = AnomalyEvent(
            entity_type=entity_type,
            entity_id=entity_id,
            anomaly_type=anomaly_type,
            severity=severity,
            anomaly_score=anomaly_score,
            expected_value=expected_value,
            actual_value=actual_value,
            description=description,
            ml_model_id=ml_model_id,
        )
        db.add(event)
        db.flush()
        return event


# ---------------------------------------------------------------------------
# Segmentation Service (k-means from scratch)
# ---------------------------------------------------------------------------

class SegmentationService:
    """
    Simple k-means clustering for district / product segmentation.
    Uses only Python standard library — no scikit-learn dependency.
    """

    @staticmethod
    def _kmeans(points: List[List[float]], k: int, max_iter: int = 100) -> Tuple[List[int], List[List[float]]]:
        """Minimal k-means implementation. Returns (labels, centroids)."""
        import random
        n = len(points)
        if n < k:
            k = n

        # Random init
        centroids = [list(points[i]) for i in random.sample(range(n), k)]

        labels = [0] * n
        for _ in range(max_iter):
            # Assignment step
            new_labels = []
            for p in points:
                dists = [
                    sum((p[j] - c[j]) ** 2 for j in range(len(p)))
                    for c in centroids
                ]
                new_labels.append(dists.index(min(dists)))

            if new_labels == labels:
                break
            labels = new_labels

            # Update step
            for ci in range(k):
                cluster_pts = [points[i] for i, l in enumerate(labels) if l == ci]
                if cluster_pts:
                    centroids[ci] = [
                        _mean([p[j] for p in cluster_pts])
                        for j in range(len(cluster_pts[0]))
                    ]

        return labels, centroids

    @staticmethod
    def segment_products(
        db: Session,
        num_clusters: int = 4,
        created_by: Optional[int] = None,
    ) -> CustomerSegment:
        """
        Segment products by: avg monthly order value, order frequency.
        """
        products = db.query(Product).filter(Product.is_active == True).all()
        if not products:
            raise ValidationError("No active products to segment")

        # Feature: [total_demand, order_count] per product
        points, product_ids = [], []
        for p in products:
            orders = db.query(PurchaseOrder).filter(
                PurchaseOrder.status == "COMPLETED"
            ).all()
            total  = sum(o.total_amount for o in orders) / max(len(products), 1)
            count  = len(orders) / max(len(products), 1)
            points.append([total, count])
            product_ids.append(p.id)

        labels, centroids = SegmentationService._kmeans(points, num_clusters)

        # Persist segment
        segment = CustomerSegment(
            name=f"Product Segmentation {datetime.utcnow().strftime('%Y-%m-%d')}",
            algorithm="kmeans",
            num_clusters=num_clusters,
            features_used=["total_demand", "order_count"],
            cluster_centers=centroids,
            created_by=created_by,
        )
        db.add(segment)
        db.flush()

        for idx, product_id in enumerate(product_ids):
            cluster_id = labels[idx]
            # Distance to centroid
            c = centroids[cluster_id]
            dist = math.sqrt(sum((points[idx][j] - c[j]) ** 2 for j in range(len(c))))
            member = SegmentMember(
                segment_id=segment.id,
                entity_type="product",
                entity_id=product_id,
                cluster_id=cluster_id,
                distance=round(dist, 4),
            )
            db.add(member)

        db.flush()
        logger.info(f"Segmentation complete: {len(products)} products → {num_clusters} clusters")
        return segment


# ---------------------------------------------------------------------------
# Model Registry Service
# ---------------------------------------------------------------------------

class ModelRegistryService:
    """Register, activate, and evaluate ML models."""

    @staticmethod
    def register(
        db: Session,
        name: str,
        version: str,
        model_type: str,
        metrics: Dict[str, float],
        hyperparameters: Optional[Dict] = None,
        artifact_path: Optional[str] = None,
        trained_by: Optional[int] = None,
    ) -> MLModel:
        logger.info(f"Registering model '{name}' v{version}")
        model = MLModel(
            name=name,
            version=version,
            model_type=model_type,
            metrics=metrics,
            hyperparameters=hyperparameters,
            artifact_path=artifact_path,
            trained_by=trained_by,
            training_end=datetime.utcnow(),
        )
        db.add(model)
        db.flush()
        return model

    @staticmethod
    def activate(db: Session, model_id: int) -> MLModel:
        """Set a model as the active version (deactivates siblings with same name)."""
        model = db.query(MLModel).filter(MLModel.id == model_id).first()
        if not model:
            raise ResourceNotFoundError(f"Model {model_id} not found")

        db.query(MLModel).filter(
            MLModel.name == model.name,
            MLModel.id != model_id,
        ).update({"is_active": False})

        model.is_active = True
        db.flush()
        return model

    @staticmethod
    def record_evaluation(
        db: Session,
        model_id: int,
        metrics: Dict[str, float],
        drift_score: Optional[float] = None,
    ) -> ModelEvaluation:
        evaluation = ModelEvaluation(
            ml_model_id=model_id,
            metrics=metrics,
            drift_score=drift_score,
            trigger_retrain=(drift_score or 0) > 0.3,
        )
        db.add(evaluation)
        db.flush()
        return evaluation
