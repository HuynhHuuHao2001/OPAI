"""Security utilities for OPIA application.

This module handles JWT token creation/validation and password hashing.
"""

from datetime import datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

# Password hashing context with bcrypt
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=settings.auth.password_bcrypt_rounds,
)


def hash_password(password: str) -> str:
    """Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        str: Hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Stored hash to verify against

    Returns:
        bool: True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """Create a JWT access token.

    Args:
        data: Dictionary of claims to encode
        expires_delta: Optional custom expiration time

    Returns:
        str: Encoded JWT token
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.auth.access_token_expire_minutes)
    )
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.auth.jwt_secret,
        algorithm=settings.auth.jwt_algorithm,
    )
    return encoded_jwt


def verify_token(token: str) -> dict[str, Any] | None:
    """Verify and decode a JWT access token.

    Args:
        token: JWT token string

    Returns:
        dict | None: Decoded token payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(
            token,
            settings.auth.jwt_secret,
            algorithms=[settings.auth.jwt_algorithm],
        )
        return payload
    except JWTError:
        return None


def create_refresh_token(user_id: str) -> str:
    """Create a JWT refresh token.

    Args:
        user_id: User identifier to encode in token

    Returns:
        str: Encoded JWT refresh token
    """
    data = {
        "sub": user_id,
        "type": "refresh",
        "iat": datetime.utcnow(),
    }
    expire = datetime.utcnow() + timedelta(days=settings.auth.refresh_token_expire_days)
    data.update({"exp": expire})
    encoded_jwt = jwt.encode(
        data,
        settings.auth.jwt_secret,
        algorithm=settings.auth.jwt_algorithm,
    )
    return encoded_jwt


def verify_refresh_token(token: str) -> dict[str, Any] | None:
    """Verify and decode a JWT refresh token.

    Args:
        token: JWT refresh token string

    Returns:
        dict | None: Decoded token payload if valid and is refresh token, None otherwise
    """
    try:
        payload = jwt.decode(
            token,
            settings.auth.jwt_secret,
            algorithms=[settings.auth.jwt_algorithm],
        )
        # Verify this is a refresh token
        if payload.get("type") != "refresh":
            return None
        return payload
    except JWTError:
        return None
