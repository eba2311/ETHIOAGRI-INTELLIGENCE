"""
Forecast evaluation metrics.

All functions accept two equal-length sequences of numeric values:
``actual`` (observed demand) and ``predicted`` (forecast demand). They are
robust to empty input, ``None`` values and zero observations, which matter
because agricultural demand series frequently contain genuine zeros and the
SRS explicitly requires distinguishing "no demand" from "unknown demand".

The canonical metric for aggregate demand planning is **WAPE** (Weighted
Absolute Percentage Error): unlike MAPE it is not distorted by individual
small/zero series because it weights each error by the total actual volume.
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence


def _clean(actual: Sequence[float], predicted: Sequence[float]) -> tuple[List[float], List[float]]:
    """Coerce to float lists of equal length, dropping non-finite pairs."""
    a_out: List[float] = []
    p_out: List[float] = []
    for a, p in zip(actual, predicted):
        if a is None or p is None:
            continue
        try:
            af = float(a)
            pf = float(p)
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(af) and math.isfinite(pf)):
            continue
        a_out.append(af)
        p_out.append(pf)
    return a_out, p_out


def mae(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Mean Absolute Error — average magnitude of forecast errors."""
    a, p = _clean(actual, predicted)
    if not a:
        return 0.0
    return sum(abs(x - y) for x, y in zip(a, p)) / len(a)


def mse(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Mean Squared Error."""
    a, p = _clean(actual, predicted)
    if not a:
        return 0.0
    return sum((x - y) ** 2 for x, y in zip(a, p)) / len(a)


def rmse(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Root Mean Squared Error — penalises large forecast misses."""
    return math.sqrt(mse(actual, predicted))


def wape(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """
    Weighted Absolute Percentage Error, expressed as a percentage (0-100+).

    ``sum(|actual - predicted|) / sum(|actual|) * 100``

    This is the primary model-selection metric: it answers "what share of the
    total demand volume did we get wrong?" and is well-behaved when many
    districts have low or zero volume.
    """
    a, p = _clean(actual, predicted)
    if not a:
        return 0.0
    denom = sum(abs(x) for x in a)
    if denom == 0:
        return 0.0
    return sum(abs(x - y) for x, y in zip(a, p)) / denom * 100.0


def mape(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """
    Mean Absolute Percentage Error (%), skipping zero actuals.

    Reported for continuity with business dashboards but **not** used for
    model selection because zero-inflated demand series make it unstable.
    """
    a, p = _clean(actual, predicted)
    errors = [abs((x - y) / x) * 100.0 for x, y in zip(a, p) if x != 0]
    if not errors:
        return 0.0
    return sum(errors) / len(errors)


def smape(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Symmetric MAPE (%), bounded to 0-200."""
    a, p = _clean(actual, predicted)
    errors = [
        2.0 * abs(x - y) / (abs(x) + abs(y)) * 100.0
        for x, y in zip(a, p)
        if (abs(x) + abs(y)) != 0
    ]
    if not errors:
        return 0.0
    return sum(errors) / len(errors)


def bias(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """
    Forecast bias as a percentage of total actual volume.

    Positive => the model systematically **over-forecasts** on aggregate;
    negative => under-forecasts. Bias near zero means errors cancel out.
    """
    a, p = _clean(actual, predicted)
    if not a:
        return 0.0
    denom = sum(abs(x) for x in a)
    if denom == 0:
        return 0.0
    return sum(y - x for x, y in zip(a, p)) / denom * 100.0


def r2(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Coefficient of determination (1.0 perfect, 0.0 = mean predictor)."""
    a, p = _clean(actual, predicted)
    if not a:
        return 0.0
    mean_a = sum(a) / len(a)
    ss_tot = sum((x - mean_a) ** 2 for x in a)
    if ss_tot == 0:
        return 0.0
    ss_res = sum((x - y) ** 2 for x, y in zip(a, p))
    return 1.0 - ss_res / ss_tot


def interval_coverage(
    actual: Sequence[float],
    lower: Sequence[float],
    upper: Sequence[float],
) -> float:
    """Fraction (0-1) of observations that fall inside the prediction interval."""
    count = 0
    total = 0
    for a, lo, hi in zip(actual, lower, upper):
        if a is None or lo is None or hi is None:
            continue
        total += 1
        if float(lo) <= float(a) <= float(hi):
            count += 1
    return (count / total) if total else 0.0


def evaluate(actual: Sequence[float], predicted: Sequence[float]) -> Dict[str, float]:
    """
    Compute the full metric bundle for one set of predictions.

    Values are rounded to four decimal places so the payload is clean JSON for
    API responses and storage in ``ml_model.metrics`` (a JSON column).
    """
    return {
        "mae": round(mae(actual, predicted), 4),
        "rmse": round(rmse(actual, predicted), 4),
        "wape": round(wape(actual, predicted), 4),
        "mape": round(mape(actual, predicted), 4),
        "smape": round(smape(actual, predicted), 4),
        "bias": round(bias(actual, predicted), 4),
        "r2": round(r2(actual, predicted), 4),
        "samples": len(_clean(actual, predicted)[0]),
    }
