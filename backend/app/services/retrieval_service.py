"""Hybrid retrieval service combining BM25 and vector search with RRF fusion."""

from typing import Any

from rank_bm25 import BM25Okapi

from app.services.embedding_service import ChromaService, EmbeddingService


class RetrievalService:
    """Hybrid retrieval combining BM25 + vector search with RRF fusion."""

    def __init__(
        self,
        chroma_service: ChromaService,
        embedding_service: EmbeddingService,
        rrf_k: int = 60,
        top_k: int = 10,
        final_k: int = 5,
    ):
        self.chroma_service = chroma_service
        self.embedding_service = embedding_service
        self.rrf_k = rrf_k
        self.top_k = top_k
        self.final_k = final_k
        self._bm25_index: dict[str, BM25Okapi] = {}
        self._bm25_corpus: dict[str, list[str]] = {}

    async def index_document(self, doc_id: str, chunks: list[dict[str, Any]]) -> None:
        """Index a document's chunks for BM25 retrieval."""
        texts = [c["text"] for c in chunks]
        if texts:
            tokenized = [text.split() for text in texts]
            self._bm25_index[doc_id] = BM25Okapi(tokenized)
            self._bm25_corpus[doc_id] = texts

    async def retrieve(
        self,
        query: str,
        doc_ids: list[str] | None = None,
        use_bm25: bool = True,
        use_vector: bool = True,
    ) -> list[dict[str, Any]]:
        """Hybrid retrieval using BM25 + vector with RRF fusion."""
        all_results: dict[str, dict[str, Any]] = {}
        scores: dict[str, dict[str, float]] = {}

        if use_vector:
            query_embedding = await self.embedding_service.embed_text(query)
            vector_results = await self.chroma_service.query(
                query_embedding=query_embedding.embedding,
                n_results=self.top_k,
            )
            if vector_results and "documents" in vector_results:
                for i, doc in enumerate(vector_results["documents"][0]):
                    chunk_id = vector_results["ids"][0][i]
                    doc_id = vector_results["metadatas"][0][i].get("document_id", "unknown")
                    all_results[chunk_id] = {
                        "chunk_id": chunk_id,
                        "text": doc,
                        "document_id": doc_id,
                        "vector_rank": i + 1,
                    }
                    scores.setdefault(chunk_id, {})["vector"] = 1.0 / (i + 1 + self.rrf_k)

        if use_bm25 and self._bm25_index:
            doc_ids_to_search = doc_ids or list(self._bm25_index.keys())
            bm25_scores: dict[str, float] = {}
            for doc_id in doc_ids_to_search:
                if doc_id not in self._bm25_index:
                    continue
                bm25 = self._bm25_index[doc_id]
                corpus = self._bm25_corpus[doc_id]
                scores_per_doc = bm25.get_scores(query.split())
                top_indices = sorted(range(len(scores_per_doc)),
                                     key=lambda i: scores_per_doc[i],
                                     reverse=True)[:self.top_k]
                for rank, idx in enumerate(top_indices):
                    chunk_id = f"{doc_id}_{idx}"
                    if chunk_id not in all_results:
                        all_results[chunk_id] = {
                            "chunk_id": chunk_id,
                            "text": corpus[idx],
                            "document_id": doc_id,
                        }
                    bm25_scores[chunk_id] = scores_per_doc[idx]
            if bm25_scores:
                max_score = max(bm25_scores.values()) or 1.0
                for chunk_id, score in bm25_scores.items():
                    normalized = score / max_score
                    scores.setdefault(chunk_id, {})["bm25"] = normalized / (scores[chunk_id].get("vector", 0) + 1)

        fused_results = []
        for chunk_id, result in all_results.items():
            chunk_scores = scores.get(chunk_id, {})
            rrf_score = sum(chunk_scores.values())
            result["fusion_score"] = rrf_score
            fused_results.append(result)

        fused_results.sort(key=lambda x: x["fusion_score"], reverse=True)
        return fused_results[:self.final_k]

    async def delete_document_index(self, doc_id: str) -> None:
        """Delete a document's BM25 index."""
        self._bm25_index.pop(doc_id, None)
        self._bm25_corpus.pop(doc_id, None)