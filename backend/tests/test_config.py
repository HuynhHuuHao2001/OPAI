"""Tests for Task 1: Project Setup & Configuration."""

import sys
from pathlib import Path

# Ensure backend is in path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_config_import():
    """Test that config module can be imported."""
    from app.config import settings

    assert settings.app.name == "OPIA"
    assert settings.app.version == "1.0.0"


def test_config_structure():
    """Test that all config sections exist."""
    from app.config import settings

    assert hasattr(settings, "app")
    assert hasattr(settings, "database")
    assert hasattr(settings, "chromadb")
    assert hasattr(settings, "storage")
    assert hasattr(settings, "rag")
    assert hasattr(settings, "auth")
    assert hasattr(settings, "i18n")
    assert hasattr(settings, "logging")


def test_main_app_import():
    """Test that main app can be imported."""
    from app.main import app

    assert app is not None
    assert app.title == "OPIA"
