"""Tests for Task 4: JWT & Password Security."""

import sys
from pathlib import Path
from datetime import datetime, timedelta

import pytest

# Ensure backend is in path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def test_security_module_import():
    """Test that security module can be imported."""
    from app.core.security import (
        create_access_token,
        verify_token,
        hash_password,
        verify_password,
        create_refresh_token,
        verify_refresh_token,
    )

    assert create_access_token is not None
    assert verify_token is not None
    assert hash_password is not None
    assert verify_password is not None
    assert create_refresh_token is not None
    assert verify_refresh_token is not None


def test_hash_password_returns_string():
    """Test that hash_password returns a String."""
    from app.core.security import hash_password

    password = "test_password_123"
    hashed = hash_password(password)

    assert isinstance(hashed, str)
    assert hashed != password
    assert len(hashed) > 0


def test_hash_password_different_each_time():
    """Test that hashing the same password produces different hashes (salt)."""
    from app.core.security import hash_password

    password = "test_password_123"
    hash1 = hash_password(password)
    hash2 = hash_password(password)

    assert hash1 != hash2  # Different salts


def test_verify_password_correct():
    """Test that verify_password returns True for correct password."""
    from app.core.security import hash_password, verify_password

    password = "test_password_123"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_verify_password_incorrect():
    """Test that verify_password returns False for incorrect password."""
    from app.core.security import hash_password, verify_password

    password = "test_password_123"
    wrong_password = "wrong_password"
    hashed = hash_password(password)

    assert verify_password(wrong_password, hashed) is False


def test_create_access_token_returns_string():
    """Test that create_access_token returns a JWT string."""
    from app.core.security import create_access_token

    data = {"sub": "user123", "role": "admin"}
    token = create_access_token(data)

    assert isinstance(token, str)
    assert len(token) > 0
    assert "." in token  # JWT has 3 parts separated by dots


def test_access_token_contains_claims():
    """Test that access token contains expected claims."""
    from app.core.security import create_access_token, verify_token

    data = {"sub": "user123", "role": "admin"}
    token = create_access_token(data)
    decoded = verify_token(token)

    assert decoded is not None
    assert decoded.get("sub") == "user123"
    assert decoded.get("role") == "admin"
    assert "exp" in decoded  # Expiration


def test_verify_token_invalid():
    """Test that verify_token returns None for invalid token."""
    from app.core.security import verify_token

    invalid_token = "invalid.token.here"
    result = verify_token(invalid_token)

    assert result is None


def test_create_access_token_with_expiry():
    """Test that access token respects custom expiry."""
    from app.core.security import create_access_token, verify_token

    data = {"sub": "user123"}
    expires = timedelta(hours=1)
    token = create_access_token(data, expires_delta=expires)
    decoded = verify_token(token)

    assert decoded is not None
    assert "exp" in decoded


def test_create_refresh_token_returns_string():
    """Test that create_refresh_token returns a JWT string."""
    from app.core.security import create_refresh_token

    token = create_refresh_token("user123")

    assert isinstance(token, str)
    assert "." in token


def test_refresh_token_contains_user_id():
    """Test that refresh token contains user_id claim."""
    from app.core.security import create_refresh_token, verify_refresh_token

    user_id = "user123"
    token = create_refresh_token(user_id)
    decoded = verify_refresh_token(token)

    assert decoded is not None
    assert decoded.get("sub") == user_id
    assert decoded.get("type") == "refresh"


def test_refresh_token_has_longer_expiry():
    """Test that refresh token has longer expiry than access token."""
    from app.core.security import create_access_token, create_refresh_token, verify_token, verify_refresh_token

    data = {"sub": "user123"}
    access_token = create_access_token(data)
    refresh_token = create_refresh_token("user123")

    access_decoded = verify_token(access_token)
    refresh_decoded = verify_refresh_token(refresh_token)

    assert access_decoded is not None
    assert refresh_decoded is not None

    # Refresh token should expire later
    access_exp = access_decoded.get("exp")
    refresh_exp = refresh_decoded.get("exp")

    assert refresh_exp > access_exp
