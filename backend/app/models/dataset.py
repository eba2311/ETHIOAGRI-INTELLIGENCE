"""
Dataset and Data Import Models

Manages imported datasets and data import job tracking.
"""

from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, Boolean, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class Dataset(BaseModel):
    """Dataset model for tracking imported data."""

    __tablename__ = "dataset"

    # Basic information
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    source = Column(String(100), nullable=False)  # e.g., "EXCEL_IMPORT", "CSV_IMPORT", "API"

    # Status
    status = Column(String(20), default="DRAFT", nullable=False)

    # Data quality metrics
    record_count = Column(Integer, default=0, nullable=False)
    valid_records = Column(Integer, default=0, nullable=False)
    quality_score = Column(Float, nullable=True)

    # Dates
    data_period_start = Column(DateTime, nullable=True)
    data_period_end = Column(DateTime, nullable=True)

    # Relationships and tracking
    created_by = Column(Integer, ForeignKey("user.id"), nullable=False)
    approved_by = Column(Integer, ForeignKey("user.id"), nullable=True)
    approval_date = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)

    # Relationships
    creator = relationship("User", foreign_keys=[created_by], backref="created_datasets")
    approver = relationship("User", foreign_keys=[approved_by], backref="approved_datasets")

    def __repr__(self) -> str:
        """String representation."""
        return f"<Dataset(id={self.id}, name={self.name}, status={self.status})>"


class DatasetFile(BaseModel):
    """Tracks uploaded files associated with datasets."""

    __tablename__ = "dataset_file"

    # References
    dataset_id = Column(Integer, ForeignKey("dataset.id", ondelete="CASCADE"), nullable=False)

    # File information
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer, nullable=False)  # bytes
    file_hash = Column(String(64), nullable=True)  # SHA-256 hash

    # Upload metadata
    upload_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    uploaded_by = Column(Integer, ForeignKey("user.id"), nullable=False)

    # Relationships
    dataset = relationship("Dataset", backref="files")
    uploader = relationship("User", backref="uploaded_files")

    def __repr__(self) -> str:
        """String representation."""
        return f"<DatasetFile(id={self.id}, filename={self.filename})>"


class DataImportJob(BaseModel):
    """Tracks data import processing jobs."""

    __tablename__ = "data_import_job"

    # References
    dataset_id = Column(Integer, ForeignKey("dataset.id", ondelete="CASCADE"), nullable=False)

    # Job status
    job_status = Column(String(20), default="PENDING", nullable=False)
    started_date = Column(DateTime, nullable=True)
    completed_date = Column(DateTime, nullable=True)

    # Processing details
    rows_processed = Column(Integer, default=0, nullable=False)
    rows_successful = Column(Integer, default=0, nullable=False)
    rows_failed = Column(Integer, default=0, nullable=False)

    # Error tracking
    error_message = Column(Text, nullable=True)
    error_details = Column(Text, nullable=True)  # JSON with detailed errors

    # Relationships
    dataset = relationship("Dataset", backref="import_jobs")

    def __repr__(self) -> str:
        """String representation."""
        return f"<DataImportJob(id={self.id}, status={self.job_status})>"


class DataValidationResult(BaseModel):
    """Tracks validation issues found during data import."""

    __tablename__ = "data_validation_result"

    # References
    import_job_id = Column(Integer, ForeignKey("data_import_job.id", ondelete="CASCADE"), nullable=False)

    # Validation information
    validation_type = Column(String(50), nullable=False)  # e.g., "TYPE_CHECK", "RANGE_CHECK", "DUPLICATE"
    row_number = Column(Integer, nullable=True)
    field_name = Column(String(100), nullable=True)
    value_found = Column(String(500), nullable=True)

    # Issue details
    error_message = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False)  # ERROR, WARNING, INFO

    # Resolution
    is_resolved = Column(Boolean, default=False, nullable=False)
    resolution_notes = Column(Text, nullable=True)

    # Relationships
    import_job = relationship("DataImportJob", backref="validation_results")

    def __repr__(self) -> str:
        """String representation."""
        return f"<DataValidationResult(id={self.id}, severity={self.severity})>"
