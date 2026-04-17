"""OpenAI provider implementation."""

from typing import Any

from app.providers.base import (
    EmbedProvider,
    EmbeddingResult,
    GenerateResult,
    LLMProvider,
    ProviderRegistry,
    RerankResult,
)


class OpenAIProvider(LLMProvider, EmbedProvider):
    """OpenAI implementation using OpenAI SDK."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        embed_model: str = "text-embedding-3-small",
        api_base: str | None = None,
        embedding_dim: int = 1536,
    ):
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(api_key=api_key, base_url=api_base)
        self.model = model
        self.embed_model = embed_model
        self.embedding_dim = embedding_dim

    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        **options: Any,
    ) -> GenerateResult:
        response = await self.client.chat.completions.create(
            model=model or self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            **options,
        )
        return GenerateResult(
            content=response.choices[0].message.content or "",
            model=response.model,
            usage={
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
            finish_reason=response.choices[0].finish_reason,
        )

    async def embed(self, text: str, **options: Any) -> EmbeddingResult:
        response = await self.client.embeddings.create(
            model=self.embed_model,
            input=text,
            **options,
        )
        return EmbeddingResult(
            embedding=response.data[0].embedding,
            model=self.embed_model,
            usage={
                "prompt_tokens": response.usage.prompt_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        )

    async def embed_batch(self, texts: list[str], **options: Any) -> list[EmbeddingResult]:
        response = await self.client.embeddings.create(
            model=self.embed_model,
            input=texts,
            **options,
        )
        return [
            EmbeddingResult(
                embedding=data.embedding,
                model=self.embed_model,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
            )
            for data in response.data
        ]

    async def rerank(
        self,
        query: str,
        documents: list[str],
        *,
        model: str = "rerank-3",
        top_n: int | None = None,
        **options: Any,
    ) -> RerankResult:
        raise NotImplementedError(
            "OpenAI rerank requires the /rerank endpoint. "
            "Use Cohere provider for reranking instead."
        )


ProviderRegistry.register_llm("openai", OpenAIProvider)
ProviderRegistry.register_embed("openai", OpenAIProvider)