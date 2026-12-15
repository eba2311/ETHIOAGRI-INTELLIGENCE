"""
Reporting & Analytics Models

Report generation, scheduling, and data aggregation for business intelligence.
"""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Float, Text, DateTime, Date, JSON, Time
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class ReportTemplate(BaseModel):
    """Report template definitions."""

    __tablename__ = "report_template"

    # Basic Information
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Classification
    report_type = Column(String(50), nullable=False)  # OPERATIONAL, FINANCIAL, AGRICULTURAL, EXECUTIVE
    category = Column(String(100), nullable=False)  # Sales, Supplier, Inventory, etc.
    
    # Configuration
    template_config = Column(JSON, nullable=False)  # Template structure
    default_filters = Column(JSON, nullable=True)  # Default filter values
    columns_to_display = Column(JSON, nullable=False)  # Columns to show
    sort_by = Column(JSON, nullable=True)  # Sort configuration
    
    # Metadata
    created_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    creator = relationship("User", backref="report_templates")
    saved_reports = relationship("SavedReport", backref="template", cascade="all, delete-orphan")
    schedules = relationship("ReportSchedule", backref="template", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ReportTemplate(id={self.id}, code={self.code}, type={self.report_type})>"


class SavedReport(BaseModel):
    """Generated and saved reports."""

    __tablename__ = "saved_report"

    # Reference
    report_template_id = Column(Integer, ForeignKey("report_template.id", ondelete="CASCADE"), nullable=False)

    # Report Information
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Data
    report_data = Column(JSON, nullable=False)  # Actual report data
    summary = Column(JSON, nullable=True)  # Summary statistics
    
    # Filters Applied
    filters_applied = Column(JSON, nullable=False)  # Filter parameters used
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    
    # Metadata
    generated_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    generation_time = Column(Float, nullable=True)  # Seconds to generate
    file_size = Column(Integer, nullable=True)  # Bytes
    
    # Timestamps
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    generator = relationship("User", backref="saved_reports")

    def __repr__(self) -> str:
        """String representation."""
        return f"<SavedReport(id={self.id}, template_id={self.report_template_id})>"

    @property
    def generated_by_id(self) -> int:
        """Compatibility property for report response schemas."""
        return self.generated_by


class ReportSchedule(BaseModel):
    """Automated report scheduling."""

    __tablename__ = "report_schedule"

    # Reference
    report_template_id = Column(Integer, ForeignKey("report_template.id", ondelete="CASCADE"), nullable=False)

    # Schedule Information
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Schedule Configuration
    frequency = Column(String(50), nullable=False)  # DAILY, WEEKLY, MONTHLY, QUARTERLY, YEARLY
    scheduled_time = Column(Time, nullable=False)  # Time to run
    day_of_week = Column(Integer, nullable=True)  # 0-6 for WEEKLY
    day_of_month = Column(Integer, nullable=True)  # 1-31 for MONTHLY
    
    # Recipients
    email_recipients = Column(JSON, nullable=False)  # Email list
    include_attachments = Column(Boolean, default=True, nullable=False)
    attachment_format = Column(String(20), nullable=True)  # PDF, EXCEL, CSV
    
    # Filters
    report_filters = Column(JSON, nullable=True)  # Filters to apply
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)
    
    # Metadata
    created_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    # Relationships
    creator = relationship("User", backref="report_schedules")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ReportSchedule(id={self.id}, frequency={self.frequency})>"


class ReportExecution(BaseModel):
    """Log of report executions."""

    __tablename__ = "report_execution"

    # Reference
    report_template_id = Column(Integer, ForeignKey("report_template.id", ondelete="CASCADE"), nullable=False)
    schedule_id = Column(Integer, ForeignKey("report_schedule.id", ondelete="SET NULL"), nullable=True)

    # Execution Details
    status = Column(String(50), nullable=False)  # SUCCESS, FAILED, PARTIAL
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    execution_time = Column(Float, nullable=True)  # Seconds
    
    # Results
    rows_processed = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Output
    output_format = Column(String(20), nullable=True)  # PDF, EXCEL, etc.
    file_path = Column(String(500), nullable=True)
    file_size = Column(Integer, nullable=True)
    
    # Metadata
    executed_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    # Relationships
    executor = relationship("User", backref="report_executions")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ReportExecution(id={self.id}, status={self.status})>"


class AnalyticsCache(BaseModel):
    """Cache for analytics computations."""

    __tablename__ = "analytics_cache"

    # Key Information
    cache_key = Column(String(255), unique=True, nullable=False, index=True)
    cache_type = Column(String(50), nullable=False)  # AGGREGATION, ANALYSIS, COMPUTATION
    
    # Data
    cached_data = Column(JSON, nullable=False)
    
    # Validity
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    
    # Metadata
    generation_time = Column(Float, nullable=True)  # Seconds to generate
    hit_count = Column(Integer, default=0, nullable=False)

    def __repr__(self) -> str:
        """String representation."""
        return f"<AnalyticsCache(key={self.cache_key})>"


class DashboardWidget(BaseModel):
    """Dashboard widget configurations."""

    __tablename__ = "dashboard_widget"

    # Widget Information
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    
    # Configuration
    widget_type = Column(String(50), nullable=False)  # CHART, TABLE, KPI, MAP, etc.
    data_source = Column(String(255), nullable=False)  # API endpoint or query
    refresh_interval = Column(Integer, nullable=True)  # Seconds
    
    # Display Configuration
    display_config = Column(JSON, nullable=False)  # Chart type, colors, etc.
    filters = Column(JSON, nullable=True)  # Available filters
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    created_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    def __repr__(self) -> str:
        """String representation."""
        return f"<DashboardWidget(id={self.id}, code={self.code})>"
