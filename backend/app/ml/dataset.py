"""
Panel construction and time-aware feature engineering.

The engine models demand at the ``district x product x season`` grain. Every
historical record is reduced to a *season observation* (actual + planned
quantities per series per season), aggregated deterministically, and then
expanded into supervised rows using **only past observations** as features.

Why this design
---------------
- Agricultural demand is seasonal and sparse. Pooling all district/product
  series into one supervised table lets a single model learn shared structure
  (seasonality, trend, level) while still receiving series identity features.
- Features are computed strictly from seasons *before* the target season, so a
  backtest of the latest season reports genuinely out-of-sample accuracy.
- There is no dependency on pandas at import time; plain Python + NumPy keeps
  startup cheap and the module testable in isolation.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Optional

try:  # NumPy is a hard dependency of the platform, but degrade gracefully.
    import numpy as np
except Exception:  # pragma: no cover - defensive
    np = None  # type: ignore


# Ordered feature contract shared by training and prediction. Changing this
# list is a breaking change for serialized models / stored feature importances.
FEATURE_NAMES: List[str] = [
    "lag1_actual",
    "lag2_actual",
    "lag3_actual",
    "rolling_mean_last3",
    "rolling_mean_all",
    "rolling_std_last3",
    "trend_slope",
    "lag1_planned",
    "planned_ratio",
    "series_length",
    "time_index",
    "district_id",
    "product_id",
]

# Index of the lag-1 feature; models that require the most recent history
# (e.g. the naive baseline) read directly from this position.
LAG1_INDEX = FEATURE_NAMES.index("lag1_actual")


def season_order(year: int, season_number: int) -> int:
    """
    Monotonic integer ordering of a season.

    ``year * 10 + season_number`` yields a strict total order across years and
    works for any number of seasons per year (Kiremt/Belg today, more later).
    """
    return int(year) * 10 + int(season_number)


def _finite(value: Optional[float], default: float = 0.0) -> float:
    """Convert to float, replacing ``None``/non-finite with ``default``."""
    if value is None:
        return default
    try:
        f = float(value)
    except (TypeError, ValueError):
        return default
    if f != f or f in (float("inf"), float("-inf")):  # NaN / inf
        return default
    return f


def _mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _std(values: List[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = _mean(values)
    var = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return var ** 0.5


def _slope(values: List[float]) -> float:
    """
    Least-squares slope of ``values`` against their integer index.

    A unit slope means demand is trending by +1 unit per season. Returns 0 for
    fewer than two points so constant/sparse series are neutral.
    """
    n = len(values)
    if n < 2:
        return 0.0
    xs = list(range(n))
    mean_x = (n - 1) / 2.0
    mean_y = _mean(values)
    denom = sum((x - mean_x) ** 2 for x in xs)
    if denom == 0:
        return 0.0
    numer = sum((xs[i] - mean_x) * (values[i] - mean_y) for i in range(n))
    return numer / denom


def _build_series(records: Iterable[dict]) -> Dict[tuple, List[dict]]:
    """
    Aggregate raw records into per-series season observations.

    Duplicate rows for the same ``(district_id, product_id, season_order)`` are
    summed for actual quantity and averaged (ignoring ``None``) for planned.
    ``season_id`` retains the first non-null identifier for traceability.
    """
    buckets: Dict[tuple, dict] = {}

    for rec in records:
        district_id = rec.get("district_id")
        product_id = rec.get("product_id")
        order = rec.get("season_order")
        if district_id is None or product_id is None or order is None:
            continue

        key = (district_id, product_id, int(order))
        actual = _finite(rec.get("actual"), 0.0)
        planned_raw = rec.get("planned")
        planned = None if planned_raw is None else _finite(planned_raw, 0.0)

        bucket = buckets.get(key)
        if bucket is None:
            buckets[key] = {
                "district_id": district_id,
                "product_id": product_id,
                "season_order": int(order),
                "season_id": rec.get("season_id"),
                "actual": actual,
                "planned_sum": 0.0 if planned is None else planned,
                "planned_count": 0 if planned is None else 1,
                "has_planned": planned is not None,
                "rows": 1,
            }
        else:
            bucket["actual"] += actual
            if planned is not None:
                bucket["planned_sum"] += planned
                bucket["planned_count"] += 1
                bucket["has_planned"] = True
            if bucket.get("season_id") is None:
                bucket["season_id"] = rec.get("season_id")
            bucket["rows"] += 1

    series: Dict[tuple, List[dict]] = defaultdict(list)
    for (district_id, product_id, _order), b in buckets.items():
        planned = (b["planned_sum"] / b["planned_count"]) if b["planned_count"] else None
        series[(district_id, product_id)].append(
            {
                "district_id": district_id,
                "product_id": product_id,
                "season_id": b["season_id"],
                "season_order": b["season_order"],
                "actual": b["actual"],
                "planned": planned,
                "rows": b["rows"],
            }
        )

    for key in series:
        series[key].sort(key=lambda o: o["season_order"])
    return dict(series)


def _features(
    history: List[dict],
    meta: dict,
    time_index: int,
) -> List[float]:
    """
    Compute the feature vector from the *history* (seasons before the target).

    ``history`` must be sorted ascending by ``season_order`` and contain only
    observations strictly earlier than the season being predicted.
    """
    actuals = [_finite(h["actual"]) for h in history]
    planned_values = [h.get("planned") for h in history]

    lag1 = actuals[-1]
    lag2 = actuals[-2] if len(actuals) >= 2 else lag1
    lag3 = actuals[-3] if len(actuals) >= 3 else lag2

    last3 = actuals[-3:]
    mean_last3 = _mean(last3)
    mean_all = _mean(actuals)
    std_last3 = _std(last3)
    slope = _slope(actuals)

    # Most recent *known* planned figure; fall back to lag-1 actual when the
    # operational plan is missing (HistoricalDemand has no planned field).
    last_planned: Optional[float] = None
    for p in reversed(planned_values):
        if p is not None:
            last_planned = _finite(p)
            break
    if last_planned is None:
        last_planned = lag1
    ratio = (last_planned / lag1) if lag1 > 0 else 1.0

    return [
        lag1,
        lag2,
        lag3,
        mean_last3,
        mean_all,
        std_last3,
        slope,
        last_planned,
        ratio,
        float(len(history)),
        float(time_index),
        _finite(meta.get("district_id")),
        _finite(meta.get("product_id")),
    ]


def build_supervised(records: Iterable[dict]) -> tuple[List[dict], List[int]]:
    """
    Expand raw records into supervised training rows.

    Returns ``(rows, seasons)`` where each row has::

        {
            "district_id", "product_id", "season_id", "season_order",
            "target", "features": [..], "history": [season observations]
        }

    and ``seasons`` is the sorted list of distinct observed season orders.

    Only targets that have at least one prior observation become rows; a
    series' first season cannot be predicted and is reserved as history.
    """
    series = _build_series(records)

    all_seasons = sorted(
        {obs["season_order"] for obs_list in series.values() for obs in obs_list}
    )
    season_rank = {s: i for i, s in enumerate(all_seasons)}

    rows: List[dict] = []
    for (district_id, product_id), observations in series.items():
        meta = {"district_id": district_id, "product_id": product_id}
        for idx, obs in enumerate(observations):
            history = observations[:idx]
            if not history:
                continue
            rows.append(
                {
                    "district_id": district_id,
                    "product_id": product_id,
                    "season_id": obs.get("season_id"),
                    "season_order": obs["season_order"],
                    "target": _finite(obs["actual"]),
                    "features": _features(history, meta, season_rank[obs["season_order"]]),
                    "history": list(history),
                }
            )

    rows.sort(key=lambda r: (r["season_order"], str(r["district_id"]), str(r["product_id"])))
    return rows, all_seasons


def build_prediction_rows(
    records: Iterable[dict],
    target_season_order: int,
    target_season_id: Optional[int] = None,
) -> List[dict]:
    """
    Build feature rows for every series to forecast ``target_season_order``.

    Each series uses only observations with ``season_order < target`` as its
    history, guaranteeing the prediction is genuinely forward-looking. Returns
    rows shaped like supervised rows but without a ``target`` key.
    """
    series = _build_series(records)
    all_seasons = sorted(
        {obs["season_order"] for obs_list in series.values() for obs in obs_list}
    )
    season_rank = {s: i for i, s in enumerate(all_seasons)}

    target_order = int(target_season_order)
    # Ensure the target participates in time indexing even if unseen.
    if target_order not in season_rank:
        season_rank[target_order] = len(all_seasons)

    out: List[dict] = []
    for (district_id, product_id), observations in series.items():
        history = [o for o in observations if o["season_order"] < target_order]
        if not history:
            continue
        meta = {"district_id": district_id, "product_id": product_id}
        out.append(
            {
                "district_id": district_id,
                "product_id": product_id,
                "season_id": target_season_id,
                "season_order": target_order,
                "features": _features(history, meta, season_rank[target_order]),
                "history": list(history),
            }
        )

    out.sort(key=lambda r: (str(r["district_id"]), str(r["product_id"])))
    return out


def to_matrix(rows: List[dict]):
    """Stack ``features`` into a 2-D NumPy array (``n x len(FEATURE_NAMES)``)."""
    if np is None:
        raise RuntimeError("NumPy is required for the ML forecasting engine")
    if not rows:
        return np.zeros((0, len(FEATURE_NAMES)), dtype=float)
    return np.asarray([r["features"] for r in rows], dtype=float)


def targets(rows: List[dict]):
    """Return the target column as a 1-D NumPy array."""
    if np is None:
        raise RuntimeError("NumPy is required for the ML forecasting engine")
    return np.asarray([_finite(r.get("target")) for r in rows], dtype=float)
