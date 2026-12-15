"""
Locale Negotiation Middleware — Phase 15

Resolves the request locale from (in priority order):
  1. ``?lang=xx`` query parameter
  2. ``X-Language`` header
  3. ``Accept-Language`` header
  4. default locale (English)

The resolved locale and text direction are exposed on ``request.state`` and
echoed back in the response headers so clients/caches can key on them.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request

from app.services.i18n_service import DEFAULT_LOCALE, resolve_locale


class LocaleMiddleware(BaseHTTPMiddleware):
    """Attach ``request.state.locale`` and ``request.state.direction``."""

    async def dispatch(self, request: Request, call_next):
        explicit = request.query_params.get("lang") or request.headers.get("X-Language")
        header = request.headers.get("Accept-Language")

        if explicit:
            locale = resolve_locale(explicit)
        else:
            locale = resolve_locale(header)

        request.state.locale = locale
        request.state.direction = "rtl" if locale == "ar" else "ltr"

        response = await call_next(request)
        response.headers["Content-Language"] = locale
        response.headers["Vary"] = _append_vary(
            response.headers.get("Vary"), "Accept-Language"
        )
        return response


def _append_vary(existing, value: str) -> str:
    if not existing:
        return value
    parts = {p.strip().lower() for p in existing.split(",")}
    if value.lower() in parts:
        return existing
    return f"{existing}, {value}"


def get_request_locale(request: Request) -> str:
    """Dependency helper to read the resolved locale from a request."""
    return getattr(request.state, "locale", DEFAULT_LOCALE)
