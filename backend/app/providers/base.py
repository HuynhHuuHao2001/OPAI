"""Abstract base classes for LLM and Embedding providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class EmbeddingResult:
    """Result from embedding generation."""
    embedding: list[float]
    model: str
    usage: dict[str, int] | None = None


@dataclass
class GenerateResult:
    """Result from text generation."""
    content: str
    model: str
    usage: dict[str, int] | None = None
    finish_reason: str | None = None


@dataclass
class RerankResult:
    """Result from reranking."""
    results: list[dict[str, Any]]
    model: str


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        **options: Any,
    ) -> GenerateResult:
        """Generate text from prompt."""
        pass

    @abstractmethod
    async def embed(self, text: str, **options: Any) -> EmbeddingResult:
        """Generate embedding for text."""
        pass


class EmbedProvider(ABC):
    """Abstract base class for Embedding providers."""

    @abstractmethod
    async def embed(self, text: str, **options: Any) -> EmbeddingResult:
        """Generate embedding for text."""
        pass

    @abstractmethod
    async def embed_batch(self, texts: list[str], **options: Any) -> list[EmbeddingResult]:
        """Generate embeddings for multiple texts."""
        pass

    @abstractmethod
    async def rerank(
        self,
        query: str,
        documents: list[str],
        *,
        model: str | None = None,
        top_n: int | None = None,
        **options: Any,
    ) -> RerankResult:
        """Rerank documents by relevance to query."""
        pass


class ProviderRegistry:
    """Registry for LLM and Embedding providers."""

    _llm_providers: dict[str, type[LLMProvider]] = {}
    _embed_providers: dict[str, type[EmbedProvider]] = {}

    @classmethod
    def register_llm(cls, name: str, provider_class: type[LLMProvider]) -> None:
        cls._llm_providers[name] = provider_class

    @classmethod
    def register_embed(cls, name: str, provider_class: type[EmbedProvider]) -> None:
        cls._embed_providers[name] = provider_class

    @classmethod
    def get_llm_provider(cls, name: str) -> type[LLMProvider] | None:
        return cls._llm_providers.get(name)

    @classmethod
    def get_embed_provider(cls, name: str) -> type[EmbedProvider] | None:
        return cls._embed_providers.get(name)

    @classmethod
    def list_llm_providers(cls) -> list[str]:
        return list(cls._llm_providers.keys())

    @classmethod
    def list_embed_providers(cls) -> list[str]:
        return list(cls._embed_providers.keys())