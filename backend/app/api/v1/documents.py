"""Document API endpoints."""

from typing import Annotated
from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db, require_role
from app.models import User, UserRole
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def get_document_service(db: AsyncSession = Depends(get_db)) -> DocumentService:
    return DocumentService(db)


@router.post("/", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile,
    title: str = Form(...),
    description: str | None = Form(None),
    category: str = Form("manual"),
    language: str = Form("en"),
    printer_models: str | None = Form(None),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.EDITOR)),
    service: DocumentService = Depends(get_document_service),
) -> dict:
    """Upload a new document (admin/editor only)."""
    # Check file size before reading
    file.file.seek(0, 2)  # Seek to end
    size = file.file.tell()
    file.file.seek(0)  # Reset to start
    if size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    content = await file.read()
    printer_models_list = (
        [m.strip() for m in printer_models.split(",") if m.strip()]
        if printer_models
        else None
    )
    doc = await service.create_document(
        title=title,
        file_content=content,
        file_type=file.content_type or "application/octet-stream",
        file_size=len(content),
        description=description,
        category=category,
        printer_models=printer_models_list,
        language=language,
        created_by=current_user.id,
    )
    return {"id": doc.id, "title": doc.title, "status": "uploaded"}


@router.get("/")
async def list_documents(
    category: str | None = Query(None),
    language: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> dict:
    """List documents with optional filters."""
    from app.models import DocumentCategory
    cat_enum = DocumentCategory(category) if category else None
    docs, total = await service.list_documents(
        category=cat_enum,
        language=language,
        skip=skip,
        limit=limit,
    )
    return {
        "items": [
            {
                "id": d.id,
                "title": d.title,
                "description": d.description,
                "category": d.category.value,
                "language": d.language,
                "file_type": d.file_type,
                "file_size": d.file_size,
                "status": d.status.value,
                "created_at": d.created_at.isoformat(),
            }
            for d in docs
        ],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/{doc_id}")
async def get_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> dict:
    """Get document details."""
    doc = await service.get_document(doc_id)
    return {
        "id": doc.id,
        "title": doc.title,
        "description": doc.description,
        "category": doc.category.value,
        "printer_models": doc.printer_models,
        "language": doc.language,
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "content_hash": doc.content_hash,
        "status": doc.status.value,
        "created_by": doc.created_by,
        "created_at": doc.created_at.isoformat(),
        "updated_at": doc.updated_at.isoformat(),
    }


@router.patch("/{doc_id}")
async def update_document(
    doc_id: str,
    title: str | None = Form(None),
    description: str | None = Form(None),
    category: str | None = Form(None),
    language: str | None = Form(None),
    printer_models: str | None = Form(None),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.EDITOR)),
    service: DocumentService = Depends(get_document_service),
) -> dict:
    """Update document metadata (admin/editor only)."""
    from app.models import DocumentCategory
    cat_enum = DocumentCategory(category) if category else None
    printer_list = (
        [m.strip() for m in printer_models.split(",") if m.strip()]
        if printer_models
        else None
    )
    doc = await service.update_document(
        doc_id=doc_id,
        title=title,
        description=description,
        category=cat_enum,
        language=language,
        printer_models=printer_list,
    )
    return {"id": doc.id, "title": doc.title, "status": "updated"}


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: str,
    hard: bool = Query(False),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    service: DocumentService = Depends(get_document_service),
) -> dict:
    """Delete document (admin only, hard delete optional)."""
    await service.delete_document(doc_id, hard=hard)
    return {"id": doc_id, "status": "deleted"}


@router.get("/{doc_id}/download")
async def download_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> Response:
    """Download document file."""
    content, file_type = await service.download_document(doc_id)
    return Response(
        content=content,
        media_type=file_type,
        headers={"Content-Disposition": f"attachment; filename={doc_id}"},
    )