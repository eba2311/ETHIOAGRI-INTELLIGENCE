"""API routers for the FastAPI application.

Router modules are imported lazily via ``__getattr__`` so that one broken
optional module cannot prevent the rest of the application from starting
(``main._safe_include`` intentionally isolates router failures).
"""

import importlib
from typing import Dict

_ROUTER_MODULES: Dict[str, str] = {
    "auth_router": "auth_routes",
    "user_router": "user_routes",
    "geographic_router": "geographic_routes",
    "season_router": "season_routes",
    "product_router": "product_routes",
    "forecast_router": "forecast_routes",
    "purchasing_router": "purchasing_routes",
    "inventory_router": "inventory_routes",
    "reporting_router": "reporting_routes",
    "dashboard_router": "dashboard_routes",
    "mobile_api_router": "mobile_api_routes",
    "analytics_router": "analytics_routes",
    "integration_router": "integration_routes",
    "i18n_router": "i18n_routes",
    "health_router": "health_routes",
    "websocket_router": "websocket_routes",
}

__all__ = list(_ROUTER_MODULES)


def __getattr__(name: str):
    module_name = _ROUTER_MODULES.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = importlib.import_module(f"app.routers.{module_name}")
    value = getattr(module, "router")
    globals()[name] = value
    return value
