"""RAG Query API and streaming endpoints."""

from typing import AsyncGenerator
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models import User
from app.providers.base import GenerateResult, LLMProvider, ProviderRegistry
from app.services.embedding_service import ChromaService, EmbeddingService
from app.services.retrieval_service import RetrievalService

router = APIRouter(prefix="/rag", tags=["RAG"])


class RAGService:
    """Service for RAG query operations."""

    def __init__(
        self,
        retrieval_service: RetrievalService,
        llm_provider: LLMProvider,
    ):
        self.retrieval_service = retrieval_service
        self.llm_provider = llm_provider

    async def query(
        self,
        query: str,
        conversation_history: list[dict] | None = None,
        use_bm25: bool = True,
        use_vector: bool = True,
    ) -> dict:
        """Execute RAG query with retrieval and generation."""
        chunks = await self.retrieval_service.retrieve(
            query=query,
            use_bm25=use_bm25,
            use_vector=use_vector,
        )
        context = "\n\n".join([c["text"] for c in chunks])
        prompt = self._build_prompt(query, context, conversation_history)
        result = await self.llm_provider.generate(prompt)
        return {
            "answer": result.content,
            "sources": [
                {"chunk_id": c["chunk_id"], "text": c["text"][:200], "score": c.get("fusion_score", 0)}
                for c in chunks
            ],
            "model": result.model,
            "usage": result.usage,
        }

    async def query_stream(
        self,
        query: str,
        conversation_history: list[dict] | None = None,
        use_bm25: bool = True,
        use_vector: bool = True,
    ) -> AsyncGenerator[str, None]:
        """Execute RAG query with streaming response."""
        chunks = await self.retrieval_service.retrieve(
            query=query,
            use_bm25=use_bm25,
            use_vector=use_vector,
        )
        context = "\n\n".join([c["text"] for c in chunks])
        prompt = self._build_prompt(query, context, conversation_history)
        async for chunk in self._stream_generate(prompt):
            yield f"data: {chunk}\n\n"

    def _build_prompt(self, query: str, context: str, history: list[dict] | None) -> str:
        """Build prompt with context and history."""
        system = "You are a helpful assistant for OKI printer technical support. Use the provided context to answer questions accurately."
        history_text = ""
        if history:
            history_text = "\n".join([f"User: {h['user']}\nAssistant: {h['assistant']}" for h in history])
        return f"{system}\n\nContext:\n{context}\n\n{history_text}\n\nUser: {query}\nAssistant:"

    async def _stream_generate(self, prompt: str) -> AsyncGenerator[str, None]:
        """Stream generate response token by token."""
        result = await self.llm_provider.generate(prompt)
        for token in result.content.split():
            yield token


from functools import lru_cache


@lru_cache(maxsize=1)
def get_llm_provider() -> LLMProvider:
    """Get LLM provider based on config (cached per process)."""
    from app.config import settings
    provider_name = settings.rag.generation.provider
    provider_class = ProviderRegistry.get_llm_provider(provider_name)
    if provider_class is None:
        raise ValueError(f"Unknown LLM provider: {provider_name}")
    if provider_name == "openai":
        from app.providers.openai_provider import OpenAIProvider
        return OpenAIProvider(
            api_key=settings.rag.generation.api_key,
            model=settings.rag.generation.model,
            api_base=settings.rag.generation.api_base,
        )
    elif provider_name == "anthropic":
        from app.providers.anthropic_provider import AnthropicProvider
        return AnthropicProvider(
            api_key=settings.rag.generation.api_key,
            model=settings.rag.generation.model,
        )
    return provider_class(api_key=settings.rag.generation.api_key)


@router.get("/providers")
async def list_providers() -> dict:
    """List available LLM and embedding providers."""
    return {
        "llm_providers": ProviderRegistry.list_llm_providers(),
        "embed_providers": ProviderRegistry.list_embed_providers(),
    }


class RAGQueryRequest(BaseModel):
    """Request body for RAG query."""
    query: str
    history: list[dict[str, str]] | None = None
    use_bm25: bool = True
    use_vector: bool = True


@router.post("/query")
async def rag_query(
    request: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Execute RAG query and return answer with sources."""
    chroma = ChromaService()
    embed = EmbeddingService()
    retrieval = RetrievalService(chroma, embed)
    llm = get_llm_provider()
    rag_service = RAGService(retrieval, llm)
    return await rag_service.query(request.query, request.history, request.use_bm25, request.use_vector)


@router.post("/query/stream")
async def rag_query_stream(
    request: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    """Execute RAG query with streaming response."""
    chroma = ChromaService()
    embed = EmbeddingService()
    retrieval = RetrievalService(chroma, embed)
    llm = get_llm_provider()
    rag_service = RAGService(retrieval, llm)
    return StreamingResponse(
        rag_service.query_stream(request.query, request.history, request.use_bm25, request.use_vector),
        media_type="text/event-stream",
    )