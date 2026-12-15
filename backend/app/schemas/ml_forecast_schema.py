"""
ML Forecast Schemas — Phase 18

Request models for the machine-learning demand-forecasting endpoints.

The engine produces rich, dynamic result payloads (per-series predictions,
candidate leaderboards, intervals, feature importances), so responses are
returned as JSON objects rather than rigid Pydantic models. Requests are still
validated strictly here.
"""

from typing import List, Optional

from pydantic import BaseModel, Field, validator

# Engine model codes accepted in ``candidates``. Availability (sklearn/xgboost
# installed) is resolved at runtime by the engine, not rejected here.
KNOWN_MODEL_CODES = [
    "naive_previous",
    "linear_regression",
    "random_forest",
    "hist_gradient_boosting",
    "xgboost",
]


class _MLForecastRequestBase(BaseModel):
    """Fields shared by generate and backtest requests."""

    target_season_id: Optional[int] = Field(
        None, description="Season to forecast. Defaults to the active season (generate) "
                          "or the latest observed season (backtest)."
    )
    product_ids: Optional[List[int]] = Field(None, description="Restrict to these product IDs")
    district_ids: Optional[List[int]] = Field(None, description="Restrict to these district IDs")
    history_season_ids: Optional[List[int]] = Field(
        None, description="Restrict training history to these season IDs"
    )
    candidates: Optional[List[str]] = Field(
        None, description="Candidate model codes; defaults to all available models"
    )
    random_state: int = Field(42, ge=0, description="Seed for deterministic model training")
    interval_z: float = Field(1.96, gt=0, le=4, description="Z-score for prediction intervals")

    @validator("candidates")
    def _validate_candidates(cls, value):
        if value is None:
            return value
        if not value:
            raise ValueError("candidates must not be empty when provided")
        unknown = [code for code in value if code not in KNOWN_MODEL_CODES]
        if unknown:
            raise ValueError(
                f"Unknown model code(s): {', '.join(unknown)}. "
                f"Allowed: {', '.join(KNOWN_MODEL_CODES)}"
            )
        return value

    @validator("product_ids", "district_ids", "history_season_ids")
    def _validate_id_lists(cls, value):
        if value is None:
            return value
        if not value:
            raise ValueError("ID filter lists must not be empty when provided")
        if any(v is None for v in value):
            raise ValueError("ID filter lists must not contain null values")
        return value


class MLGenerateRequest(_MLForecastRequestBase):
    """Request to generate and (optionally) persist forward forecasts."""

    persist: bool = Field(True, description="Persist the model registry, job and results")
    persist_forecasts: bool = Field(
        True, description="Materialise Forecast rows for the rest of the platform"
    )
    notes: Optional[str] = Field(None, max_length=1000, description="Notes attached to forecasts")


class MLBacktestRequest(_MLForecastRequestBase):
    """Request to backtest the latest observed season against actuals."""

    persist: bool = Field(False, description="Persist the backtest run and results")
    persist_forecasts: bool = Field(
        False, description="Materialise Forecast rows when persisting a backtest"
    )
    notes: Optional[str] = Field(None, max_length=1000, description="Notes attached to forecasts")
