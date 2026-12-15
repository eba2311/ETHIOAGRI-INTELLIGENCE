"""
Authentication Middleware

JWT token validation middleware for protecting API routes.
"""

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional

from app.utils.security import decode_token
from app.logging_config import get_logger
from app.middleware.auth import AuthContext, verify_token  # noqa: F401 (re-export)

logger = get_logger(__name__)


def _unauthorized(detail: str) -> JSONResponse:
    """Return an authentication error response from middleware.

    ``HTTPException`` raised inside user middleware bypasses FastAPI's
    exception handlers (they sit *inside* the middleware stack), so middleware
    must return a response directly instead of raising.
    """
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": detail},
        headers={"WWW-Authenticate": "Bearer"},
    )


class JWTAuthMiddleware(BaseHTTPMiddleware):
    """
    JWT Authentication Middleware

    Validates JWT tokens in Authorization header for protected routes.
    """

    # Routes that don't require authentication
    EXEMPT_PATHS = {
        "/",
        "/health",
        "/health/live",
        "/health/ready",
        "/health/details",
        "/metrics",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/api/v1/auth/forgot-password",
        "/api/v1/auth/reset-password",
        "/api/v1/auth/refresh-token",
        "/api/v1/auth/validate-password",
        "/api/v1/auth/health",
        "/api/v1/status",
    }

    async def dispatch(self, request: Request, call_next):
        """
        Process request and validate JWT token.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            Response from next handler
        """
        path = request.url.path
        # Skip authentication for exempt paths
        if (
            path in self.EXEMPT_PATHS
            or path.startswith("/api/v1/auth/")
            or path.startswith("/api/v1/i18n/")
            or path.startswith("/api/v1/dashboard/")
            or path.startswith("/api/v1/mobile/public/")
            or path.startswith("/docs")
            or path.startswith("/redoc")
            or path.startswith("/openapi")
        ):
            return await call_next(request)

        # Skip for OPTIONS requests (CORS preflight)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Get authorization header
        auth_header = request.headers.get("Authorization")

        if not auth_header:
            logger.warning(f"Request without auth header: {request.method} {request.url.path}")
            return _unauthorized("Missing authorization header")

        # Extract token from "Bearer <token>"
        try:
            scheme, token = auth_header.split()
            if scheme.lower() != "bearer":
                logger.warning(f"Invalid auth scheme: {scheme}")
                return _unauthorized("Invalid authorization scheme")
        except ValueError:
            logger.warning(f"Invalid auth header format: {auth_header[:20]}...")
            return _unauthorized("Invalid authorization header format")

        # Validate token
        try:
            payload = decode_token(token)
            user_id = payload.get("sub")

            if not user_id:
                logger.warning("Token validation failed: No user ID in token")
                return _unauthorized("Invalid token")

            # Add user info to request state
            request.state.user_id = user_id
            request.state.user_email = payload.get("email")
            request.state.user_roles = payload.get("roles", [])

            logger.debug(f"Token validated for user: {user_id}")

        except Exception as e:
            logger.warning(f"Token validation error: {e}")
            return _unauthorized("Invalid or expired token")

        # Proceed to next middleware/handler
        response = await call_next(request)
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Request Logging Middleware

    Logs all API requests with method, path, and status code.
    """

    async def dispatch(self, request: Request, call_next):
        """
        Log request and response.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            Response from next handler
        """
        import time

        # Extract request info
        method = request.method
        path = request.url.path
        client_ip = request.client.host if request.client else "unknown"

        # Log request
        logger.info(f"{method} {path} from {client_ip}")

        # Measure response time
        start_time = time.time()

        try:
            response = await call_next(request)
            duration = time.time() - start_time

            # Log response
            logger.info(
                f"{method} {path} - {response.status_code} ({duration:.2f}s)"
            )

            return response

        except Exception as e:
            duration = time.time() - start_time
            logger.error(
                f"{method} {path} - Error ({duration:.2f}s): {str(e)}"
            )
            raise


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """
    Error Handling Middleware

    Handles and formats application exceptions.
    """

    async def dispatch(self, request: Request, call_next):
        """
        Handle errors and format responses.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            Response from next handler or error response
        """
        try:
            response = await call_next(request)
            return response

        except HTTPException:
            # Let HTTPException pass through
            raise

        except Exception as e:
            logger.error(f"Unhandled exception: {e}", exc_info=True)

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error",
            )


class CORSMiddleware(BaseHTTPMiddleware):
    """
    CORS Middleware (redundant with FastAPI CORSMiddleware but useful for reference)
    """

    async def dispatch(self, request: Request, call_next):
        """
        Add CORS headers to response.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            Response with CORS headers
        """
        # Handle preflight requests
        if request.method == "OPTIONS":
            return Response(
                status_code=200,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type, Authorization",
                },
            )

        response = await call_next(request)

        # Add CORS headers to all responses
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"

        return response
