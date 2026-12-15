"""
Application Configuration Management

Centralized configuration for ETHIOAGRI INTELLIGENCE backend.
Loads from environment variables with sensible defaults.
"""

import os
from typing import List, Optional
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # ==================== GENERAL ====================
    env: str = Field(default="development", description="Environment (development/staging/production)")
    debug: bool = Field(default=True, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    project_name: str = Field(default="ETHIOAGRI INTELLIGENCE", description="Project name")
    project_version: str = Field(default="1.0.0", description="Project version")
    api_v1_str: str = Field(default="/api/v1", description="API v1 prefix")
    allowed_hosts: List[str] = Field(
        default=["localhost", "127.0.0.1"],
        description="Allowed hosts for CORS"
    )

    # ==================== DATABASE ====================
    database_url: str = Field(
        default="postgresql://user:password@localhost:5432/ethioagri_db",
        description="PostgreSQL connection URL"
    )
    database_echo: bool = Field(default=False, description="Echo SQL queries")
    database_pool_size: int = Field(default=20, description="Database connection pool size")
    database_max_overflow: int = Field(default=10, description="Max overflow connections")
    database_pool_pre_ping: bool = Field(default=True, description="Test connections before use")

    # ==================== SECURITY ====================
    secret_key: str = Field(
        default="your-super-secret-key-change-in-production",
        description="Secret key for JWT signing"
    )
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, description="Access token expiration (minutes)")
    refresh_token_expire_days: int = Field(default=7, description="Refresh token expiration (days)")
    password_min_length: int = Field(default=12, description="Minimum password length")
    password_require_uppercase: bool = Field(default=True, description="Require uppercase in password")
    password_require_lowercase: bool = Field(default=True, description="Require lowercase in password")
    password_require_numbers: bool = Field(default=True, description="Require numbers in password")
    password_require_special_chars: bool = Field(default=True, description="Require special chars in password")

    # ==================== CORS ====================
    cors_origins: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ],
        description="CORS allowed origins"
    )
    cors_credentials: bool = Field(default=True, description="CORS credentials")
    cors_methods: List[str] = Field(default=["*"], description="CORS methods")
    cors_headers: List[str] = Field(default=["*"], description="CORS headers")

    # ==================== REDIS ====================
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )
    redis_cache_expiration: int = Field(default=3600, description="Cache expiration (seconds)")

    # ==================== CELERY ====================
    celery_broker_url: str = Field(
        default="redis://localhost:6379/0",
        description="Celery broker URL"
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/0",
        description="Celery result backend URL"
    )
    celery_enabled: bool = Field(default=True, description="Enable Celery background tasks")
    celery_task_track_started: bool = Field(default=True, description="Track task started state")
    celery_task_time_limit: int = Field(default=1800, description="Task hard time limit (seconds)")
    celery_task_soft_time_limit: int = Field(default=1500, description="Task soft time limit (seconds)")

    # ==================== EMAIL ====================
    smtp_host: str = Field(default="smtp.gmail.com", description="SMTP host")
    smtp_port: int = Field(default=587, description="SMTP port")
    smtp_user: str = Field(default="", description="SMTP user")
    smtp_password: str = Field(default="", description="SMTP password")
    emails_from_email: str = Field(default="noreply@ethioagri.org", description="From email address")
    emails_from_name: str = Field(default="ETHIOAGRI INTELLIGENCE", description="From email name")

    # ==================== RATE LIMITING ====================
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_requests: int = Field(default=100, description="Rate limit requests per period")
    rate_limit_period: int = Field(default=60, description="Rate limit period (seconds)")

    # ==================== FILE UPLOAD ====================
    max_upload_file_size: int = Field(
        default=52428800,  # 50MB
        description="Maximum upload file size (bytes)"
    )
    allowed_upload_extensions: List[str] = Field(
        default=["xlsx", "xls", "csv"],
        description="Allowed file extensions for upload"
    )
    upload_directory: str = Field(default="./uploads", description="Upload directory path")

    # ==================== ML/FORECASTING ====================
    ml_model_path: str = Field(default="./ml_models", description="ML models directory")
    forecast_confidence_level: float = Field(default=0.90, description="Forecast confidence level")
    forecast_uncertainty_method: str = Field(default="bootstrap", description="Uncertainty estimation method")
    min_historical_records_for_forecast: int = Field(
        default=10,
        description="Minimum historical records required for forecasting"
    )

    # ==================== MLFLOW ====================
    mlflow_tracking_uri: str = Field(
        default="http://localhost:5000",
        description="MLflow tracking URI"
    )
    mlflow_experiment_name: str = Field(
        default="ethioagri_experiments",
        description="MLflow experiment name"
    )

    # ==================== DATA IMPORT ====================
    data_quality_threshold: float = Field(
        default=0.85,
        description="Minimum data quality score (0.0-1.0)"
    )
    duplicate_detection_enabled: bool = Field(default=True, description="Enable duplicate detection")
    auto_data_validation_enabled: bool = Field(default=True, description="Enable automatic validation")

    # ==================== AUDIT LOGGING ====================
    audit_logging_enabled: bool = Field(default=True, description="Enable audit logging")
    audit_log_retention_days: int = Field(default=365, description="Audit log retention (days)")

    # ==================== FORECAST SETTINGS ====================
    default_forecast_model: str = Field(default="xgboost", description="Default forecasting model")
    forecast_models_enabled: List[str] = Field(
        default=["baseline", "linear_regression", "random_forest", "xgboost"],
        description="Enabled forecast models"
    )

    # ==================== GEOGRAPHIC ====================
    geographic_system: str = Field(default="ethiopian_administrative", description="Geographic system")
    default_coordinate_system: str = Field(default="WGS84", description="Default coordinate system")

    # ==================== MONITORING ====================
    health_check_interval: int = Field(default=300, description="Health check interval (seconds)")
    performance_threshold_api_response_ms: int = Field(default=500, description="API response threshold (ms)")

    # ==================== LOGGING ====================
    log_format: str = Field(default="json", description="Log format (json/text)")
    log_to_file: bool = Field(default=True, description="Log to file")
    log_file_path: str = Field(default="./logs/app.log", description="Log file path")
    log_file_max_bytes: int = Field(default=10485760, description="Max log file size (bytes)")

    # ==================== TESTING ====================
    testing: bool = Field(default=False, description="Testing mode")
    test_database_url: Optional[str] = Field(
        default=None,
        description="Test database URL"
    )

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string if needed."""
        if isinstance(v, str):
            s = v.strip()
            if s.startswith("["):
                import json
                return json.loads(s)
            return [origin.strip() for origin in s.split(",") if origin.strip()]
        return v

    @validator("allowed_hosts", pre=True)
    def parse_allowed_hosts(cls, v):
        """Parse allowed hosts from string if needed."""
        if isinstance(v, str):
            s = v.strip()
            if s.startswith("["):
                import json
                return json.loads(s)
            return [host.strip() for host in s.split(",") if host.strip()]
        return v

    @validator("forecast_models_enabled", pre=True)
    def parse_forecast_models(cls, v):
        """Parse forecast models from string if needed."""
        if isinstance(v, str):
            return [model.strip() for model in v.split(",")]
        return v

    @property
    def database_url_async(self) -> str:
        """Get async database URL for async PostgreSQL driver."""
        return self.database_url.replace("postgresql://", "postgresql+asyncpg://")

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.env.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.env.lower() == "development"

    @property
    def is_testing(self) -> bool:
        """Check if running in testing mode."""
        return self.testing


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.

    Returns:
        Settings: Application configuration instance
    """
    return Settings()


# Create global settings instance
settings = get_settings()
