"""Cohere provider implementation for embeddings and reranking."""

from typing import Any

from app.providers.base import (
    EmbedProvider,
    EmbeddingResult,
    ProviderRegistry,
    RerankResult,
)


class CohereProvider(EmbedProvider):
    """Cohere implementation for embeddings and reranking."""

    def __init__(
        self,
        api_key: str,
        model: str = "embed-multilingual-v3",
        rerank_model: str = "rerank-3",
    ):
        from cohere import AsyncCohere
        self.client = AsyncCohere(api_key=api_key)
        self.model = model
        self.rerank_model = rerank_model

    async def embed(self, text: str, **options: Any) -> EmbeddingResult:
        response = await self.client.embed(
            texts=[text],
            model=self.model,
            input_type="search_query",
            **options,
        )
        return EmbeddingResult(
            embedding=response.embeddings[0],
            model=self.model,
            usage={"tokens": None},
        )

    async def embed_batch(self, texts: list[str], **options: Any) -> list[EmbeddingResult]:
        response = await self.client.embed(
            texts=texts,
            model=self.model,
            input_type="search_document",
            **options,
        )
        return [
            EmbeddingResult(embedding=emb, model=self.model, usage={"tokens": None})
            for emb in response.embeddings
        ]

    async def rerank(
        self,
        query: str,
        documents: list[str],
        *,
        model: str | None = None,
        top_n: int | None = None,
        **options: Any,
    ) -> RerankResult:
        response = await self.client.rerank(
            query=query,
            documents=documents,
            model=model or self.rerank_model,
            top_n=top_n,
            **options,
        )
        return RerankResult(
            results=[
                {"index": r.index, "document": r.document, "relevance_score": r.relevance_score}
                for r in response.results
            ],
            model=model or self.rerank_model,
        )


ProviderRegistry.register_embed("cohere", CohereProvider)