"""
Security Utilities

Password hashing, JWT token generation/validation, and security helpers.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any

import jwt
from passlib.context import CryptContext

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

# ==================== PASSWORD HASHING ====================

# Password hashing context (pbkdf2 default for portable local runs)
pwd_context = CryptContext(
    schemes=["pbkdf2_sha256", "bcrypt"],
    deprecated="auto",
)


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        str: Hashed password

    Raises:
        ValueError: If password is invalid
    """
    if not password:
        raise ValueError("Password cannot be empty")

    if len(password) < settings.password_min_length:
        raise ValueError(f"Password must be at least {settings.password_min_length} characters")

    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to compare against

    Returns:
        bool: True if password matches, False otherwise
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False


def validate_password_requirements(password: str) -> Dict[str, bool]:
    """
    Validate password against configured requirements.

    Args:
        password: Password to validate

    Returns:
        Dict[str, bool]: Dictionary with validation results

    Example:
        {
            "valid": True,
            "has_uppercase": True,
            "has_lowercase": True,
            "has_numbers": True,
            "has_special_chars": True,
            "has_min_length": True,
        }
    """
    validation = {
        "valid": True,
        "has_uppercase": any(c.isupper() for c in password),
        "has_lowercase": any(c.islower() for c in password),
        "has_numbers": any(c.isdigit() for c in password),
        "has_special_chars": any(not c.isalnum() for c in password),
        "has_min_length": len(password) >= settings.password_min_length,
    }

    # Check if password meets all requirements
    if settings.password_require_uppercase and not validation["has_uppercase"]:
        validation["valid"] = False

    if settings.password_require_lowercase and not validation["has_lowercase"]:
        validation["valid"] = False

    if settings.password_require_numbers and not validation["has_numbers"]:
        validation["valid"] = False

    if settings.password_require_special_chars and not validation["has_special_chars"]:
        validation["valid"] = False

    if not validation["has_min_length"]:
        validation["valid"] = False

    return validation


# ==================== JWT TOKENS ====================

def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT access token.

    Args:
        data: Data to encode in the token
        expires_delta: Custom expiration time (defaults to configured value)

    Returns:
        str: Encoded JWT token

    Raises:
        Exception: If token creation fails
    """
    to_encode = data.copy()
    if "sub" in to_encode:
        to_encode["sub"] = str(to_encode["sub"])

    # Set expiration
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    to_encode.update({"exp": expire, "iat": datetime.utcnow()})

    try:
        encoded_jwt = jwt.encode(
            to_encode,
            settings.secret_key,
            algorithm=settings.algorithm,
        )
        return encoded_jwt
    except Exception as e:
        logger.error(f"Token creation error: {e}")
        raise


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT refresh token.

    Args:
        data: Data to encode in the token
        expires_delta: Custom expiration time (defaults to configured value)

    Returns:
        str: Encoded JWT refresh token
    """
    to_encode = data.copy()
    if "sub" in to_encode:
        to_encode["sub"] = str(to_encode["sub"])

    # Set expiration (longer than access token)
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            days=settings.refresh_token_expire_days
        )

    to_encode.update({"exp": expire, "iat": datetime.utcnow(), "type": "refresh"})

    try:
        encoded_jwt = jwt.encode(
            to_encode,
            settings.secret_key,
            algorithm=settings.algorithm,
        )
        return encoded_jwt
    except Exception as e:
        logger.error(f"Refresh token creation error: {e}")
        raise


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate a JWT token.

    Args:
        token: JWT token to decode

    Returns:
        Dict[str, Any]: Decoded token payload

    Raises:
        jwt.InvalidTokenError: If token is invalid or expired
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token expired")
        raise jwt.ExpiredSignatureError("Token has expired")
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid token: {e}")
        raise
    except Exception as e:
        logger.error(f"Token decode error: {e}")
        raise jwt.InvalidTokenError("Invalid token")


def get_user_from_token(token: str) -> Optional[int]:
    """
    Extract user ID from JWT token.

    Args:
        token: JWT token

    Returns:
        Optional[int]: User ID if token is valid, None otherwise
    """
    try:
        payload = decode_token(token)
        user_id: int = payload.get("sub")
        if user_id is None:
            return None
        return user_id
    except Exception as e:
        logger.warning(f"Failed to extract user from token: {e}")
        return None


# ==================== SECURITY HELPERS ====================

def generate_password_reset_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    """
    Generate a password reset token.

    Args:
        user_id: User ID
        expires_delta: Custom expiration time

    Returns:
        str: Password reset token
    """
    if expires_delta is None:
        expires_delta = timedelta(hours=24)  # 24 hour expiration for reset tokens

    return create_access_token(
        data={"sub": user_id, "type": "password_reset"},
        expires_delta=expires_delta,
    )


def verify_password_reset_token(token: str) -> Optional[int]:
    """
    Verify a password reset token and extract user ID.

    Args:
        token: Password reset token

    Returns:
        Optional[int]: User ID if token is valid, None otherwise
    """
    try:
        payload = decode_token(token)
        if payload.get("type") != "password_reset":
            logger.warning("Invalid password reset token type")
            return None
        user_id: int = payload.get("sub")
        return user_id
    except Exception as e:
        logger.warning(f"Password reset token verification failed: {e}")
        return None
