"""Quick import sanity check — run from backend/ directory."""
import sys, traceback

checks = [
    "app.config",
    "app.database.base",
    "app.database.database",
    "app.models",
    "app.services.mobile_api_service",
    "app.services.analytics_service",
    "app.services.integration_service",
    "app.services.reporting_service",
    "app.routers.mobile_api_routes",
    "app.routers.analytics_routes",
    "app.routers.integration_routes",
    "app.routers.websocket_routes",
    "app.routers.dashboard_routes",
    "app.routers.reporting_routes",
    "app.main",
]

failed = []
for mod in checks:
    try:
        __import__(mod)
        print(f"  OK  {mod}")
    except Exception as e:
        print(f"  FAIL {mod}: {e}")
        traceback.print_exc()
        failed.append(mod)

print()
if failed:
    print(f"FAILED ({len(failed)}): {', '.join(failed)}")
    sys.exit(1)
else:
    print("All imports OK")
    sys.exit(0)
