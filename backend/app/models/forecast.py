"""
Forecasting Models

Forecast data, accuracy metrics, and historical demand tracking.
"""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Float, Text, DateTime, Date, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class HistoricalDemand(BaseModel):
    """Historical demand data for forecasting."""

    __tablename__ = "historical_demand"

    # References
    product_id = Column(Integer, ForeignKey("product.id", ondelete="CASCADE"), nullable=False, index=True)
    season_id = Column(Integer, ForeignKey("season.id", ondelete="CASCADE"), nullable=False, index=True)
    district_id = Column(Integer, ForeignKey("district.id", ondelete="CASCADE"), nullable=False, index=True)

    # Demand data
    quantity_purchased = Column(Float, nullable=False)
    quantity_used = Column(Float, nullable=True)
    record_date = Column(Date, nullable=False, index=True)

    # Data quality
    data_source = Column(String(100), nullable=True)  # e.g., "MANUAL", "IMPORT", "API"
    is_verified = Column(Boolean, default=False, nullable=False)

    # Relationships
    product = relationship("Product", backref="historical_demands")
    season = relationship("Season", backref="historical_demands")
    district = relationship("District", backref="historical_demands")

    def __repr__(self) -> str:
        """String representation."""
        return f"<HistoricalDemand(product_id={self.product_id}, season_id={self.season_id}, qty={self.quantity_purchased})>"


class ForecastMethod(BaseModel):
    """Forecasting method definitions."""

    __tablename__ = "forecast_method"

    # Basic information
    name = Column(String(100), nullable=False, unique=True)
    code = Column(String(20), unique=True, nullable=False)
    description = Column(Text, nullable=True)

    # Method configuration
    parameters = Column(JSON, nullable=True)  # e.g., {"alpha": 0.3, "trend": "additive"}

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    forecasts = relationship("Forecast", backref="method")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ForecastMethod(code={self.code}, name={self.name})>"


class Forecast(BaseModel):
    """Forecast records."""

    __tablename__ = "forecast"

    # References
    product_id = Column(Integer, ForeignKey("product.id", ondelete="CASCADE"), nullable=False, index=True)
    season_id = Column(Integer, ForeignKey("season.id", ondelete="CASCADE"), nullable=False, index=True)
    district_id = Column(Integer, ForeignKey("district.id", ondelete="CASCADE"), nullable=False, index=True)
    method_id = Column(Integer, ForeignKey("forecast_method.id"), nullable=False)

    # Forecast data
    predicted_quantity = Column(Float, nullable=False)
    confidence_level = Column(Float, default=0.5, nullable=False)  # 0.0 to 1.0

    # Timeline
    forecast_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    forecast_start_date = Column(Date, nullable=False)
    forecast_end_date = Column(Date, nullable=False)

    # Status
    status = Column(String(20), nullable=False, default="DRAFT")  # DRAFT, APPROVED, ACTIVE, ARCHIVED

    # Notes
    notes = Column(Text, nullable=True)

    # Relationships
    product = relationship("Product", backref="forecasts")
    season = relationship("Season", backref="forecasts")
    district = relationship("District", backref="forecasts")
    accuracy = relationship("ForecastAccuracy", uselist=False, backref="forecast", cascade="all, delete-orphan")
    assumptions = relationship("ForecastAssumption", backref="forecast", cascade="all, delete-orphan")

    @property
    def forecast_method(self) -> str:
        """
        Forecasting method code used for this forecast.

        Exposes ``method.code`` under the attribute name expected by
        ``ForecastResponse`` / ``ForecastDetailResponse`` (which are populated
        with ``from_attributes=True``), avoiding a serialization failure.
        """
        return self.method.code if self.method is not None else "UNKNOWN"

    def __repr__(self) -> str:
        """String representation."""
        return f"<Forecast(id={self.id}, product_id={self.product_id}, qty={self.predicted_quantity}, status={self.status})>"


class ForecastAccuracy(BaseModel):
    """Forecast accuracy metrics."""

    __tablename__ = "forecast_accuracy"

    # Reference
    forecast_id = Column(Integer, ForeignKey("forecast.id", ondelete="CASCADE"), nullable=False, unique=True)

    # Actual value
    actual_quantity = Column(Float, nullable=True)

    # Accuracy metrics
    mae = Column(Float, nullable=True)  # Mean Absolute Error
    rmse = Column(Float, nullable=True)  # Root Mean Square Error
    mape = Column(Float, nullable=True)  # Mean Absolute Percentage Error
    r_squared = Column(Float, nullable=True)  # R-squared (0 to 1)

    # Calculation timestamp
    calculated_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self) -> str:
        """String representation."""
        return f"<ForecastAccuracy(forecast_id={self.forecast_id}, mae={self.mae}, rmse={self.rmse})>"


class ForecastAssumption(BaseModel):
    """Assumptions made in forecasts."""

    __tablename__ = "forecast_assumption"

    # Reference
    forecast_id = Column(Integer, ForeignKey("forecast.id", ondelete="CASCADE"), nullable=False, index=True)

    # Assumption data
    assumption_key = Column(String(100), nullable=False)
    assumption_value = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)

    def __repr__(self) -> str:
        """String representation."""
        return f"<ForecastAssumption(key={self.assumption_key}, value={self.assumption_value})>"

