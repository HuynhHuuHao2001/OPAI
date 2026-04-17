"""Tests for Task 3: Dependencies Injection & Core Exceptions."""

import sys
from pathlib import Path

import pytest

# Ensure backend is in path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def test_exceptions_import():
    """Test that all custom exceptions can be imported."""
    from app.core.exceptions import (
        OPIAException,
        AuthenticationError,
        AuthorizationError,
        NotFoundError,
        ValidationError,
    )

    assert OPIAException is not None
    assert AuthenticationError is not None
    assert AuthorizationError is not None
    assert NotFoundError is not None
    assert ValidationError is not None


def test_exceptions_inherit_from_base():
    """Test that custom exceptions inherit from OPIAException."""
    from app.core.exceptions import (
        OPIAException,
        AuthenticationError,
        AuthorizationError,
        NotFoundError,
        ValidationError,
    )

    assert issubclass(AuthenticationError, OPIAException)
    assert issubclass(AuthorizationError, OPIAException)
    assert issubclass(NotFoundError, OPIAException)
    assert issubclass(ValidationError, OPIAException)


def test_exceptions_have_status_code():
    """Test that exceptions have correct HTTP status codes."""
    from app.core.exceptions import (
        AuthenticationError,
        AuthorizationError,
        NotFoundError,
        ValidationError,
    )

    assert AuthenticationError.status_code == 401
    assert AuthorizationError.status_code == 403
    assert NotFoundError.status_code == 404
    assert ValidationError.status_code == 422


def test_dependencies_import():
    """Test that dependencies module can be imported."""
    from app.dependencies import get_db, get_current_user

    assert get_db is not None
    assert get_current_user is not None


def test_dependencies_are_callable():
    """Test that dependency functions are callable."""
    from app.dependencies import get_db, get_current_user

    assert callable(get_db)
    assert callable(get_current_user)
