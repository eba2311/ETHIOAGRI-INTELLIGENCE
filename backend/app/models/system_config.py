"""
System Configuration Model

Application-wide configuration settings managed through the database.
"""

from sqlalchemy import Column, String, Text, DateTime, Boolean
from datetime import datetime

from app.database.base import BaseModel


class SystemConfiguration(BaseModel):
    """
    System-wide configuration parameters.

    Allows administrators to configure the system without code changes.
    """

    __tablename__ = "system_configuration"

    # Configuration key
    config_key = Column(String(100), unique=True, nullable=False, index=True)

    # Configuration value and type
    config_value = Column(Text, nullable=False)
    config_type = Column(String(20), nullable=False)  # STRING, INTEGER, FLOAT, BOOLEAN, JSON

    # Description
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False)  # e.g., "ML", "DATA", "SYSTEM", "FORECAST"

    # Metadata
    is_editable = Column(Boolean, default=True, nullable=False)
    is_encrypted = Column(Boolean, default=False, nullable=False)  # For sensitive configs
    last_modified = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        """String representation."""
        return f"<SystemConfiguration(key={self.config_key}, type={self.config_type})>"

    @property
    def parsed_value(self):
        """Parse configuration value based on type."""
        if self.config_type == "INTEGER":
            return int(self.config_value)
        elif self.config_type == "FLOAT":
            return float(self.config_value)
        elif self.config_type == "BOOLEAN":
            return self.config_value.lower() in ["true", "1", "yes"]
        elif self.config_type == "JSON":
            import json
            return json.loads(self.config_value)
        else:
            return self.config_value
