"""
Vector store layer. Two implementations, same interface.

InMemoryVectorStore: pure numpy cosine similarity, zero external deps.
                       Good enough for dev/testing and even small
                       hackathon-scale corpora (3-4 guideline PDFs).
                       Supports the same metadata `filters` dict shape
                       Qdrant payload filtering would use, so Stage-1
                       (metadata filtering) plugs into either backend
                       without touching Retriever/pipeline code.

QdrantVectorStore:     the REAL store from the proposal. Requires
                       `pip install qdrant-client` + a running Qdrant
                       instance (`docker run -p 6333:6333 qdrant/qdrant`).
                       Cannot run in this sandbox (no Docker, no network).
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Iterable, List, Optional, Tuple
import pickle

import numpy as np

from .schemas import Chunk


def mmr_rerank(
    query_vector: np.ndarray,
    candidates: List[Tuple[Chunk, float]],
    candidate_vectors: np.ndarray,
    lambda_param: float = 0.5,
    top_k: int = 5,
) -> List[Tuple[Chunk, float]]:
    """
    Maximal Marginal Relevance (MMR) reranking for diverse retrieval.
    
    Balances relevance to query (similarity) with diversity among results.
    
    Args:
        query_vector: Query embedding vector
        candidates: List of (chunk, similarity_score) tuples from initial retrieval
        candidate_vectors: Embedding vectors for candidate chunks
        lambda_param: Trade-off between relevance (1.0) and diversity (0.0)
        top_k: Number of results to return
    
    Returns:
        Reranked list of (chunk, adjusted_score) tuples
    """
    if not candidates or len(candidates) <= top_k:
        return candidates
    
    selected_indices = []
    selected_scores = []
    remaining_indices = list(range(len(candidates)))
    
    # Select first result by highest similarity
    first_idx = max(remaining_indices, key=lambda i: candidates[i][1])
    selected_indices.append(first_idx)
    selected_scores.append(candidates[first_idx][1])
    remaining_indices.remove(first_idx)
    
    # Iteratively select results using MMR
    while len(selected_indices) < top_k and remaining_indices:
        best_idx = None
        best_mmr = -float('inf')
        
        for idx in remaining_indices:
            # Relevance to query
            relevance = candidates[idx][1]
            
            # Maximum similarity to already selected results (diversity penalty)
            max_sim_to_selected = 0.0
            for sel_idx in selected_indices:
                sim = float(candidate_vectors[idx] @ candidate_vectors[sel_idx])
                max_sim_to_selected = max(max_sim_to_selected, sim)
            
            # MMR score: lambda * relevance - (1 - lambda) * max_sim_to_selected
            mmr_score = lambda_param * relevance - (1 - lambda_param) * max_sim_to_selected
            
            if mmr_score > best_mmr:
                best_mmr = mmr_score
                best_idx = idx
        
        if best_idx is not None:
            selected_indices.append(best_idx)
            selected_scores.append(best_mmr)
            remaining_indices.remove(best_idx)
    
    # Return reranked results
    return [(candidates[i][0], selected_scores[j]) for j, i in enumerate(selected_indices)]


class BaseVectorStore(ABC):
    @abstractmethod
    def add(self, chunks: List[Chunk], vectors: np.ndarray) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[Chunk, float]]:
        raise NotImplementedError

    @abstractmethod
    def iter_chunks(self, filters: Optional[Dict[str, Any]] = None) -> Iterable[Chunk]:
        """Return chunks for lexical retrieval and auditability."""
        raise NotImplementedError


class InMemoryVectorStore(BaseVectorStore):
    def __init__(self):
        self._chunks: List[Chunk] = []
        self._vectors: Optional[np.ndarray] = None

    def add(self, chunks: List[Chunk], vectors: np.ndarray) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("Every chunk must have exactly one embedding")
        self._chunks.extend(chunks)
        self._vectors = vectors if self._vectors is None else np.vstack([self._vectors, vectors])

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[Chunk, float]]:
        if self._vectors is None or len(self._chunks) == 0:
            return []

        candidate_idx = list(range(len(self._chunks)))
        if filters:
            candidate_idx = [i for i in candidate_idx if self._match(self._chunks[i], filters)]
        if not candidate_idx:
            return []

        sims = self._vectors[candidate_idx] @ query_vector
        order = np.argsort(-sims)[:top_k]
        return [(self._chunks[candidate_idx[i]], float(sims[i])) for i in order]

    def iter_chunks(self, filters: Optional[Dict[str, Any]] = None) -> Iterable[Chunk]:
        return (chunk for chunk in self._chunks if not filters or self._match(chunk, filters))

    @staticmethod
    def _match(chunk: Chunk, filters: Dict[str, Any]) -> bool:
        for key, value in filters.items():
            if value is None:
                continue  # unset filter = no constraint on this field
            chunk_value = getattr(chunk, key, None)
            if chunk_value is None:
                continue  # chunk has no tag for this field = applies to everyone, don't exclude it
            if chunk_value != value:
                return False
        return True

    def save(self, path: str) -> None:
        """Persists chunks + vectors to disk (pickle). Qdrant persists
        itself and doesn't need this — this exists only because
        InMemoryVectorStore is otherwise wiped every process restart,
        which would make build_index.py / query_cli.py two separate
        processes useless without it."""
        with open(path, "wb") as f:
            pickle.dump({"chunks": self._chunks, "vectors": self._vectors}, f)

    @classmethod
    def load(cls, path: str) -> "InMemoryVectorStore":
        store = cls()
        with open(path, "rb") as f:
            data = pickle.load(f)
        store._chunks = data["chunks"]
        store._vectors = data["vectors"]
        return store


class QdrantVectorStore(BaseVectorStore):
    """Real production store. Requires `pip install qdrant-client` and a
    reachable Qdrant instance — easiest locally via:
        docker run -p 6333:6333 qdrant/qdrant

    Payload filtering maps directly onto the same `filters` dict shape
    InMemoryVectorStore uses (diabetes_type, age_group, ...), so nothing
    in Retriever/SokkaryRAG needs to change to use this instead.

    Point IDs: Qdrant requires an int or UUID point id, not an arbitrary
    string like our chunk_id ("doc_p1_c001"). We derive a stable UUID from
    chunk_id via uuid5, so re-running build_index.py on the same PDFs
    upserts (overwrites) the same points instead of duplicating them.
    """

    def __init__(
        self,
        collection_name: str = "sokkary",
        url: str = "http://localhost:6333",
        vector_size: int = 1024,  # BAAI/bge-m3 embedding dimension
    ):
        from qdrant_client import QdrantClient  # noqa: local import by design

        self.client = QdrantClient(url=url)
        self.collection_name = collection_name
        self.vector_size = vector_size
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        from qdrant_client.models import Distance, VectorParams

        existing = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in existing:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )

    def add(self, chunks: List[Chunk], vectors: np.ndarray) -> None:
        import uuid
        from qdrant_client.models import PointStruct

        points = []
        for chunk, vector in zip(chunks, vectors):
            point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, chunk.chunk_id))
            points.append(
                PointStruct(
                    id=point_id,
                    vector=vector.tolist(),
                    payload={
                        "chunk_id": chunk.chunk_id,
                        "text": chunk.text,
                        "document_name": chunk.document_name,
                        "page_number": chunk.page_number,
                        "section_title": chunk.section_title,
                        "source_url": chunk.source_url,
                        "diabetes_type": chunk.diabetes_type,
                        "clinical_context": chunk.clinical_context,
                        "urgency_level": chunk.urgency_level,
                    },
                )
            )
        # Batch upsert — Qdrant handles large batches fine, but very large
        # corpora (thousands of chunks) may want chunked upserts; not a
        # concern at this project's current scale (a few hundred chunks).
        self.client.upsert(collection_name=self.collection_name, points=points)

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[Chunk, float]]:
        from qdrant_client.models import Filter, FieldCondition, MatchValue

        qdrant_filter = None
        if filters:
            conditions = [
                FieldCondition(key=key, match=MatchValue(value=value))
                for key, value in filters.items()
                if value is not None  # unset filter = no constraint, same convention as InMemory
            ]
            if conditions:
                qdrant_filter = Filter(must=conditions)

        # qdrant-client removed `.search()` in newer releases in favor of
        # `.query_points()` (a QueryResponse with a `.points` list, not a
        # plain list of hits) — try the new API first, fall back to the
        # old one so this works across client versions without guessing
        # which one is installed.
        try:
            response = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector.tolist(),
                limit=top_k,
                query_filter=qdrant_filter,
                with_payload=True,
            )
            hits = response.points
        except AttributeError:
            hits = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector.tolist(),
                limit=top_k,
                query_filter=qdrant_filter,
            )

        results = []
        for hit in hits:
            payload = hit.payload
            chunk = Chunk(
                chunk_id=payload["chunk_id"],
                text=payload["text"],
                document_name=payload["document_name"],
                page_number=payload["page_number"],
                section_title=payload.get("section_title", ""),
                source_url=payload.get("source_url", ""),
                diabetes_type=payload.get("diabetes_type"),
                clinical_context=payload.get("clinical_context"),
                urgency_level=payload.get("urgency_level"),
            )
            results.append((chunk, float(hit.score)))
        return results

    def iter_chunks(self, filters: Optional[Dict[str, Any]] = None) -> Iterable[Chunk]:
        """Qdrant scrolling is intentionally not used by the small-project retriever.
        ChromaDB is the supported persistent store; this compatibility backend has
        no lexical index and should not be selected for hybrid search."""
        raise NotImplementedError("QdrantVectorStore does not support lexical retrieval; use ChromaDB")


class ChromaVectorStore(BaseVectorStore):
    """Persistent ChromaDB store with complete chunk metadata in documents.

    Embeddings are supplied by the application, which keeps the embedding model
    explicit and makes index/query model compatibility auditable.
    """

    def __init__(self, persist_directory: str = "data/chroma", collection_name: str = "sokkary"):
        import chromadb

        self.client = chromadb.PersistentClient(path=persist_directory)
        self.collection = self.client.get_or_create_collection(
            name=collection_name, metadata={"hnsw:space": "cosine"}
        )

    @staticmethod
    def _metadata(chunk: Chunk) -> Dict[str, Any]:
        # Chroma metadata must contain scalar values only. Empty strings mean
        # "applies to all" and preserve the in-memory store's filter semantics.
        values = {
            "chunk_id": chunk.chunk_id,
            "document_name": chunk.document_name,
            "page_number": chunk.page_number,
            "section_title": chunk.section_title,
            "source_url": chunk.source_url,
            "diabetes_type": chunk.diabetes_type or "",
            "clinical_context": chunk.clinical_context or "",
            "urgency_level": chunk.urgency_level or "",
        }
        return values

    @staticmethod
    def _chunk(document: str, metadata: Dict[str, Any]) -> Chunk:
        return Chunk(
            chunk_id=metadata["chunk_id"], text=document,
            document_name=metadata["document_name"], page_number=int(metadata["page_number"]),
            section_title=metadata.get("section_title", ""), source_url=metadata.get("source_url", ""),
            diabetes_type=metadata.get("diabetes_type") or None, clinical_context=metadata.get("clinical_context") or None,
            urgency_level=metadata.get("urgency_level") or None,
        )

    def clear(self) -> None:
        existing = self.collection.get(include=[])
        if existing["ids"]:
            self.collection.delete(ids=existing["ids"])

    def add(self, chunks: List[Chunk], vectors: np.ndarray) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("Every chunk must have exactly one embedding")
        if not chunks:
            return
        self.collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks], documents=[chunk.text for chunk in chunks],
            embeddings=np.asarray(vectors, dtype=np.float32).tolist(),
            metadatas=[self._metadata(chunk) for chunk in chunks],
        )

    def search(self, query_vector: np.ndarray, top_k: int = 5,
               filters: Optional[Dict[str, Any]] = None, use_mmr: bool = False,
               mmr_lambda: float = 0.5, mmr_candidates: int = 20) -> List[Tuple[Chunk, float]]:
        # Build ChromaDB where clause from filters
        # Support matching the requested tag OR empty string (which represents general guidance)
        where = None
        if filters:
            where_clauses = []
            for key, value in filters.items():
                if value is None or value == "":
                    continue  # Skip None or empty string filters
                # Match either the specific tag or the empty string (applies to all)
                where_clauses.append({"$or": [{key: value}, {key: ""}]})
            
            if where_clauses:
                if len(where_clauses) == 1:
                    where = where_clauses[0]
                else:
                    where = {"$and": where_clauses}

        # For MMR, retrieve more candidates first
        retrieval_k = mmr_candidates if use_mmr else top_k
        
        result = self.collection.query(
            query_embeddings=[np.asarray(query_vector, dtype=np.float32).tolist()], n_results=retrieval_k,
            where=where, include=["documents", "metadatas", "distances", "embeddings"],
        )
        documents = result.get("documents", [[]])[0]
        metadata = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        embeddings = result.get("embeddings", [[]])[0]

        # If filtered search returned no results, fallback to unfiltered search
        # so general queries never fail with zero chunks
        if not documents and where is not None:
            fallback_result = self.collection.query(
                query_embeddings=[np.asarray(query_vector, dtype=np.float32).tolist()], n_results=retrieval_k,
                where=None, include=["documents", "metadatas", "distances", "embeddings"],
            )
            documents = fallback_result.get("documents", [[]])[0]
            metadata = fallback_result.get("metadatas", [[]])[0]
            distances = fallback_result.get("distances", [[]])[0]
            embeddings = fallback_result.get("embeddings", [[]])[0]

        # Chroma's cosine metric reports cosine *distance* (1 - cosine
        # similarity). Convert to similarity scores.
        candidates = [(self._chunk(doc, meta), 1.0 - float(distance))
                      for doc, meta, distance in zip(documents, metadata, distances)]
        
        # Apply MMR reranking if requested
        if use_mmr and len(candidates) > top_k and embeddings:
            candidate_vectors = np.array(embeddings, dtype=np.float32)
            candidates = mmr_rerank(
                query_vector=query_vector,
                candidates=candidates,
                candidate_vectors=candidate_vectors,
                lambda_param=mmr_lambda,
                top_k=top_k,
            )
        else:
            # Otherwise, just return top_k results
            candidates = candidates[:top_k]
        
        return candidates

    def iter_chunks(self, filters: Optional[Dict[str, Any]] = None) -> Iterable[Chunk]:
        # Build ChromaDB where clause from filters
        where = None
        if filters:
            where_clauses = []
            for key, value in filters.items():
                if value is None or value == "":
                    continue  # Skip None or empty string filters
                where_clauses.append({"$or": [{key: value}, {key: ""}]})
            
            if where_clauses:
                if len(where_clauses) == 1:
                    where = where_clauses[0]
                else:
                    where = {"$and": where_clauses}

        result = self.collection.get(where=where, include=["documents", "metadatas"])
        if not result.get("documents") and where is not None:
            result = self.collection.get(where=None, include=["documents", "metadatas"])
        return (self._chunk(doc, meta) for doc, meta in zip(result["documents"], result["metadatas"]))
