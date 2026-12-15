# ML Demand Forecasting Engine

> Phase 18 — district × product demand forecasting with time-aware validation,
> automatic model selection, prediction intervals and full persistence.

This document describes the machine-learning forecasting engine that powers
`/api/v1/ml-forecast/*`. It complements the legacy statistical forecaster in
`app/services/forecast_service.py`; both coexist and share the same tables.

---

## 1. Why a new engine

The original forecaster compared a handful of hand-coded averages (simple,
weighted, exponential smoothing, a 1-feature linear fit) and evaluated them on
the **last contiguous data point**, not on the last **season**. Two problems
follow:

1. **Leakage risk** — when features and evaluation both come from overlapping
   rows, reported accuracy is optimistic.
2. **No shared learning** — each district × product pair is modelled in
   isolation, so sparse series cannot borrow strength from similar series.

The new engine fixes both: it builds one **pooled supervised panel** at the
`district × product × season` grain, uses **strictly prior seasons** to build
features, validates on a **held-out season**, and selects the best of several
model families by **volume-weighted error (WAPE)**.

---

## 2. Architecture

```
historical_demand (+ season)
        │  MLForecastService._load_records
        ▼
 ┌───────────────────────────────────────────────┐
 │ app/ml/dataset.py                             │
 │  • aggregate duplicates → season observations│
 │  • expand to supervised rows (past-only)     │
 │  • 13 engineered features                    │
 └───────────────────────────────────────────────┘
        │  rows, seasons
        ▼
 ┌───────────────────────────────────────────────┐
 │ app/ml/engine.py  run_forecast()              │
 │  1. train  = seasons < holdout                │
 │  2. valid  = holdout season                   │
 │  3. fit candidates → score (MAE/RMSE/WAPE/…)  │
 │  4. pick lowest WAPE (tie: MAE, RMSE)         │
 │  5. refit winner on seasons < target          │
 │  6. predict + intervals + backtest table      │
 └───────────────────────────────────────────────┘
        │  JSON-safe result dict
        ▼
 ┌───────────────────────────────────────────────┐
 │ app/services/ml_forecast_service.py           │
 │  • MLModel (versioned)                        │
 │  • PredictionJob + PredictionResult           │
 │  • Forecast + ForecastAssumption              │
 │  • ForecastAccuracy (when actual known)       │
 └───────────────────────────────────────────────┘
        │
        ▼
   /api/v1/ml-forecast/*  (app/routers/ml_forecast_routes.py)
```

`app/ml/metrics.py` and `app/ml/models.py` are leaf modules; the package is
importable without scikit-learn/XGBoost installed (they are loaded lazily).

---

## 3. Data model and grain

- **Source:** `historical_demand` joined to `season`.
- **Series key:** `(district_id, product_id)`.
- **Time key:** `season_order = year * 10 + season_number` (monotonic across
  years, supports any seasons-per-year such as Belg/Kiremt).
- **Aggregation:** multiple rows for the same series/season are summed for
  actual quantity; planned quantity is averaged (ignored when absent).
  `HistoricalDemand` has no planned field, so `planned` is `None` and the
  engine falls back to lag-1 actual for planned-derived features.

---

## 4. Feature engineering (`app/ml/dataset.py`)

Every supervised row predicts a season using only **strictly earlier**
observations of the same series (`history`), which is what prevents leakage.

| Feature | Meaning |
| --- | --- |
| `lag1_actual` | Previous season actual (the naive baseline signal) |
| `lag2_actual`, `lag3_actual` | Two/three seasons back (back-filled if short) |
| `rolling_mean_last3` | Mean of up to the last three seasons |
| `rolling_mean_all` | Series level (mean of all history) |
| `rolling_std_last3` | Recent volatility |
| `trend_slope` | Least-squares slope across history (units/season) |
| `lag1_planned` | Most recent known plan, else lag-1 actual |
| `planned_ratio` | `lag1_planned / lag1_actual` (1.0 when actual is 0) |
| `series_length` | Number of observed seasons used |
| `time_index` | Global rank of the season (absolute time position) |
| `district_id`, `product_id` | Series identity for cross-series learning |

The feature contract is centralized in `FEATURE_NAMES`; `LAG1_INDEX` is used by
the naive baseline and the engine. Changing `FEATURE_NAMES` is a breaking change
for stored feature importances.

---

## 5. Time-aware validation (the anti-leakage rule)

For a target season `T` and the latest observed season `O`:

- **Selection holdout** `H = min(T, O)`.
- **Train rows:** `season_order < H`.
- **Validation rows:** `season_order == H`.
- **Final fit rows:** `season_order < T`.

Consequences:

- Backtesting the latest season (`T == O`) trains only on earlier seasons and
  scores on `O` — genuine out-of-sample accuracy.
- Forecasting a future season (`T > O`) validates on `O`, then refits on **all**
  observed seasons before `T` so the freshest data informs the forecast.
- A later season is never used to build a feature that predicts an earlier one.

---

## 6. Candidate models (`app/ml/models.py`)

| Code | Family | Backend | Min rows |
| --- | --- | --- | --- |
| `naive_previous` | Seasonal persistence | NumPy | 0 |
| `linear_regression` | OLS with intercept | scikit-learn, NumPy `lstsq` fallback | 2 |
| `random_forest` | Bagged trees | scikit-learn | 3 |
| `hist_gradient_boosting` | Histogram gradient boosting | scikit-learn | 5 |
| `xgboost` | Gradient boosting | XGBoost (optional) | 5 |

Each model implements `fit / predict / feature_importances / params`. If a
backend is missing or a fit fails, the candidate is skipped (status `skipped` or
`error`) and recorded in `candidate_models` — a single bad backend never breaks
a run. The naive baseline is always present as a floor.

Defaults are seeded (`random_state=42`) for reproducibility.

---

## 7. Metrics (`app/ml/metrics.py`)

| Metric | Formula | Role |
| --- | --- | --- |
| MAE | `mean(|a−p|)` | Absolute error in quintals |
| RMSE | `sqrt(mean((a−p)²))` | Penalises large misses |
| **WAPE** | `Σ|a−p| / Σ|a| × 100` | **Primary selection metric** |
| MAPE | `mean(|(a−p)/a|) × 100` | Reported; skips zero actuals |
| sMAPE | symmetric % | Bounded 0–200 |
| Bias | `Σ(p−a)/Σ|a| × 100` | Systematic over/under-forecast |
| R² | `1 − SS_res/SS_tot` | Variance explained |
| Interval coverage | fraction inside bounds | Interval calibration |

WAPE is used for ranking because agricultural demand is zero-inflated and
volume-weighted: it answers “what share of total demand did we get wrong?”
without exploding on tiny series. Ties break on MAE, then RMSE.

---

## 8. Prediction intervals

Intervals are **heteroscedastic**, combining absolute and relative residual
spread measured on the validation residuals of the winning model:

```
width = z · sqrt(sigma_abs² + (prediction · sigma_rel)²)
lower = max(prediction − width, 0)
upper = prediction + width
```

`z` defaults to 1.96 (≈95%). Large-volume series therefore receive wider bands in
absolute terms, while low-volume series are not swamped by a single global
sigma. Negative demand is clamped to zero.

---

## 9. Persistence

Each persisted run writes:

- **`MLModel`** — versioned metadata (`version = UTC yyyymmddHHMMSS`), selected
  model type, training rows, hyperparameters, feature names, metrics bundle, and
  an `is_active` flag (previous versions of the same model name are deactivated).
- **`PredictionJob`** — `job_type="demand_forecast"`, status `COMPLETED`, row
  counts, duration, input parameters.
- **`PredictionResult`** — one row per series: predicted value, bounds,
  confidence, and a JSON `extra` holding `product_id`, `season_id`,
  `season_order`, interval width, actual and error.
- **`Forecast`** — materialised per `(product, season, district, method)` and
  **upserted** (re-running updates instead of duplicating). Status `DRAFT`,
  `confidence_level=0.95`, season start/end dates.
- **`ForecastAssumption`** — model code, validation WAPE/MAE, interval
  parameters, training rows, method code (replaced on each run).
- **`ForecastAccuracy`** — when the target season is already observed, stores
  actual quantity and per-forecast MAE/RMSE/MAPE.

`Forecast` exposes a `forecast_method` property (`method.code`) so the existing
`ForecastResponse` / `ForecastDetailResponse` schemas serialise correctly.

---

## 10. API

Base prefix: `/api/v1/ml-forecast` (Bearer token required).

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/generate` | Train/select model, forecast target/active season, persist |
| POST | `/backtest` | Hold out latest observed season, report accuracy |
| GET | `/runs` | List forecast jobs (`skip`, `limit`, `model_code`, `status`) |
| GET | `/runs/{job_id}` | Run detail: model metrics, features, hyperparameters |
| GET | `/runs/{job_id}/results` | Per-series predictions (`district_id`, `product_id`) |
| GET | `/models` | Versioned registered models |
| GET | `/models/available` | Candidate codes + backend availability |
| GET | `/district/{district_id}` | Aggregated forecast/accuracy for a district |

### Generate example

```bash
curl -X POST http://localhost:8000/api/v1/ml-forecast/generate \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
        "target_season_id": 12,
        "product_ids": [1, 2],
        "candidates": ["naive_previous", "linear_regression", "random_forest",
                       "hist_gradient_boosting", "xgboost"],
        "persist": true,
        "persist_forecasts": true
      }'
```

Response (abridged):

```json
{
  "mode": "generate",
  "target_season_order": 20262,
  "is_backtest": false,
  "best_model": {"code": "hist_gradient_boosting", "label": "Gradient boosting (hist)"},
  "candidate_models": [
    {"code": "naive_previous", "status": "evaluated", "metrics": {"wape": 9.4, "...": 0}},
    {"code": "linear_regression", "status": "evaluated", "metrics": {"wape": 7.1, "...": 0}},
    {"code": "random_forest", "status": "evaluated", "metrics": {"wape": 6.3, "...": 0}},
    {"code": "hist_gradient_boosting", "status": "evaluated", "metrics": {"wape": 5.8, "...": 0}},
    {"code": "xgboost", "status": "skipped", "note": "needs >= 5 training rows, have 2"}
  ],
  "metrics": {"validation": {"wape": 5.8, "mae": 41.2, "rmse": 63.9, "bias": -1.2}},
  "intervals": {"z": 1.96, "sigma_abs": 33.5, "sigma_rel": 0.082},
  "predictions": [
    {"district_id": 101, "product_id": 1, "predicted": 1180.0,
     "lower_bound": 1010.4, "upper_bound": 1349.6}
  ],
  "persisted": {"job_id": 44, "ml_model_id": 17, "forecast_method_code": "GRADIENT_BOOST",
                "prediction_results": 1, "forecasts_created": 1, "forecasts_updated": 0}
}
```

### Backtest example

```bash
curl -X POST http://localhost:8000/api/v1/ml-forecast/backtest \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"product_ids": [1]}'
```

Returns `is_backtest: true`, `metrics.backtest` (incl. `interval_coverage`) and
`predictions[].actual / .error` for every series.

---

## 11. Running and testing

```bash
# from backend/
pip install -r requirements.txt
pytest tests/unit/test_ml_engine.py -q
```

The tests cover metrics correctness, feature/leakage guarantees, aggregation,
forward forecasts, backtests, reproducibility, naive fallback, and the full
service persistence path (model → job → results → forecast → accuracy) on an
in-memory SQLite database.

Engine imports never require scikit-learn/XGBoost; they are pulled in lazily, so
the API starts even if those wheels are unavailable. Missing backends are simply
excluded from the candidate list.

---

## 12. Configuration knobs

`EngineConfig` (passed through from the request):

| Field | Default | Meaning |
| --- | --- | --- |
| `candidates` | all available | Model codes to evaluate |
| `random_state` | 42 | Determinism seed |
| `interval_z` | 1.96 | Interval width multiplier |
| `clamp_non_negative` | true | Demand ≥ 0 |

Request filters: `product_ids`, `district_ids`, `history_season_ids`,
`target_season_id`, `persist`, `persist_forecasts`, `notes`.

---

## 13. Limitations & roadmap

- One global model is shared across all series (pooled learning). Hierarchical
  or per-region models, and target-encoded district/product effects, are natural
  next steps.
- No external regressors yet (rainfall, price, population, storage capacity).
  The feature builder is the single place to add them.
- Intervals assume roughly symmetric residuals; quantile regression would give
  sharper tails.
- Persisting thousands of series is synchronous. For very large batches, move
  `generate` to a background worker and poll `/runs/{job_id}`.
- Time-series cross-validation (rolling-origin folds) would strengthen model
  selection beyond the single holdout season.
```
