"""Hybrid retrieval: dense semantic search + lexical search + RRF + reranking."""

import logging
import re
import os
from abc import ABC, abstractmethod
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .embeddings import BaseEmbedder
from .schemas import Chunk
from .schemas import RetrievalMetrics
from .vectorstore import BaseVectorStore

LOGGER = logging.getLogger(__name__)
_TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)

# MMR (Maximal Marginal Relevance) configuration
USE_MMR = os.getenv("USE_MMR", "false").lower() == "true"
MMR_LAMBDA = float(os.getenv("MMR_LAMBDA", "0.5"))  # Trade-off: 1.0 = relevance only, 0.0 = diversity only
MMR_CANDIDATES = int(os.getenv("MMR_CANDIDATES", "20"))  # Number of candidates to retrieve before MMR


class BaseReranker(ABC):
    @abstractmethod
    def rerank(self, query: str, chunks: Sequence[Chunk]) -> List[Tuple[Chunk, float]]:
        raise NotImplementedError


class BGEReranker(BaseReranker):
    """Cross-encoder reranker. Production code never substitutes a mock."""

    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3"):
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(model_name, max_length=512)

    def rerank(self, query: str, chunks: Sequence[Chunk]) -> List[Tuple[Chunk, float]]:
        if not chunks:
            return []
        scores = self.model.predict([(query, chunk.text) for chunk in chunks], show_progress_bar=False)
        return sorted(zip(chunks, (float(score) for score in scores)), key=lambda item: item[1], reverse=True)


class Retriever:
    """Fuses dense and lexical rankings with Reciprocal Rank Fusion (RRF)."""

    def __init__(self, embedder: BaseEmbedder, vectorstore: BaseVectorStore,
                 reranker: Optional[BaseReranker] = None, rrf_k: int = 60):
        self.embedder = embedder
        self.vectorstore = vectorstore
        self.reranker = reranker
        self.rrf_k = rrf_k

    @staticmethod
    def _tokens(text: str) -> Counter:
        return Counter(token.lower() for token in _TOKEN_RE.findall(text))

    def _lexical_search(self, query: str, top_k: int, filters: Optional[Dict[str, Any]]) -> List[Tuple[Chunk, float]]:
        query_terms = self._tokens(query)
        if not query_terms:
            return []
        scored = []
        for chunk in self.vectorstore.iter_chunks(filters):
            terms = self._tokens(chunk.text)
            overlap = sum(min(count, terms[term]) for term, count in query_terms.items())
            if overlap:
                scored.append((chunk, overlap / max(1, sum(query_terms.values()))))
        return sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]

    @staticmethod
    def metrics(results: Sequence[Tuple[Chunk, float]], top_k: int, similarity_threshold: float) -> RetrievalMetrics:
        scores = [score for _, score in results]
        estimated_precision = (sum(score >= similarity_threshold for score in scores) / len(scores)) if scores else 0.0
        return RetrievalMetrics(
            top_k=top_k, retrieved_count=len(scores),
            average_similarity=sum(scores) / len(scores) if scores else 0.0,
            max_similarity=max(scores, default=0.0), min_similarity=min(scores, default=0.0),
            precision_at_k=estimated_precision,
        )

    def retrieve(self, query: str, top_k: int = 5, filters: Optional[Dict[str, Any]] = None,
                 min_score: float = 0.0, similarity_threshold: Optional[float] = None) -> List[Tuple[Chunk, float]]:
        if not query or not query.strip():
            return []
        
        # Use MMR if enabled
        if USE_MMR:
            candidate_k = MMR_CANDIDATES
            query_vector = self.embedder.embed([query])[0]
            dense = self.vectorstore.search(
                query_vector, 
                top_k=top_k, 
                filters=filters,
                use_mmr=True,
                mmr_lambda=MMR_LAMBDA,
                mmr_candidates=candidate_k
            )
            # For MMR, we skip lexical search and reranking to maintain MMR diversity
            threshold = min_score if similarity_threshold is None else similarity_threshold
            results = [(chunk, score) for chunk, score in dense if score >= threshold]
            LOGGER.info("MMR retrieval: candidates=%d, results=%d", len(dense), len(results))
            return sorted(results, key=lambda item: item[1], reverse=True)[:top_k]
        
        # Standard hybrid retrieval with RRF
        candidate_k = max(top_k * 3, 10)
        dense = self.vectorstore.search(self.embedder.embed([query])[0], top_k=candidate_k, filters=filters)
        lexical = self._lexical_search(query, candidate_k, filters)
        fused: Dict[str, Tuple[Chunk, float]] = {}
        # Dense scores are the actual cosine similarities returned by the
        # vector store. Keep them separate from lexical and RRF ranking
        # scores: neither is a cosine similarity and neither may be shown as
        # one in citations or quality metrics.
        dense_scores = {chunk.chunk_id: score for chunk, score in dense}
        for ranked in (dense, lexical):
            for rank, (chunk, _) in enumerate(ranked, start=1):
                score = fused.get(chunk.chunk_id, (chunk, 0.0))[1] + 1.0 / (self.rrf_k + rank)
                fused[chunk.chunk_id] = (chunk, score)
        # A lexical-only hit has no Chroma cosine score. Exclude it from the
        # public scored result instead of mislabelling lexical overlap as
        # vector similarity. Lexical rank still contributes to RRF ordering
        # of candidates that Chroma did retrieve.
        candidates = [item for item in sorted(fused.values(), key=lambda item: item[1], reverse=True)
                      if item[0].chunk_id in dense_scores][:candidate_k]
        LOGGER.info("retrieval dense=%d lexical=%d fused=%d", len(dense), len(lexical), len(candidates))
        if self.reranker:
            reranked = self.reranker.rerank(query, [chunk for chunk, _ in candidates])
            rrf_scores = {chunk.chunk_id: score for chunk, score in candidates}
            candidates = [(chunk, rrf_scores[chunk.chunk_id]) for chunk, _ in reranked]
            LOGGER.info("reranking applied to %d candidates", len(candidates))
        threshold = min_score if similarity_threshold is None else similarity_threshold
        # Public scores and metrics use only the original per-document cosine
        # similarity returned by ChromaDB/InMemoryVectorStore.
        results = [(chunk, dense_scores[chunk.chunk_id]) for chunk, _ in candidates
                   if dense_scores[chunk.chunk_id] >= threshold]
        return sorted(results, key=lambda item: item[1], reverse=True)[:top_k]
