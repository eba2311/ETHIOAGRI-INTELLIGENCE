"""
Audit Logging Model

Comprehensive activity and change tracking for compliance and security.
"""

from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, Boolean, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class AuditLog(BaseModel):
    """
    Audit log for tracking all significant system activities.

    Maintains complete history of user actions for compliance and security.
    """

    __tablename__ = "audit_log"

    # User information
    user_id = Column(Integer, ForeignKey("user.id"), nullable=True)  # NULL for system actions

    # Action information
    action_type = Column(String(50), nullable=False, index=True)  # e.g., "LOGIN", "DATA_IMPORT", "FORECAST_APPROVE"
    entity_type = Column(String(50), nullable=True)  # Type of entity affected (User, Forecast, Dataset, etc.)
    entity_id = Column(Integer, nullable=True)  # ID of affected entity

    # Action details (JSON for flexibility)
    action_details = Column(JSON, nullable=True)

    # Request information
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(String(500), nullable=True)
    request_path = Column(String(500), nullable=True)
    request_method = Column(String(10), nullable=True)

    # Status
    status = Column(String(20), nullable=False)  # SUCCESS, FAILURE, PARTIAL
    error_message = Column(Text, nullable=True)

    # Timestamp
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    user = relationship("User", backref="audit_logs")

    def __repr__(self) -> str:
        """String representation."""
        return f"<AuditLog(action={self.action_type}, status={self.status}, timestamp={self.timestamp})>"
