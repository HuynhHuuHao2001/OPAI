"""Document service for business logic."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import func

from app.core.exceptions import NotFoundError, ValidationError
from app.models import Document, DocumentCategory, DocumentStatus, UserRole
from app.providers.storage import LocalStorageProvider, StorageProvider


class DocumentService:
    """Service for document operations."""

    def __init__(self, db: AsyncSession, storage: StorageProvider | None = None):
        self.db = db
        self.storage = storage or LocalStorageProvider()

    async def create_document(
        self,
        title: str,
        file_content: bytes,
        file_type: str,
        file_size: int,
        *,
        description: str | None = None,
        category: DocumentCategory = DocumentCategory.MANUAL,
        printer_models: list[str] | None = None,
        language: str = "en",
        content_hash: str | None = None,
        created_by: str | None = None,
    ) -> Document:
        """Create a new document with file upload."""
        storage_path = f"documents/{created_by or 'system'}/{file_content[:16].hex()}_{title[:50]}"
        result = await self.storage.upload(
            content=file_content,
            path=storage_path,
            content_type=file_type,
        )
        doc = Document(
            title=title,
            description=description,
            category=category,
            printer_models=printer_models,
            language=language,
            file_type=file_type,
            file_size=file_size,
            content_hash=content_hash,
            storage_path=result.path,
            status=DocumentStatus.ACTIVE,
            created_by=created_by,
        )
        self.db.add(doc)
        await self.db.flush()
        await self.db.refresh(doc)
        return doc

    async def get_document(self, doc_id: str) -> Document:
        """Get document by ID."""
        result = await self.db.execute(
            select(Document).where(Document.id == doc_id)
        )
        doc = result.scalar_one_or_none()
        if doc is None or doc.status == DocumentStatus.DELETED:
            raise NotFoundError(detail="Document not found")
        return doc

    async def list_documents(
        self,
        category: DocumentCategory | None = None,
        language: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[Document], int]:
        """List documents with optional filters. Returns (documents, total_count)."""
        base_query = select(Document).where(Document.status != DocumentStatus.DELETED)
        if category:
            base_query = base_query.where(Document.category == category)
        if language:
            base_query = base_query.where(Document.language == language)

        # Get total count
        count_query = select(func.count()).select_from(base_query.subquery())
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        # Get paginated results
        query = base_query.offset(skip).limit(limit).order_by(Document.created_at.desc())
        result = await self.db.execute(query)
        docs = list(result.scalars().all())
        return docs, total

    async def update_document(
        self,
        doc_id: str,
        title: str | None = None,
        description: str | None = None,
        category: DocumentCategory | None = None,
        printer_models: list[str] | None = None,
        language: str | None = None,
    ) -> Document:
        """Update document metadata."""
        doc = await self.get_document(doc_id)
        if title is not None:
            doc.title = title
        if description is not None:
            doc.description = description
        if category is not None:
            doc.category = category
        if printer_models is not None:
            doc.printer_models = printer_models
        if language is not None:
            doc.language = language
        await self.db.flush()
        await self.db.refresh(doc)
        return doc

    async def delete_document(self, doc_id: str, hard: bool = False) -> None:
        """Delete document (soft delete by default)."""
        doc = await self.get_document(doc_id)
        if hard:
            if doc.storage_path:
                await self.storage.delete(doc.storage_path)
            await self.db.delete(doc)
        else:
            doc.status = DocumentStatus.DELETED
        await self.db.flush()

    async def download_document(self, doc_id: str) -> tuple[bytes, str]:
        """Download document file content."""
        doc = await self.get_document(doc_id)
        if not doc.storage_path:
            raise NotFoundError(detail="File not found in storage")
        content = await self.storage.download(doc.storage_path)
        return content, doc.file_type