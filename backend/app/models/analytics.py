"""
Advanced Analytics Models — Phase 13

ML model registry, prediction jobs, anomaly events,
segmentation results, and feature store.
"""

from sqlalchemy import (
    Column, String, Integer, ForeignKey, Boolean, Float,
    Text, DateTime, Date, JSON, Index
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class MLModel(BaseModel):
    """ML model registry — versioned model metadata."""

    __tablename__ = "ml_model"

    name        = Column(String(255), nullable=False)
    version     = Column(String(50),  nullable=False)
    model_type  = Column(String(100), nullable=False)   # arima | prophet | xgboost | isolation_forest | kmeans
    description = Column(Text,        nullable=True)

    # Training metadata
    training_start  = Column(DateTime, nullable=True)
    training_end    = Column(DateTime, nullable=True)
    training_rows   = Column(Integer,  nullable=True)
    hyperparameters = Column(JSON,     nullable=True)

    # Performance metrics
    metrics     = Column(JSON, nullable=True)   # {mape, rmse, mae, accuracy, ...}

    # Artifact storage
    artifact_path = Column(String(500), nullable=True)   # S3 / local path to serialised model
    feature_names = Column(JSON,        nullable=True)

    is_active     = Column(Boolean, default=False, nullable=False)   # only one active version per name
    trained_by    = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    predictions  = relationship("PredictionJob",  backref="model",    cascade="all, delete-orphan")
    evaluations  = relationship("ModelEvaluation", backref="model",   cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<MLModel(name={self.name}, v={self.version}, active={self.is_active})>"


class ModelEvaluation(BaseModel):
    """Periodic evaluation of a deployed ML model."""

    __tablename__ = "model_evaluation"

    ml_model_id    = Column(Integer, ForeignKey("ml_model.id", ondelete="CASCADE"), nullable=False)
    evaluated_at   = Column(DateTime, default=datetime.utcnow, nullable=False)
    evaluation_period_start = Column(Date, nullable=True)
    evaluation_period_end   = Column(Date, nullable=True)
    metrics        = Column(JSON, nullable=False)   # same keys as MLModel.metrics
    drift_score    = Column(Float, nullable=True)   # 0–1; > 0.3 triggers retraining
    trigger_retrain = Column(Boolean, default=False, nullable=False)
    notes          = Column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<ModelEvaluation(model={self.ml_model_id}, drift={self.drift_score})>"


class PredictionJob(BaseModel):
    """Batch prediction job executed by a ML model."""

    __tablename__ = "prediction_job"

    ml_model_id  = Column(Integer, ForeignKey("ml_model.id", ondelete="CASCADE"), nullable=False)
    job_type     = Column(String(100), nullable=False)   # demand_forecast | anomaly | segmentation | price
    status       = Column(String(30),  nullable=False, default="QUEUED")
    input_params = Column(JSON,        nullable=True)
    output_path  = Column(String(500), nullable=True)
    rows_in      = Column(Integer,     nullable=True)
    rows_out     = Column(Integer,     nullable=True)
    started_at   = Column(DateTime,    nullable=True)
    finished_at  = Column(DateTime,    nullable=True)
    duration_seconds = Column(Float,   nullable=True)
    error_message = Column(Text,       nullable=True)
    triggered_by = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    results      = relationship("PredictionResult", backref="job", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<PredictionJob(id={self.id}, type={self.job_type}, status={self.status})>"


class PredictionResult(BaseModel):
    """Individual row produced by a prediction job."""

    __tablename__ = "prediction_result"

    job_id       = Column(Integer, ForeignKey("prediction_job.id", ondelete="CASCADE"), nullable=False)
    entity_type  = Column(String(50), nullable=False)   # product | district | supplier
    entity_id    = Column(Integer,    nullable=False)
    prediction_date = Column(Date,    nullable=True)
    predicted_value = Column(Float,   nullable=True)
    lower_bound  = Column(Float,      nullable=True)
    upper_bound  = Column(Float,      nullable=True)
    confidence   = Column(Float,      nullable=True)
    extra        = Column(JSON,       nullable=True)

    __table_args__ = (
        Index("ix_prediction_result_job_entity", "job_id", "entity_type", "entity_id"),
    )

    def __repr__(self) -> str:
        return f"<PredictionResult(job={self.job_id}, entity={self.entity_type}:{self.entity_id})>"


class AnomalyEvent(BaseModel):
    """Detected anomaly from the anomaly-detection model."""

    __tablename__ = "anomaly_event"

    entity_type    = Column(String(50),  nullable=False)
    entity_id      = Column(Integer,     nullable=False)
    anomaly_type   = Column(String(100), nullable=False)  # demand_spike | demand_drop | price_anomaly | inventory_anomaly
    detected_at    = Column(DateTime,    default=datetime.utcnow, nullable=False)
    severity       = Column(String(20),  nullable=False, default="MEDIUM")  # LOW | MEDIUM | HIGH | CRITICAL
    anomaly_score  = Column(Float,       nullable=True)
    expected_value = Column(Float,       nullable=True)
    actual_value   = Column(Float,       nullable=True)
    description    = Column(Text,        nullable=True)
    is_resolved    = Column(Boolean,     default=False, nullable=False)
    resolved_at    = Column(DateTime,    nullable=True)
    resolved_by    = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    ml_model_id    = Column(Integer, ForeignKey("ml_model.id", ondelete="SET NULL"), nullable=True)

    __table_args__ = (
        Index("ix_anomaly_event_entity_time", "entity_type", "entity_id", "detected_at"),
    )

    def __repr__(self) -> str:
        return f"<AnomalyEvent(type={self.anomaly_type}, severity={self.severity}, resolved={self.is_resolved})>"


class CustomerSegment(BaseModel):
    """Customer/district segment produced by clustering."""

    __tablename__ = "customer_segment"

    name         = Column(String(255), nullable=False)
    description  = Column(Text,        nullable=True)
    model_version = Column(String(50), nullable=True)
    algorithm    = Column(String(50),  nullable=True, default="kmeans")
    num_clusters = Column(Integer,     nullable=True)
    features_used = Column(JSON,       nullable=True)
    cluster_centers = Column(JSON,     nullable=True)
    created_by   = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    is_active    = Column(Boolean,     default=True, nullable=False)

    members      = relationship("SegmentMember", backref="segment", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<CustomerSegment(id={self.id}, name={self.name})>"


class SegmentMember(BaseModel):
    """Assignment of an entity (district / product) to a segment."""

    __tablename__ = "segment_member"

    segment_id   = Column(Integer, ForeignKey("customer_segment.id", ondelete="CASCADE"), nullable=False)
    entity_type  = Column(String(50), nullable=False)
    entity_id    = Column(Integer,    nullable=False)
    cluster_id   = Column(Integer,    nullable=False)
    distance     = Column(Float,      nullable=True)   # distance to cluster centre
    assigned_at  = Column(DateTime,   default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<SegmentMember(segment={self.segment_id}, entity={self.entity_type}:{self.entity_id}, cluster={self.cluster_id})>"
