"""
SQLAlchemy Base Model

Base class for all ORM models in the application.
"""

from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, DateTime, func, Integer
from datetime import datetime

# Create declarative base
Base = declarative_base()


class BaseModel(Base):
    """
    Base model class for all ORM models.

    Provides common fields:
    - id: Primary key
    - created_at: Record creation timestamp
    - updated_at: Record update timestamp
    """

    __abstract__ = True

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
