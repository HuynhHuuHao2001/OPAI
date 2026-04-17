"""Storage provider interface and implementations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class StorageResult:
    """Result from storage operation."""
    path: str
    size: int
    content_type: str | None = None


class StorageProvider(ABC):
    """Abstract base class for storage providers."""

    @abstractmethod
    async def upload(
        self,
        content: bytes,
        path: str,
        content_type: str | None = None,
    ) -> StorageResult:
        """Upload file content to storage."""
        pass

    @abstractmethod
    async def download(self, path: str) -> bytes:
        """Download file content from storage."""
        pass

    @abstractmethod
    async def delete(self, path: str) -> None:
        """Delete file from storage."""
        pass

    @abstractmethod
    async def exists(self, path: str) -> bool:
        """Check if file exists in storage."""
        pass

    @abstractmethod
    async def list(self, prefix: str = "") -> list[str]:
        """List files in storage with optional prefix."""
        pass


class LocalStorageProvider(StorageProvider):
    """Local filesystem storage implementation."""

    def __init__(self, base_path: str = "./storage/documents"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, path: str) -> Path:
        clean_path = path.lstrip("/")
        return self.base_path / clean_path

    async def upload(
        self,
        content: bytes,
        path: str,
        content_type: str | None = None,
    ) -> StorageResult:
        full_path = self._resolve_path(path)
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(content)
        return StorageResult(
            path=path,
            size=len(content),
            content_type=content_type,
        )

    async def download(self, path: str) -> bytes:
        full_path = self._resolve_path(path)
        if not full_path.exists():
            from app.core.exceptions import NotFoundError
            raise NotFoundError(detail=f"File not found: {path}")
        return full_path.read_bytes()

    async def delete(self, path: str) -> None:
        full_path = self._resolve_path(path)
        if full_path.exists():
            full_path.unlink()

    async def exists(self, path: str) -> bool:
        return self._resolve_path(path).exists()

    async def list(self, prefix: str = "") -> list[str]:
        prefix_path = self._resolve_path(prefix)
        if not prefix_path.exists():
            return []
        if prefix_path.is_file():
            return [str(prefix_path.relative_to(self.base_path))]
        return [
            str(p.relative_to(self.base_path))
            for p in prefix_path.rglob("*")
            if p.is_file()
        ]