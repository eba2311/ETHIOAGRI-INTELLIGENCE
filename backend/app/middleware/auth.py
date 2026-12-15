"""
Authentication Dependency

Provides the ``verify_token`` FastAPI dependency used by routers that need the
authenticated principal. It returns an object that supports **both** attribute
access (``current_user.id``) and mapping access (``current_user["user_id"]``)
because different modules in the codebase historically used both styles.
"""

from typing import Any, Dict, List

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.utils.security import decode_token

_bearer_scheme = HTTPBearer(auto_error=False)


class AuthContext(dict):
    """
    Authenticated principal.

    Behaves like a dict (``ctx["user_id"]``) and exposes the same values as
    attributes (``ctx.id``, ``ctx.email``, ``ctx.roles``).
    """

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:  # pragma: no cover - defensive
            raise AttributeError(name) from exc


def _build_context(payload: Dict[str, Any]) -> AuthContext:
    raw_id = payload.get("sub")
    try:
        user_id = int(raw_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
            headers={"WWW-Authenticate": "Bearer"},
        )

    roles: List[str] = payload.get("roles", []) or []
    return AuthContext(
        id=user_id,
        user_id=user_id,
        sub=str(user_id),
        email=payload.get("email"),
        roles=roles,
        token_type=payload.get("type", "access"),
        payload=payload,
    )


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> AuthContext:
    """
    Validate the bearer token and return the authenticated principal.

    Raises HTTP 401 when the token is missing, malformed, or expired.
    """
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        payload = decode_token(token)
    except Exception as exc:  # noqa: BLE001 - normalise all decode failures
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return _build_context(payload)
