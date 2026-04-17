"""Local/self-hosted embedding provider implementation."""

from typing import Any

from app.providers.base import (
    EmbedProvider,
    EmbeddingResult,
    ProviderRegistry,
    RerankResult,
)


class LocalEmbedProvider(EmbedProvider):
    """Local/self-hosted embedding using sentence-transformers."""

    def __init__(
        self,
        model_path: str = "./models/multilingual-e5-small",
        model_name: str = "multilingual-e5-small",
        device: str = "cpu",
        normalize: bool = True,
    ):
        self.model_path = model_path
        self.model_name = model_name
        self.device = device
        self.normalize = normalize
        self._model = None

    def _load_model(self) -> Any:
        """Lazy load the model."""
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name, device=self.device)
        return self._model

    async def embed(self, text: str, **options: Any) -> EmbeddingResult:
        model = self._load_model()
        embedding = model.encode(
            text,
            normalize_embeddings=self.normalize,
            **options,
        )
        return EmbeddingResult(
            embedding=embedding.tolist(),
            model=self.model_name,
            usage=None,
        )

    async def embed_batch(self, texts: list[str], **options: Any) -> list[EmbeddingResult]:
        model = self._load_model()
        embeddings = model.encode(
            texts,
            normalize_embeddings=self.normalize,
            batch_size=options.get("batch_size", 32),
            **options,
        )
        return [
            EmbeddingResult(embedding=emb.tolist(), model=self.model_name, usage=None)
            for emb in embeddings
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
        raise NotImplementedError(
            "Reranking not supported for local provider. Use Cohere or OpenAI."
        )


ProviderRegistry.register_embed("local", LocalEmbedProvider)