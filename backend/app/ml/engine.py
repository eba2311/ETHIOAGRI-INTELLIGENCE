"""
End-to-end forecasting engine: validate, select, refit and predict.

The engine is intentionally honest about time. Model selection is performed on
a **holdout season** (the latest observed season for forward forecasts), and
the final model is refit only on seasons strictly earlier than the target. The
latest season is therefore never used to build the features that "predict" it,
so accuracy reported by a backtest is genuine out-of-sample performance.

Pipeline
--------
1. Aggregate raw records into ``district x product x season`` observations.
2. Expand to supervised rows using only prior-season features.
3. Split: train = seasons < holdout, validation = holdout season.
4. Fit every available candidate (naive, linear, RF, gradient boosting,
   XGBoost) and score each with MAE/RMSE/WAPE/MAPE/bias/R².
5. Pick the candidate with the lowest WAPE (tie-break MAE, then RMSE).
6. Refit the winner on all seasons before the target and predict.
7. Emit per-row points plus prediction intervals derived from residual spread
   (a blend of absolute and relative error, so wide-volume series get wider
   bands) and, when the target is an observed season, an actual-vs-predicted
   backtest table.

The result is a plain, JSON-safe ``dict`` suitable for storage and HTTP.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional

from app.ml import dataset, metrics
from app.ml.models import MODEL_REGISTRY, available_model_codes, build_model, model_label

try:
    import numpy as np
except Exception:  # pragma: no cover - defensive
    np = None  # type: ignore


DEFAULT_CANDIDATES: List[str] = [
    "naive_previous",
    "linear_regression",
    "random_forest",
    "hist_gradient_boosting",
    "xgboost",
]


@dataclass
class EngineConfig:
    """Tunable knobs for a forecasting run."""

    candidates: Optional[List[str]] = None
    random_state: int = 42
    interval_z: float = 1.96
    #: Clamp negative point forecasts (demand cannot be negative).
    clamp_non_negative: bool = True
    #: Optional cap on predictions, e.g. a physical storage ceiling.
    upper_cap: Optional[float] = None


def _r(value: float, digits: int = 4) -> float:
    """Round a numeric to ``digits`` and force a Python float (JSON-safe)."""
    if value is None:
        return 0.0
    try:
        f = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(f):
        return 0.0
    return round(f, digits)


def _actuals_for_season(records, target_order: int) -> Dict[tuple, float]:
    """Sum observed actual demand per series for an exact target season."""
    out: Dict[tuple, float] = {}
    for rec in records:
        order = rec.get("season_order")
        if order is None or int(order) != int(target_order):
            continue
        key = (rec.get("district_id"), rec.get("product_id"))
        try:
            actual = float(rec.get("actual") or 0.0)
        except (TypeError, ValueError):
            actual = 0.0
        out[key] = out.get(key, 0.0) + actual
    return out


def _residual_stats(actual, predicted) -> tuple[float, float]:
    """
    Return ``(sigma_abs, sigma_rel)`` from residuals.

    ``sigma_abs`` is the standard deviation of absolute errors (units).
    ``sigma_rel`` is the standard deviation of ``error / actual`` over non-zero
    actuals (a unitless relative error). Both are used to build heteroscedastic
    prediction intervals.
    """
    a = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    if a.size == 0 or p.size == 0:
        return 0.0, 0.0
    residuals = a - p
    sigma_abs = float(np.std(residuals)) if residuals.size > 1 else 0.0

    rel = [float((a[i] - p[i]) / a[i]) for i in range(a.size) if a[i] != 0]
    sigma_rel = float(np.std(rel)) if len(rel) > 1 else 0.0
    return sigma_abs, sigma_rel


def _interval(pred: float, z: float, sigma_abs: float, sigma_rel: float) -> tuple[float, float]:
    """Prediction interval blending absolute and relative residual spread."""
    width = z * math.sqrt(max(sigma_abs, 0.0) ** 2 + (max(pred, 0.0) * sigma_rel) ** 2)
    return max(pred - width, 0.0), pred + width


def run_forecast(
    records,
    target_season_order: Optional[int] = None,
    config: Optional[EngineConfig] = None,
    target_season_id: Optional[int] = None,
) -> Dict:
    """
    Run the full forecasting pipeline.

    Parameters
    ----------
    records:
        Iterable of dicts with ``district_id``, ``product_id``, ``season_order``,
        ``actual``, and optional ``planned`` / ``season_id``.
    target_season_order:
        Season to predict (``year*10 + season_number``). Defaults to the latest
        observed season, which yields a backtest. Pass a future/active season to
        generate forward forecasts.
    config:
        :class:`EngineConfig` overrides.
    target_season_id:
        Optional season identifier attached to prediction rows for persistence.

    Returns
    -------
    dict
        JSON-safe forecast result (see module docstring).
    """
    if np is None:
        raise RuntimeError("NumPy is required for the ML forecasting engine")

    cfg = config or EngineConfig()
    records = list(records)
    if not records:
        raise ValueError("No historical demand records were supplied to the engine")

    rows, seasons = dataset.build_supervised(records)
    if not seasons:
        raise ValueError("Historical records do not contain usable season data")

    observed_max = int(seasons[-1])
    target = int(target_season_order) if target_season_order is not None else observed_max

    # ---- Model-selection split -------------------------------------------
    # Validate on the target season itself when backtesting an observed season,
    # otherwise on the latest observed season.
    selection_holdout = target if target <= observed_max else observed_max
    train_rows = [r for r in rows if r["season_order"] < selection_holdout]
    val_rows = [r for r in rows if r["season_order"] == selection_holdout]

    X_train = dataset.to_matrix(train_rows)
    y_train = dataset.targets(train_rows)
    has_train = X_train.shape[0] > 0
    X_val = dataset.to_matrix(val_rows)
    y_val = dataset.targets(val_rows)
    has_val = X_val.shape[0] > 0

    # ---- Candidate evaluation --------------------------------------------
    requested = cfg.candidates if cfg.candidates is not None else DEFAULT_CANDIDATES
    available = set(available_model_codes())
    candidate_codes = [c for c in requested if c in MODEL_REGISTRY and c in available]
    # The naive baseline is always available and acts as the floor.
    if "naive_previous" not in candidate_codes:
        candidate_codes.insert(0, "naive_previous")

    candidate_results: List[Dict] = []
    naive_metrics: Optional[Dict] = None
    for code in candidate_codes:
        cls = MODEL_REGISTRY[code]
        entry: Dict = {"code": code, "label": model_label(code), "status": "skipped", "metrics": None}

        if code == "naive_previous":
            if has_val:
                pred = X_val[:, dataset.LAG1_INDEX]
                naive_metrics = metrics.evaluate(y_val, pred)
                entry.update(status="evaluated", metrics=naive_metrics)
            else:
                entry.update(status="not_validated", note="no holdout season available")
            candidate_results.append(entry)
            continue

        min_rows = getattr(cls, "min_rows", 2)
        if not has_train or X_train.shape[0] < min_rows:
            entry.update(
                status="skipped",
                note=f"needs >= {min_rows} training rows, have {X_train.shape[0]}",
            )
            candidate_results.append(entry)
            continue

        try:
            model = build_model(code, feature_names=dataset.FEATURE_NAMES, random_state=cfg.random_state)
            model.fit(X_train, y_train)
            entry["trained"] = True
            if has_val:
                pred = model.predict(X_val)
                entry.update(status="evaluated", metrics=metrics.evaluate(y_val, pred))
            else:
                entry.update(status="not_validated", note="no holdout season available")
        except Exception as exc:  # pragma: no cover - backend/runtime guard
            entry.update(status="error", note=f"{type(exc).__name__}: {exc}")

        candidate_results.append(entry)

    # ---- Best model selection (lowest WAPE, then MAE, then RMSE) ----------
    evaluated = [c for c in candidate_results if c.get("metrics")]
    evaluated.sort(
        key=lambda c: (
            c["metrics"]["wape"],
            c["metrics"]["mae"],
            c["metrics"]["rmse"],
            candidate_codes.index(c["code"]),
        )
    )
    best_code = evaluated[0]["code"] if evaluated else "naive_previous"

    # ---- Refit winner on all seasons before the target -------------------
    final_rows = [r for r in rows if r["season_order"] < target]
    X_final = dataset.to_matrix(final_rows)
    y_final = dataset.targets(final_rows)

    final_model = None
    used_code = best_code
    if best_code != "naive_previous":
        min_rows = getattr(MODEL_REGISTRY[best_code], "min_rows", 2)
        if X_final.shape[0] >= min_rows:
            try:
                final_model = build_model(
                    best_code, feature_names=dataset.FEATURE_NAMES, random_state=cfg.random_state
                )
                final_model.fit(X_final, y_final)
            except Exception:  # pragma: no cover - safety fallback
                final_model = None
                used_code = "naive_previous"
        else:
            used_code = "naive_previous"

    if final_model is None:
        final_model = build_model("naive_previous", feature_names=dataset.FEATURE_NAMES)
        final_model.fit(X_final, y_final)

    # ---- Predict the target season --------------------------------------
    pred_rows = dataset.build_prediction_rows(records, target, target_season_id=target_season_id)
    X_pred = dataset.to_matrix(pred_rows)
    raw_pred = final_model.predict(X_pred) if X_pred.shape[0] else np.zeros((0,), dtype=float)

    # Residual spread for intervals: prefer holdout residuals of the winner.
    if evaluated and best_code != "naive_previous" and has_val:
        try:
            winner = build_model(best_code, feature_names=dataset.FEATURE_NAMES, random_state=cfg.random_state)
            winner.fit(X_train, y_train)
            val_pred = winner.predict(X_val)
            sigma_abs, sigma_rel = _residual_stats(y_val, val_pred)
        except Exception:  # pragma: no cover
            sigma_abs, sigma_rel = _residual_stats(y_final, final_model.predict(X_final)) if has_train else (0.0, 0.0)
    elif has_train:
        sigma_abs, sigma_rel = _residual_stats(y_final, final_model.predict(X_final))
    else:
        sigma_abs, sigma_rel = 0.0, 0.0

    actual_map = _actuals_for_season(records, target)

    predictions: List[Dict] = []
    for i, row in enumerate(pred_rows):
        pred = float(raw_pred[i]) if i < len(raw_pred) else 0.0
        if cfg.clamp_non_negative:
            pred = max(pred, 0.0)
        if cfg.upper_cap is not None:
            pred = min(pred, float(cfg.upper_cap))
        lower, upper = _interval(pred, cfg.interval_z, sigma_abs, sigma_rel)
        if cfg.clamp_non_negative:
            lower = max(lower, 0.0)
        if cfg.upper_cap is not None:
            upper = min(upper, float(cfg.upper_cap))

        key = (row["district_id"], row["product_id"])
        actual = actual_map.get(key)
        item: Dict = {
            "district_id": row["district_id"],
            "product_id": row["product_id"],
            "season_id": row.get("season_id") if row.get("season_id") is not None else target_season_id,
            "season_order": target,
            "predicted": _r(pred),
            "lower_bound": _r(lower),
            "upper_bound": _r(upper),
            "interval_width": _r(upper - lower),
        }
        if actual is not None:
            item["actual"] = _r(actual)
            item["error"] = _r(actual - pred)
        predictions.append(item)

    # ---- Backtest table (only when the target has been observed) ---------
    backtest_metrics: Optional[Dict] = None
    paired = [(p["actual"], p["predicted"]) for p in predictions if p.get("actual") is not None]
    if paired:
        backtest_metrics = metrics.evaluate(
            [a for a, _ in paired], [p for _, p in paired]
        )
        coverage = metrics.interval_coverage(
            [a for a, _ in paired],
            [p["lower_bound"] for p in predictions if p.get("actual") is not None],
            [p["upper_bound"] for p in predictions if p.get("actual") is not None],
        )
        backtest_metrics["interval_coverage"] = round(coverage, 4)

    # ---- In-sample fit of the final model --------------------------------
    training_fit: Optional[Dict] = None
    if has_train:
        fit_pred = final_model.predict(X_final)
        training_fit = metrics.evaluate(y_final, fit_pred)

    importances = final_model.feature_importances()

    return {
        "target_season_order": target,
        "target_season_id": target_season_id,
        "observed_max_season": observed_max,
        "selection_holdout_season": selection_holdout,
        "is_backtest": target <= observed_max,
        "seasons": [int(s) for s in seasons],
        "best_model": {"code": used_code, "label": model_label(used_code)},
        "selected_model": {"code": best_code, "label": model_label(best_code)},
        "candidate_models": candidate_results,
        "metrics": {
            "validation": evaluated[0]["metrics"] if evaluated else None,
            "naive_validation": naive_metrics,
            "training_fit": training_fit,
            "backtest": backtest_metrics,
        },
        "intervals": {
            "z": cfg.interval_z,
            "sigma_abs": _r(sigma_abs),
            "sigma_rel": _r(sigma_rel),
        },
        "feature_importances": importances,
        "counts": {
            "train_rows": int(X_train.shape[0]),
            "validation_rows": int(X_val.shape[0]),
            "final_fit_rows": int(X_final.shape[0]),
            "prediction_rows": int(X_pred.shape[0]),
        },
        "predictions": predictions,
        "config": {
            "candidates": candidate_codes,
            "random_state": cfg.random_state,
            "clamp_non_negative": cfg.clamp_non_negative,
            "upper_cap": cfg.upper_cap,
        },
    }
