"""
Embedding layer. Two implementations, same interface — swap freely.

MockEmbedder:  zero dependencies, deterministic, works in ANY sandbox
                (including this one, which has no internet to download
                model weights). Use it to develop/test the pipeline shape.

BGEEmbedder:   the REAL embedder from the proposal (BAAI/bge-m3 via
                sentence-transformers). Requires
                `pip install sentence-transformers` on a machine with
                internet — cannot run here. Same .embed() signature, so
                switching from Mock to BGE is a one-line change in
                pipeline wiring, nothing else.
"""

from abc import ABC, abstractmethod
from typing import Sequence
import hashlib

import numpy as np


class BaseEmbedder(ABC):
    @abstractmethod
    def embed(self, texts: Sequence[str]) -> np.ndarray:
        """Returns an (n_texts, dim) array of L2-normalized vectors."""
        raise NotImplementedError


class MockEmbedder(BaseEmbedder):
    """Feature-hashed bag-of-words, NOT a random vector per text — this
    matters: it means cosine similarity actually reflects shared words
    between query and chunk, so the demo meaningfully exercises retrieval
    instead of just proving the code doesn't crash. It has none of BGE-M3's
    real semantic/cross-lingual understanding — swap to BGEEmbedder before
    trusting any retrieval numbers."""

    def __init__(self, dim: int = 384):
        self.dim = dim

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        vecs = []
        for t in texts:
            v = np.zeros(self.dim)
            for word in t.lower().split():
                idx = int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16) % self.dim
                v[idx] += 1.0
            norm = np.linalg.norm(v)
            vecs.append(v / norm if norm > 0 else v)
        return np.asarray(vecs, dtype=np.float32)


class BGEEmbedder(BaseEmbedder):
    """Real embedder — run this on your dev machine, not in this sandbox."""

    def __init__(self, model_name: str = "BAAI/bge-m3"):
        from sentence_transformers import SentenceTransformer  # noqa: local import by design

        self.model = SentenceTransformer(model_name)

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        return np.asarray(
            self.model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False),
            dtype=np.float32,
        )
