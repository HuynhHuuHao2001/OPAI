"""Document ingestion service - ties parsing, chunking, embedding, and storage together."""

from app.providers.storage import StorageProvider
from app.services.document_service import DocumentService
from app.services.embedding_service import ChromaService, EmbeddingService
from app.services.parsing_service import ChunkingService, ParserFactory


class IngestionService:
    """Service for ingesting documents into the RAG pipeline."""

    def __init__(
        self,
        document_service: DocumentService,
        chroma_service: ChromaService,
        embedding_service: EmbeddingService,
        chunking_service: ChunkingService | None = None,
    ):
        self.document_service = document_service
        self.chroma_service = chroma_service
        self.embedding_service = embedding_service
        self.chunking_service = chunking_service or ChunkingService()

    async def ingest_document(
        self,
        doc_id: str,
        file_content: bytes,
        content_type: str | None,
        filename: str,
    ) -> dict:
        """Ingest a document: parse -> chunk -> embed -> store in ChromaDB."""
        # 1. Parse document
        parser = ParserFactory.get_parser(content_type, filename)
        parsed = await parser.parse(file_content, filename)

        # 2. Chunk document
        chunks = await self.chunking_service.chunk_document(parsed)

        # 3. Add document_id to chunk metadata
        for chunk in chunks:
            chunk.metadata["document_id"] = doc_id

        # 4. Embed chunks
        embedded_chunks = await self.embedding_service.embed_chunks(chunks)

        # 5. Store in ChromaDB
        await self.chroma_service.add_chunks(embedded_chunks)

        return {
            "document_id": doc_id,
            "chunks_created": len(embedded_chunks),
            "status": "ingested",
        }

    async def reingest_document(
        self,
        doc_id: str,
        file_content: bytes,
        content_type: str | None,
        filename: str,
    ) -> dict:
        """Re-ingest a document (delete old chunks first)."""
        await self.chroma_service.delete_by_document_id(doc_id)
        return await self.ingest_document(doc_id, file_content, content_type, filename)

    async def delete_document(self, doc_id: str) -> None:
        """Delete document from ChromaDB."""
        await self.chroma_service.delete_by_document_id(doc_id)