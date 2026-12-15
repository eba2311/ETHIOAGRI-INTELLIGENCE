"""Custom middleware for FastAPI application."""

from app.middleware.auth_middleware import (
    JWTAuthMiddleware,
    RequestLoggingMiddleware,
    ErrorHandlerMiddleware,
)
from app.middleware.auth import AuthContext, verify_token
from app.middleware.locale_middleware import LocaleMiddleware, get_request_locale

__all__ = [
    "JWTAuthMiddleware",
    "RequestLoggingMiddleware",
    "ErrorHandlerMiddleware",
    "AuthContext",
    "verify_token",
    "LocaleMiddleware",
    "get_request_locale",
]
