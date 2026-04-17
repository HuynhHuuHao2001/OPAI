"""Tests for Task 2: Database Models & Connection."""

import sys
from pathlib import Path
from datetime import datetime
from uuid import uuid4

import pytest

# Ensure backend is in path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def test_user_model_fields():
    """Test User model has all required fields."""
    from app.models.user import User

    # Check required columns exist
    assert hasattr(User, "id")
    assert hasattr(User, "email")
    assert hasattr(User, "name")
    assert hasattr(User, "role")
    assert hasattr(User, "organization")
    assert hasattr(User, "password_hash")
    assert hasattr(User, "language_preference")
    assert hasattr(User, "is_active")
    assert hasattr(User, "created_at")
    assert hasattr(User, "last_login")


def test_document_model_fields():
    """Test Document model has all required fields."""
    from app.models.document import Document

    # Check required columns exist
    assert hasattr(Document, "id")
    assert hasattr(Document, "title")
    assert hasattr(Document, "description")
    assert hasattr(Document, "category")
    assert hasattr(Document, "printer_models")
    assert hasattr(Document, "language")
    assert hasattr(Document, "file_type")
    assert hasattr(Document, "file_size")
    assert hasattr(Document, "content_hash")
    assert hasattr(Document, "storage_path")
    assert hasattr(Document, "status")
    assert hasattr(Document, "created_by")
    assert hasattr(Document, "created_at")
    assert hasattr(Document, "updated_at")


def test_conversation_model_fields():
    """Test Conversation model has all required fields."""
    from app.models.conversation import Conversation

    # Check required columns exist
    assert hasattr(Conversation, "id")
    assert hasattr(Conversation, "user_id")
    assert hasattr(Conversation, "session_id")
    assert hasattr(Conversation, "messages")
    assert hasattr(Conversation, "created_at")
    assert hasattr(Conversation, "updated_at")


def test_user_roles_enum():
    """Test User model has correct role values."""
    from app.models.user import User, UserRole

    # Check enum exists
    assert hasattr(User, "role")
    assert UserRole.ADMIN.value == "admin"
    assert UserRole.EDITOR.value == "editor"
    assert UserRole.VIEWER.value == "viewer"
    assert UserRole.GUEST.value == "guest"


def test_document_categories_enum():
    """Test Document model has correct category values."""
    from app.models.document import Document, DocumentCategory

    assert hasattr(Document, "category")
    assert DocumentCategory.TROUBLESHOOTING.value == "troubleshooting"
    assert DocumentCategory.MANUAL.value == "manual"
    assert DocumentCategory.SPEC.value == "spec"
    assert DocumentCategory.GUIDE.value == "guide"


def test_document_status_enum():
    """Test Document model has correct status values."""
    from app.models.document import Document, DocumentStatus

    assert hasattr(Document, "status")
    assert DocumentStatus.ACTIVE.value == "active"
    assert DocumentStatus.DELETED.value == "deleted"
    assert DocumentStatus.PROCESSING.value == "processing"


def test_models_import():
    """Test all models can be imported from models package."""
    from app.models import User, Document, Conversation

    assert User is not None
    assert Document is not None
    assert Conversation is not None


def test_database_module_import():
    """Test database module can be imported."""
    from app.core.database import engine, get_db, Base

    assert engine is not None
    assert get_db is not None
    assert Base is not None
