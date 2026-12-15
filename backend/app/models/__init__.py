"""
SQLAlchemy ORM Models

All database models for ETHIOAGRI INTELLIGENCE.
"""

# Import all models to register them with SQLAlchemy
from app.models import (  # noqa: F401
    user,
    role,
    permission,
    geographic,
    season,
    product,
    purchasing,
    dataset,
    forecast,
    inventory,
    audit_log,
    system_config,
    reporting,
    mobile_api,
    analytics,
    integration,
    i18n,
)

# Named re-exports used throughout the codebase
from app.models.user import User                                    # noqa: F401
from app.models.product import (  # noqa: F401
    Product,
    ProductCategory,
    Category,
    UnitOfMeasure,
    ProductSeasonRule,
)
from app.models.geographic import Region, Zone, District, Kebele      # noqa: F401
from app.models.season import Season                                 # noqa: F401
from app.models.purchasing import (  # noqa: F401
    Supplier,
    SupplierProduct,
    PurchaseOrder,
    PurchaseOrderItem,
    SupplierPayment,
    SupplierPerformance,
    BudgetAllocation,
)
from app.models.forecast import (  # noqa: F401
    HistoricalDemand,
    ForecastMethod,
    Forecast,
    ForecastAccuracy,
    ForecastAssumption,
)
from app.models.inventory import (  # noqa: F401
    InventoryStock,
    Warehouse,
    InventoryTransaction,
    InventoryExpiration,
    InventoryAdjustment,
    StockLevelHistory,
    WarehouseCapacity,
    InventoryTransactionLog,
)
from app.models.reporting import (                                   # noqa: F401
    ReportTemplate, SavedReport, ReportSchedule,
    ReportExecution, AnalyticsCache, DashboardWidget,
)
from app.models.mobile_api import (                                 # noqa: F401
    APIKey, APIKeyUsageLog, MobileDevice,
    PushNotification, RateLimitBucket,
)
from app.models.analytics import (                                   # noqa: F401
    MLModel, ModelEvaluation, PredictionJob, PredictionResult,
    AnomalyEvent, CustomerSegment, SegmentMember,
)
from app.models.integration import (                                # noqa: F401
    IntegrationConfig, WebhookRegistration, WebhookDelivery,
    IntegrationSyncJob, ExternalEvent,
)
from app.models.i18n import (                                       # noqa: F401
    Language, Translation, UserLanguagePreference,
)

__all__ = [
    # Modules
    "user", "role", "permission", "geographic", "season", "product",
    "purchasing", "dataset", "forecast", "inventory", "audit_log",
    "system_config", "reporting", "mobile_api", "analytics", "integration",
    "i18n",
    # Commonly used classes
    "User", "Product", "Category", "ProductCategory", "UnitOfMeasure",
    "ProductSeasonRule", "Region", "Zone", "District", "Kebele", "Season",
    "PurchaseOrder", "PurchaseOrderItem", "Supplier", "SupplierProduct",
    "SupplierPayment", "SupplierPerformance", "BudgetAllocation",
    "InventoryStock", "Warehouse", "InventoryTransaction",
    "InventoryExpiration", "InventoryAdjustment", "StockLevelHistory",
    "WarehouseCapacity", "InventoryTransactionLog",
    "HistoricalDemand", "ForecastMethod", "Forecast", "ForecastAccuracy",
    "ForecastAssumption",
    "ReportTemplate", "SavedReport", "ReportSchedule",
    "ReportExecution", "AnalyticsCache", "DashboardWidget",
    "APIKey", "APIKeyUsageLog", "MobileDevice",
    "PushNotification", "RateLimitBucket",
    "MLModel", "ModelEvaluation", "PredictionJob", "PredictionResult",
    "AnomalyEvent", "CustomerSegment", "SegmentMember",
    "IntegrationConfig", "WebhookRegistration", "WebhookDelivery",
    "IntegrationSyncJob", "ExternalEvent",
    "Language", "Translation", "UserLanguagePreference",
]
