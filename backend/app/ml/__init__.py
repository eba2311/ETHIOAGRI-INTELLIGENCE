"""
EthioAgri Intelligence — Machine Learning Forecasting Core
=========================================================

A self-contained, dependency-light demand-forecasting engine used by the
district-level demand intelligence modules.

Public surface
--------------
- :class:`EngineConfig` / :func:`run_forecast`  — end-to-end train, validate,
  select and predict.
- :mod:`app.ml.metrics`  — forecast accuracy metrics (MAE, RMSE, WAPE, ...).
- :mod:`app.ml.dataset`  — panel construction and feature engineering.
- :mod:`app.ml.models`   — candidate estimators with optional scikit-learn /
  XGBoost acceleration and pure-NumPy fallbacks.

The engine is deliberately deterministic (seeded) and time-aware: a later
season is never used to build features that predict an earlier season, so
backtests report honest, out-of-sample accuracy.
"""

from app.ml.engine import EngineConfig, run_forecast  # noqa: F401
from app.ml import metrics, dataset, models  # noqa: F401

__all__ = [
    "EngineConfig",
    "run_forecast",
    "metrics",
    "dataset",
    "models",
]
