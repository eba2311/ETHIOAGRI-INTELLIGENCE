"""
Exception handling for ETHIOAGRI INTELLIGENCE.

Defines custom exception classes for various error scenarios.
"""

from fastapi import status


class EthioagriException(Exception):
    """Base exception for all ETHIOAGRI exceptions."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "UNKNOWN_ERROR",
    ):
        """
        Initialize exception.

        Args:
            message: Error message
            status_code: HTTP status code
            error_code: Application-specific error code
        """
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


class AuthenticationError(EthioagriException):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="AUTH_ERROR",
        )


class AuthorizationError(EthioagriException):
    """Raised when user lacks required permissions."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="AUTHZ_ERROR",
        )


class ResourceNotFoundError(EthioagriException):
    """Raised when requested resource is not found."""

    def __init__(self, resource: str, identifier: str = ""):
        message = f"{resource} not found"
        if identifier:
            message += f": {identifier}"
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="NOT_FOUND",
        )


class ValidationError(EthioagriException):
    """Raised when validation fails."""

    def __init__(self, message: str, field: str = ""):
        if field:
            message = f"{field}: {message}"
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
        )


class DuplicateRecordError(EthioagriException):
    """Raised when attempting to create duplicate record."""

    def __init__(self, resource: str, identifier: str = ""):
        message = f"{resource} already exists"
        if identifier:
            message += f": {identifier}"
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="DUPLICATE_RECORD",
        )


class DataIntegrityError(EthioagriException):
    """Raised when data integrity is violated."""

    def __init__(self, message: str = "Data integrity error"):
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="DATA_INTEGRITY",
        )


class OperationNotAllowedError(EthioagriException):
    """Raised when operation is not allowed."""

    def __init__(self, message: str = "Operation not allowed"):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="OPERATION_NOT_ALLOWED",
        )


class ExternalServiceError(EthioagriException):
    """Raised when external service call fails."""

    def __init__(self, service: str, message: str = ""):
        full_message = f"External service error: {service}"
        if message:
            full_message += f" - {message}"
        super().__init__(
            message=full_message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            error_code="EXTERNAL_SERVICE_ERROR",
        )


class DatabaseError(EthioagriException):
    """Raised when database operation fails."""

    def __init__(self, message: str = "Database operation failed"):
        super().__init__(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="DATABASE_ERROR",
        )


class ConfigurationError(EthioagriException):
    """Raised when configuration is invalid."""

    def __init__(self, message: str = "Configuration error"):
        super().__init__(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="CONFIG_ERROR",
        )


class RateLimitExceededError(EthioagriException):
    """Raised when rate limit is exceeded."""

    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            error_code="RATE_LIMIT_EXCEEDED",
        )
