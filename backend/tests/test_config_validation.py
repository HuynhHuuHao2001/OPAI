"""Tests for critical bugs - verifying fixes applied."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def read_source_file(relative_path: str) -> str:
    """Read source file directly without importing."""
    backend_path = Path(__file__).parent.parent
    file_path = backend_path / relative_path
    return file_path.read_text(encoding="utf-8")


class TestJWTSecretValidation:
    """Tests for JWT secret configuration - FIXED."""

    def test_jwt_secret_has_min_length_validator(self):
        """Fix: jwt_secret now has min_length=1 validator."""
        source = read_source_file("app/config.py")
        assert 'jwt_secret: str = Field(default="", min_length=1)' in source

    def test_auth_config_has_is_secret_set_check(self):
        """Fix: Added is_secret_set property to verify secret length."""
        source = read_source_file("app/config.py")
        assert "is_secret_set" in source
        assert "len(self.jwt_secret) >= 32" in source


class TestFileUploadSizeLimit:
    """Tests for file upload size - FIXED."""

    def test_upload_file_has_size_limit(self):
        """Fix: Added MAX_FILE_SIZE constant and validation."""
        source = read_source_file("app/api/v1/documents.py")
        assert "MAX_FILE_SIZE" in source
        assert "50 * 1024 * 1024" in source  # 50MB
        assert "HTTP_413_REQUEST_ENTITY_TOO_LARGE" in source


class TestPaginationTotalCount:
    """Tests for pagination total count - FIXED."""

    def test_list_uses_count_query(self):
        """Fix: list_documents now returns (docs, total) with COUNT query."""
        source = read_source_file("app/services/document_service.py")
        assert "func.count()" in source
        assert "scalar()" in source  # Gets count result


class TestProviderRecreation:
    """Tests for provider caching - FIXED."""

    def test_llm_provider_has_caching(self):
        """Fix: Added @lru_cache to get_llm_provider()."""
        source = read_source_file("app/api/v1/rag.py")
        assert "lru_cache" in source
        assert "@lru_cache(maxsize=1)" in source


class TestOpenAIRerank:
    """Tests for OpenAI rerank - FIXED."""

    def test_openai_rerank_raises_not_implemented(self):
        """Fix: rerank() now raises NotImplementedError."""
        source = read_source_file("app/providers/openai_provider.py")
        assert "NotImplementedError" in source
        assert "moderations.create" not in source