"""
ETHIOAGRI INTELLIGENCE - FastAPI Application

Main application entry point with middleware, routes, and configuration.
"""

from contextlib import asynccontextmanager
from typing import Generator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.config import settings
from app.logging_config import setup_logging
from app.middleware import (
    JWTAuthMiddleware,
    RequestLoggingMiddleware,
    ErrorHandlerMiddleware,
    LocaleMiddleware,
)
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.monitoring.metrics import PrometheusMiddleware, setup_metrics
from app.exceptions import EthioagriException

# Setup logging
logger = setup_logging()


# ==================== APPLICATION LIFECYCLE ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifespan events (startup and shutdown).

    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("🚀 Starting ETHIOAGRI INTELLIGENCE application")
    logger.info(f"Environment: {settings.env}")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"Database: {settings.database_url.split('@')[1] if '@' in settings.database_url else settings.database_url}")

    try:
        from app.database.database import init_db, SessionLocal
        await init_db()

        # Bootstrap a default admin for first run (dev convenience)
        from app.models.user import User
        from app.utils.security import hash_password
        db = SessionLocal()
        try:
            legacy_admin = db.query(User).filter(User.email == "admin@ethioagri.local").first()
            if legacy_admin:
                legacy_admin.email = "admin@ethioagri.com"
                db.commit()
            elif db.query(User).filter(User.email == "admin@ethioagri.com").first() is None:
                admin = User(
                    email="admin@ethioagri.com",
                    first_name="System",
                    last_name="Admin",
                    hashed_password=hash_password("AdminPass123!"),
                    is_active=True,
                    is_verified=True,
                )
                db.add(admin)
                db.commit()
                logger.info("Default admin created: admin@ethioagri.com / AdminPass123!")
        finally:
            db.close()

        # Seed internationalization data (languages + default translations)
        try:
            from app.services.i18n_service import seed_all
            seed_db = SessionLocal()
            try:
                result = seed_all(seed_db)
                logger.info(
                    "i18n seed complete: %s language(s), %s translation(s)",
                    result["languages"], result["translations"],
                )
            finally:
                seed_db.close()
        except Exception as seed_err:
            logger.warning(f"i18n seeding skipped: {seed_err}")

        # Seed Ethiopia's 11 regions and representative administrative zones
        try:
            from app.models.geographic import Region, Zone
            seed_db = SessionLocal()
            try:
                regions = [
                    ("Addis Ababa", "AA"),
                    ("Afar", "AF"),
                    ("Amhara", "AM"),
                    ("Benishangul-Gumuz", "BG"),
                    ("Central Ethiopia", "CE"),
                    ("Dire Dawa", "DD"),
                    ("Gambela", "GA"),
                    ("Harari", "HA"),
                    ("Oromia", "OR"),
                    ("Sidama", "SI"),
                    ("Somali", "SO"),
                    ("South Ethiopia", "SE"),
                    ("South West Ethiopia", "SW"),
                    ("Tigray", "TI"),
                ]
                for name, code in regions:
                    if seed_db.query(Region).filter(Region.code == code).first():
                        continue
                    seed_db.add(Region(name=name, code=code, is_active=True))
                seed_db.commit()

                zone_samples = [
                    ("OR", "East Hararghe", "EH"),
                    ("OR", "West Hararghe", "WH"),
                    ("AM", "North Gondar", "NG"),
                    ("AM", "South Wollo", "SWO"),
                    ("TI", "Central Tigray", "CT"),
                    ("TI", "Eastern Tigray", "ET"),
                    ("SO", "Liben", "LI"),
                    ("AF", "Zone 3", "A3"),
                    ("SI", "Sidama Zone", "SZ"),
                    ("SE", "Gedeo", "GE"),
                    ("AA", "Addis Ababa", "AAZ"),
                ]
                for region_code, zone_name, zone_code in zone_samples:
                    region = seed_db.query(Region).filter(Region.code == region_code).first()
                    if not region:
                        continue
                    exists = seed_db.query(Zone).filter(
                        Zone.region_id == region.id,
                        Zone.code == zone_code,
                    ).first()
                    if not exists:
                        seed_db.add(Zone(
                            region_id=region.id,
                            name=zone_name,
                            code=zone_code,
                            is_active=True,
                        ))
                seed_db.commit()
                logger.info("Geographic reference seed complete")
            finally:
                seed_db.close()
        except Exception as seed_err:
            logger.warning(f"Geographic seeding skipped: {seed_err}")

        # Seed operational reference data for a usable first startup
        try:
            from scripts.seed_full import seed
            seed()
            logger.info("Operational seed complete")
        except Exception as seed_err:
            logger.warning(f"Operational seeding skipped: {seed_err}")
    except Exception as e:
        logger.error(f"Database initialization/bootstrap failed: {e}", exc_info=True)

    yield

    # Shutdown
    logger.info("🛑 Shutting down ETHIOAGRI INTELLIGENCE application")


# ==================== CREATE APPLICATION ====================

def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        FastAPI: Configured application instance
    """
    app = FastAPI(
        title=settings.project_name,
        description="Enterprise Agricultural Demand Forecasting and Business Intelligence System",
        version=settings.project_version,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url=f"{settings.api_v1_str}/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # ==================== MIDDLEWARE ====================
    # Note: Middleware is added in reverse order (last added = first executed)

    # Error handling middleware
    app.add_middleware(ErrorHandlerMiddleware)

    # Request logging middleware
    app.add_middleware(RequestLoggingMiddleware)

    # JWT authentication middleware
    app.add_middleware(JWTAuthMiddleware)

    # Trust host middleware. Starlette's TestClient uses the host "testserver",
    # so allow it outside production to keep the test suite functional.
    allowed_hosts = list(settings.allowed_hosts)
    if not settings.is_production and "testserver" not in allowed_hosts:
        allowed_hosts.append("testserver")
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=allowed_hosts
    )

    # Locale negotiation (Accept-Language -> request.state.locale)
    app.add_middleware(LocaleMiddleware)

    # Prometheus request instrumentation
    app.add_middleware(PrometheusMiddleware)

    # Per-client rate limiting
    app.add_middleware(RateLimitMiddleware)

    # Security response headers
    app.add_middleware(SecurityHeadersMiddleware)

    # CORS middleware (must be added last)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_credentials,
        allow_methods=settings.cors_methods,
        allow_headers=settings.cors_headers,
    )

    # Expose /metrics (no-op if prometheus_client is not installed)
    setup_metrics(app)

    # ==================== EXCEPTION HANDLERS ====================

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """Handle validation errors."""
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "detail": exc.errors(),
                "body": exc.body,
            },
        )

    @app.exception_handler(EthioagriException)
    async def app_exception_handler(request: Request, exc: EthioagriException):
        """Handle application-specific exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.message,
                "error_code": exc.error_code,
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle general exceptions."""
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )

    # ==================== HEALTH CHECK ROUTES ====================

    @app.get("/health", tags=["System"])
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "version": settings.project_version,
            "environment": settings.env,
        }

    @app.get("/", tags=["System"])
    async def root():
        """Root endpoint with application information."""
        return {
            "project": settings.project_name,
            "version": settings.project_version,
            "environment": settings.env,
            "api_docs": "/docs",
            "redoc": "/redoc",
            "api_v1": settings.api_v1_str,
        }

    # ==================== ROUTES ====================

    def _safe_include(module_name: str, attr: str = "router", prefix: str = settings.api_v1_str):
        try:
            mod = __import__(f"app.routers.{module_name}", fromlist=[attr])
            router = getattr(mod, attr)
            app.include_router(router, prefix=prefix)
            logger.info(f"Loaded router: {module_name}")
        except Exception as e:
            logger.warning(f"Skipped router {module_name}: {e}")

    # Core routes first (required for login/dashboard)
    _safe_include("health_routes", prefix="")
    _safe_include("auth_routes")
    _safe_include("dashboard_routes")
    _safe_include("user_routes")
    _safe_include("geographic_routes")
    _safe_include("season_routes")
    _safe_include("product_routes")
    _safe_include("forecast_routes")
    _safe_include("ml_forecast_routes")
    _safe_include("purchasing_routes")
    _safe_include("inventory_routes")
    _safe_include("reporting_routes")
    _safe_include("mobile_api_routes")
    _safe_include("analytics_routes")
    _safe_include("integration_routes")
    _safe_include("i18n_routes")
    _safe_include("websocket_routes", prefix="")

    @app.get(f"{settings.api_v1_str}/status", tags=["System"])
    async def system_status():
        """System status endpoint."""
        return {
            "status": "operational",
            "version": settings.project_version,
            "modules": [
                "authentication",
                "users",
                "geographic",
                "seasons",
                "products",
                "data_import",
                "purchasing",
                "forecasts",
                "ml_forecast",
                "inventory",
                "reports",
                "admin",
                "audit",
            ],
            "features": [
                "Agricultural demand forecasting",
                "ML model selection, backtesting & prediction intervals",
                "Historical data analysis",
                "Geographic intelligence",
                "Business intelligence dashboards",
                "Inventory management",
                "Report generation",
            ],
        }

    logger.info("✅ FastAPI application created and configured")
    return app


# ==================== APPLICATION INSTANCE ====================

app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
