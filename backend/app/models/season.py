"""
Agricultural Season Model

Manages agricultural seasons and time periods for forecasting.
"""

from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey, Text, Date
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class Season(BaseModel):
    """Agricultural season model."""

    __tablename__ = "season"

    # Basic information
    name = Column(String(100), nullable=False)
    code = Column(String(20), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)

    # Year and sequence
    year = Column(Integer, nullable=False)
    season_number = Column(Integer, nullable=False)  # 1 for Belg, 2 for Kiremt, etc.

    # Season dates
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)

    # Planting period
    planting_period_start = Column(Date, nullable=True)
    planting_period_end = Column(Date, nullable=True)

    # Purchasing period
    purchasing_period_start = Column(Date, nullable=False)
    purchasing_period_end = Column(Date, nullable=False)

    # Forecasting deadline
    forecast_deadline_date = Column(Date, nullable=False)

    # Status
    status = Column(String(20), default="PLANNING", nullable=False)  # PLANNING, ACTIVE, COMPLETED, ARCHIVED

    # Metadata
    is_primary = Column(Boolean, default=False, nullable=False)  # Is this the main season for the year?
    is_active = Column(Boolean, default=True, nullable=False)

    created_by = Column(Integer, ForeignKey("user.id"), nullable=False)
    updated_by = Column(Integer, ForeignKey("user.id"), nullable=True)

    # Relationships
    creator = relationship("User", foreign_keys=[created_by], backref="created_seasons")
    updater = relationship("User", foreign_keys=[updated_by], backref="updated_seasons")

    def __repr__(self) -> str:
        """String representation."""
        return f"<Season(id={self.id}, code={self.code}, status={self.status})>"

    @property
    def is_ongoing(self) -> bool:
        """Check if season is currently ongoing."""
        today = datetime.now().date()
        return self.start_date <= today <= self.end_date

    @property
    def has_started(self) -> bool:
        """Check if season has started."""
        return datetime.now().date() >= self.start_date

    @property
    def days_until_forecast_deadline(self) -> int:
        """Days remaining until forecast deadline."""
        days = (self.forecast_deadline_date - datetime.now().date()).days
        return max(0, days)

    @property
    def forecast_deadline_passed(self) -> bool:
        """Check if forecast deadline has passed."""
        return datetime.now().date() > self.forecast_deadline_date
