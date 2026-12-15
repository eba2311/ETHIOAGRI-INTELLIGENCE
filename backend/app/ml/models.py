"""
Candidate demand-forecast estimators.

Each estimator exposes a tiny, uniform interface so the engine can fit,
predict and rank them without caring which backend powers them:

    model = build_model("random_forest", feature_names=FEATURE_NAMES)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_val)
    model.feature_importances()   # dict feature -> importance, or None

scikit-learn and XGBoost are used when installed (they are pinned in
``requirements.txt``). If a backend is unavailable the model reports
``available() == False`` and is skipped during selection, so the engine keeps
running with the always-available NumPy linear fallback and the naive baseline.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

try:
    import numpy as np
except Exception:  # pragma: no cover - defensive
    np = None  # type: ignore

from app.ml.dataset import FEATURE_NAMES, LAG1_INDEX


def _sklearn():
    """Return the scikit-learn top-level package or ``None`` if unavailable."""
    try:
        import sklearn  # noqa: F401

        return sklearn
    except Exception:  # pragma: no cover
        return None


def _xgboost():
    """Return the xgboost package or ``None`` if unavailable."""
    try:
        import xgboost  # noqa: F401

        return xgboost
    except Exception:  # pragma: no cover
        return None


class BaseModel:
    """Common estimator contract."""

    code: str = "base"
    label: str = "Base"
    #: Minimum supervised rows required before the engine will fit this model.
    min_rows: int = 1

    def __init__(self, feature_names: Optional[List[str]] = None, **kwargs):
        self.feature_names = list(feature_names or FEATURE_NAMES)
        self._fitted = False

    @classmethod
    def available(cls) -> bool:
        return True

    def fit(self, X, y) -> "BaseModel":  # pragma: no cover - overridden
        raise NotImplementedError

    def predict(self, X):  # pragma: no cover - overridden
        raise NotImplementedError

    def feature_importances(self) -> Optional[Dict[str, float]]:  # pragma: no cover
        return None

    def params(self) -> Dict[str, object]:
        return {}


class NaivePreviousModel(BaseModel):
    """
    Seasonal persistence baseline: next season = the most recent observed
    season. Surprisingly hard to beat for many agricultural commodity series
    and a required sanity floor for any learned model.
    """

    code = "naive_previous"
    label = "Naive (previous season)"
    min_rows = 0

    def fit(self, X, y) -> "NaivePreviousModel":
        self._fitted = True
        return self

    def predict(self, X):
        if X is None or len(X) == 0:
            return np.zeros((0,), dtype=float) if np is not None else []
        return np.asarray(X[:, LAG1_INDEX], dtype=float)

    def feature_importances(self) -> Optional[Dict[str, float]]:
        return {"lag1_actual": 1.0}


class LinearRegressionModel(BaseModel):
    """
    Ordinary least squares with an intercept.

    Uses scikit-learn when present; otherwise a pure-NumPy ``lstsq`` solve so
    the engine always has at least one trained model. Coefficients are exposed
    as absolute feature importances for explainability.
    """

    code = "linear_regression"
    label = "Linear regression"
    min_rows = 2

    def __init__(self, feature_names: Optional[List[str]] = None, **kwargs):
        super().__init__(feature_names)
        self._model = None
        self._coef = None
        self._intercept = 0.0

    @classmethod
    def available(cls) -> bool:
        return np is not None

    def fit(self, X, y) -> "LinearRegressionModel":
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        if X.shape[0] < 2:
            # Degenerate case: predict the constant mean.
            self._intercept = float(y.mean()) if y.size else 0.0
            self._coef = np.zeros((X.shape[1],), dtype=float)
            self._fitted = True
            return self

        sk = _sklearn()
        if sk is not None:
            from sklearn.linear_model import LinearRegression

            self._model = LinearRegression()
            self._model.fit(X, y)
            self._coef = np.asarray(self._model.coef_, dtype=float)
            self._intercept = float(self._model.intercept_)
        else:  # pragma: no cover - exercised only without scikit-learn
            design = np.hstack([np.ones((X.shape[0], 1)), X])
            solution, *_ = np.linalg.lstsq(design, y, rcond=None)
            self._intercept = float(solution[0])
            self._coef = np.asarray(solution[1:], dtype=float)

        self._fitted = True
        return self

    def predict(self, X):
        X = np.asarray(X, dtype=float)
        if X.shape[0] == 0:
            return np.zeros((0,), dtype=float)
        if self._coef is None:
            return np.zeros((X.shape[0],), dtype=float)
        return X.dot(self._coef) + self._intercept

    def feature_importances(self) -> Optional[Dict[str, float]]:
        if self._coef is None:
            return None
        magnitudes = np.abs(self._coef)
        total = float(magnitudes.sum()) or 1.0
        return {
            self.feature_names[i]: round(float(magnitudes[i] / total), 4)
            for i in range(len(magnitudes))
        }

    def params(self) -> Dict[str, object]:
        return {"solver": "sklearn" if self._model is not None else "numpy-lstsq"}


class RandomForestModel(BaseModel):
    """Bagged decision trees capturing non-linear seasonality and interactions."""

    code = "random_forest"
    label = "Random forest"
    min_rows = 3

    def __init__(self, feature_names: Optional[List[str]] = None, random_state: int = 42):
        super().__init__(feature_names)
        self.random_state = random_state
        self._model = None
        self.n_estimators = 300

    @classmethod
    def available(cls) -> bool:
        return _sklearn() is not None and np is not None

    def fit(self, X, y) -> "RandomForestModel":
        from sklearn.ensemble import RandomForestRegressor

        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        n = X.shape[0]
        self.n_estimators = 50 if n < 50 else 300
        self._model = RandomForestRegressor(
            n_estimators=self.n_estimators,
            max_depth=12,
            min_samples_leaf=1,
            max_features="sqrt",
            random_state=self.random_state,
            n_jobs=-1,
        )
        self._model.fit(X, y)
        self._fitted = True
        return self

    def predict(self, X):
        X = np.asarray(X, dtype=float)
        if self._model is None or X.shape[0] == 0:
            return np.zeros((X.shape[0],), dtype=float)
        return np.asarray(self._model.predict(X), dtype=float)

    def feature_importances(self) -> Optional[Dict[str, float]]:
        if self._model is None or not hasattr(self._model, "feature_importances_"):
            return None
        imps = np.asarray(self._model.feature_importances_, dtype=float)
        total = float(imps.sum()) or 1.0
        return {
            self.feature_names[i]: round(float(imps[i] / total), 4)
            for i in range(len(imps))
        }

    def params(self) -> Dict[str, object]:
        return {"n_estimators": self.n_estimators, "max_depth": 12, "random_state": self.random_state}


class HistGradientBoostingModel(BaseModel):
    """Histogram-based gradient boosting — fast, strong tabular baseline (LightGBM-style)."""

    code = "hist_gradient_boosting"
    label = "Gradient boosting (hist)"
    min_rows = 5

    def __init__(self, feature_names: Optional[List[str]] = None, random_state: int = 42):
        super().__init__(feature_names)
        self.random_state = random_state
        self._model = None

    @classmethod
    def available(cls) -> bool:
        if _sklearn() is None or np is None:
            return False
        try:
            from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: F401

            return True
        except Exception:  # pragma: no cover
            return False

    def fit(self, X, y) -> "HistGradientBoostingModel":
        from sklearn.ensemble import HistGradientBoostingRegressor

        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        self._model = HistGradientBoostingRegressor(
            max_iter=300,
            learning_rate=0.05,
            max_depth=None,
            min_samples_leaf=5,
            l2_regularization=1.0,
            early_stopping=False,
            random_state=self.random_state,
        )
        self._model.fit(X, y)
        self._fitted = True
        return self

    def predict(self, X):
        X = np.asarray(X, dtype=float)
        if self._model is None or X.shape[0] == 0:
            return np.zeros((X.shape[0],), dtype=float)
        return np.asarray(self._model.predict(X), dtype=float)

    def feature_importances(self) -> Optional[Dict[str, float]]:
        # HistGradientBoosting exposes no native importances; use permutation
        # importance-free fallback (None) — the engine still reports metrics.
        return None

    def params(self) -> Dict[str, object]:
        return {"max_iter": 300, "learning_rate": 0.05, "random_state": self.random_state}


class XGBoostModel(BaseModel):
    """Extreme Gradient Boosting — optional; skipped cleanly when not installed."""

    code = "xgboost"
    label = "XGBoost"
    min_rows = 5

    def __init__(self, feature_names: Optional[List[str]] = None, random_state: int = 42):
        super().__init__(feature_names)
        self.random_state = random_state
        self._model = None

    @classmethod
    def available(cls) -> bool:
        return _xgboost() is not None and np is not None

    def fit(self, X, y) -> "XGBoostModel":
        from xgboost import XGBRegressor

        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        self._model = XGBRegressor(
            n_estimators=400,
            learning_rate=0.05,
            max_depth=6,
            subsample=0.9,
            colsample_bytree=0.9,
            reg_lambda=1.0,
            objective="reg:squarederror",
            random_state=self.random_state,
            n_jobs=-1,
        )
        self._model.fit(X, y)
        self._fitted = True
        return self

    def predict(self, X):
        X = np.asarray(X, dtype=float)
        if self._model is None or X.shape[0] == 0:
            return np.zeros((X.shape[0],), dtype=float)
        return np.asarray(self._model.predict(X), dtype=float)

    def feature_importances(self) -> Optional[Dict[str, float]]:
        if self._model is None:
            return None
        try:
            imps = np.asarray(self._model.feature_importances_, dtype=float)
        except Exception:  # pragma: no cover
            return None
        total = float(imps.sum()) or 1.0
        return {
            self.feature_names[i]: round(float(imps[i] / total), 4)
            for i in range(len(imps))
        }

    def params(self) -> Dict[str, object]:
        return {"n_estimators": 400, "learning_rate": 0.05, "max_depth": 6, "random_state": self.random_state}


# Registry mapping stable model codes (used by the API and persisted Forecasts)
# to their estimator classes. Order here defines the default candidate order.
MODEL_REGISTRY: Dict[str, type[BaseModel]] = {
    "naive_previous": NaivePreviousModel,
    "linear_regression": LinearRegressionModel,
    "random_forest": RandomForestModel,
    "hist_gradient_boosting": HistGradientBoostingModel,
    "xgboost": XGBoostModel,
}


def build_model(code: str, feature_names: Optional[List[str]] = None, **kwargs) -> BaseModel:
    """Instantiate a model by code. Raises ``KeyError`` for unknown codes."""
    try:
        cls = MODEL_REGISTRY[code]
    except KeyError as exc:
        raise KeyError(f"Unknown forecast model '{code}'") from exc
    return cls(feature_names=feature_names, **kwargs)


def available_model_codes() -> List[str]:
    """All model codes whose backend is importable in this environment."""
    return [code for code, cls in MODEL_REGISTRY.items() if cls.available()]


def model_label(code: str) -> str:
    cls: Optional[Callable[..., BaseModel]] = MODEL_REGISTRY.get(code)
    return getattr(cls, "label", code)
