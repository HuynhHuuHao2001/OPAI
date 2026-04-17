"""Tests for Task 5: Auth API Endpoints."""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class TestLoginEndpoint:
    """Tests for POST /api/v1/auth/login."""

    def test_login_request_model(self):
        """Test LoginRequest model validation."""
        from app.api.v1.auth import LoginRequest
        from pydantic import ValidationError

        valid = LoginRequest(email="test@example.com", password="password123")
        assert valid.email == "test@example.com"

        with pytest.raises(ValidationError):
            LoginRequest(email="not-an-email", password="password123")

    def test_auth_response_model(self):
        """Test AuthResponse model."""
        from app.api.v1.auth import AuthResponse

        response = AuthResponse(
            access_token="jwt_token_here",
            refresh_token="refresh_token_here",
        )
        assert response.token_type == "bearer"

    def test_user_response_model(self):
        """Test UserResponse model from attributes."""
        from app.api.v1.auth import UserResponse
        from app.models import UserRole

        data = {
            "id": "user-123",
            "email": "test@example.com",
            "full_name": "Test User",
            "role": UserRole.VIEWER,
            "is_active": True,
        }
        response = UserResponse(**data)
        assert response.id == "user-123"
        assert response.role == UserRole.VIEWER


class TestRegisterEndpoint:
    """Tests for POST /api/v1/auth/register."""

    def test_register_request_model(self):
        """Test RegisterRequest model."""
        from app.api.v1.auth import RegisterRequest
        from app.models import UserRole

        request = RegisterRequest(
            email="new@example.com",
            password="password123",
            full_name="New User",
            role=UserRole.VIEWER,
        )
        assert request.email == "new@example.com"
        assert request.role == UserRole.VIEWER

    def test_register_request_default_role(self):
        """Test RegisterRequest default role is viewer."""
        from app.api.v1.auth import RegisterRequest
        from app.models import UserRole

        request = RegisterRequest(
            email="new@example.com",
            password="password123",
            full_name="New User",
        )
        assert request.role == UserRole.VIEWER


class TestRefreshEndpoint:
    """Tests for POST /api/v1/auth/refresh."""

    def test_refresh_request_model(self):
        """Test RefreshRequest model."""
        from app.api.v1.auth import RefreshRequest

        request = RefreshRequest(refresh_token="some_refresh_token")
        assert request.refresh_token == "some_refresh_token"


class TestAuthService:
    """Tests for AuthService."""

    def test_auth_service_import(self):
        """Test that AuthService can be imported."""
        from app.services.auth_service import AuthService
        assert AuthService is not None

    def test_auth_service_init(self):
        """Test AuthService initialization."""
        from app.services.auth_service import AuthService

        mock_db = MagicMock()
        service = AuthService(mock_db)
        assert service.db == mock_db

    def test_create_tokens_returns_dict(self):
        """Test create_tokens returns expected structure."""
        from app.services.auth_service import AuthService
        from unittest.mock import MagicMock

        mock_db = MagicMock()
        service = AuthService(mock_db)

        mock_user = MagicMock()
        mock_user.id = "user-123"
        mock_user.role.value = "viewer"

        tokens = service.create_tokens(mock_user)

        assert "access_token" in tokens
        assert "refresh_token" in tokens
        assert "token_type" in tokens
        assert tokens["token_type"] == "bearer"
        assert isinstance(tokens["access_token"], str)
        assert isinstance(tokens["refresh_token"], str)

    def test_verify_refresh_valid_token(self):
        """Test verify_refresh with valid token."""
        from app.services.auth_service import AuthService
        from unittest.mock import MagicMock
        from app.core.security import create_refresh_token

        mock_db = MagicMock()
        service = AuthService(mock_db)

        user_id = "user-123"
        token = create_refresh_token(user_id)

        result = service.verify_refresh(token)
        assert result == user_id

    def test_verify_refresh_invalid_token(self):
        """Test verify_refresh with invalid token."""
        from app.services.auth_service import AuthService
        from app.core.exceptions import AuthenticationError
        from unittest.mock import MagicMock

        mock_db = MagicMock()
        service = AuthService(mock_db)

        with pytest.raises(AuthenticationError):
            service.verify_refresh("invalid_token")


class TestAuthEndpoints:
    """Integration tests for auth endpoints."""

    def test_login_response_format(self):
        """Test login response has correct format."""
        from app.api.v1.auth import AuthResponse

        response = AuthResponse(
            access_token="eyJ...",
            refresh_token="eyJ...",
        )
        assert hasattr(response, "access_token")
        assert hasattr(response, "refresh_token")
        assert hasattr(response, "token_type")

    def test_user_response_format(self):
        """Test user response has correct format."""
        from app.api.v1.auth import UserResponse
        from app.models import UserRole

        response = UserResponse(
            id="123",
            email="test@example.com",
            full_name="Test",
            role=UserRole.ADMIN,
            is_active=True,
        )
        data = response.model_dump()
        assert "id" in data
        assert "email" in data
        assert "full_name" in data
        assert "role" in data
        assert "is_active" in data