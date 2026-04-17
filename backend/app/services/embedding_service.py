"""ChromaDB and Embedding integration service."""

from dataclasses import dataclass
from typing import Any

import chromadb
from chromadb.config import Settings

from app.providers.base import EmbeddingResult, ProviderRegistry


@dataclass
class EmbeddedChunk:
    """A chunk with embedding."""
    chunk_id: str
    text: str
    embedding: list[float]
    document_id: str
    metadata: dict


class ChromaService:
    """Service for ChromaDB operations."""

    def __init__(
        self,
        persist_directory: str = "./storage/chromadb",
        collection_name: str = "documents",
    ):
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection_name = collection_name
        self._collection = None

    @property
    def collection(self):
        """Get or create the collection."""
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    async def add_chunk(
        self,
        chunk_id: str,
        text: str,
        embedding: list[float],
        document_id: str,
        metadata: dict | None = None,
    ) -> None:
        """Add an embedded chunk to the collection."""
        self.collection.add(
            ids=[chunk_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[{"document_id": document_id, **(metadata or {})}],
        )

    async def add_chunks(self, chunks: list[EmbeddedChunk]) -> None:
        """Add multiple embedded chunks at once."""
        if not chunks:
            return
        self.collection.add(
            ids=[c.chunk_id for c in chunks],
            embeddings=[c.embedding for c in chunks],
            documents=[c.text for c in chunks],
            metadatas=[{"document_id": c.document_id, **c.metadata} for c in chunks],
        )

    async def query(
        self,
        query_embedding: list[float],
        n_results: int = 10,
        where: dict | None = None,
    ) -> list[dict[str, Any]]:
        """Query the collection for similar chunks."""
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
        )
        return results

    async def delete_by_document_id(self, document_id: str) -> None:
        """Delete all chunks for a document."""
        self.collection.delete(where={"document_id": document_id})

    async def delete_collection(self) -> None:
        """Delete the entire collection."""
        self.client.delete_collection(name=self.collection_name)
        self._collection = None


class EmbeddingService:
    """Service for embedding documents using configured provider."""

    def __init__(self, embed_provider_name: str = "cohere"):
        self.embed_provider_name = embed_provider_name
        self._provider = None

    def _get_provider(self):
        """Get or create the embedding provider."""
        if self._provider is None:
            provider_class = ProviderRegistry.get_embed_provider(self.embed_provider_name)
            if provider_class is None:
                raise ValueError(f"Unknown embed provider: {self.embed_provider_name}")
            from app.config import settings
            if self.embed_provider_name == "cohere":
                from app.providers.cohere_provider import CohereProvider
                self._provider = CohereProvider(
                    api_key=settings.rag.embedding_model.api_key,
                    model=settings.rag.embedding_model.model,
                )
            elif self.embed_provider_name == "openai":
                from app.providers.openai_provider import OpenAIProvider
                self._provider = OpenAIProvider(
                    api_key=settings.rag.generation.api_key,
                    embed_model="text-embedding-3-small",
                    api_base=settings.rag.generation.api_base,
                )
            elif self.embed_provider_name == "local":
                from app.providers.local_embed_provider import LocalEmbedProvider
                self._provider = LocalEmbedProvider(
                    model_path=settings.rag.embedding_model.local_path,
                )
        return self._provider

    async def embed_text(self, text: str) -> EmbeddingResult:
        """Embed a single text."""
        provider = self._get_provider()
        return await provider.embed(text)

    async def embed_batch(self, texts: list[str]) -> list[EmbeddingResult]:
        """Embed multiple texts."""
        provider = self._get_provider()
        return await provider.embed_batch(texts)

    async def embed_chunks(self, chunks: list) -> list[EmbeddedChunk]:
        """Embed multiple chunks and return with embeddings."""
        if not chunks:
            return []
        texts = [c.text for c in chunks]
        results = await self.embed_batch(texts)
        embedded = []
        for chunk, embedding_result in zip(chunks, results):
            embedded.append(EmbeddedChunk(
                chunk_id=f"{chunk.metadata.get('document_id', 'doc')}_{chunk.chunk_index}",
                text=chunk.text,
                embedding=embedding_result.embedding,
                document_id=chunk.metadata.get("document_id", "unknown"),
                metadata=chunk.metadata,
            ))
        return embedded