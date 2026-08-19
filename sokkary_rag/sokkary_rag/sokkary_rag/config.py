"""Runtime configuration for the supported production stack."""
import os
from typing import Optional, Tuple

# Optimized configuration based on retrieval optimization results
TOP_K = int(os.getenv("TOP_K", "3"))  # Optimized: 3 provides best balance
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.60"))  # Optimized: 0.60

# MMR (Maximal Marginal Relevance) configuration
USE_MMR = os.getenv("USE_MMR", "false").lower() == "true"
MMR_LAMBDA = float(os.getenv("MMR_LAMBDA", "0.5"))  # Trade-off: 1.0 = relevance only, 0.0 = diversity only
MMR_CANDIDATES = int(os.getenv("MMR_CANDIDATES", "20"))  # Number of candidates to retrieve before MMR

from .embeddings import BaseEmbedder, BGEEmbedder, MockEmbedder
from .llm import (
    BaseLLM,
    EvidenceOnlyLLM,
    GroqLLM,
    LocalLLM,
    MockLLM,
    GeminiLLM,
    OpenAILLM,
    MultiProviderLLM,
)
from .retriever import BGEReranker, BaseReranker
from .vectorstore import BaseVectorStore, ChromaVectorStore, InMemoryVectorStore


def _choice(name: str, default: str, allowed: set[str]) -> str:
    value = os.getenv(name, default).lower()
    if value not in allowed:
        raise ValueError(f"{name} must be one of {', '.join(sorted(allowed))}; got {value!r}")
    return value


def _resolve_chroma_path() -> str:
    env_path = os.getenv("SOKKARY_CHROMA_PATH")
    if env_path:
        return env_path
    # Primary: package root data directory with actual indexed embeddings
    candidate = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "chroma"))
    if os.path.exists(candidate) and len(os.listdir(candidate)) > 1:
        return candidate
    if os.path.exists("data/chroma") and len(os.listdir("data/chroma")) > 1:
        return "data/chroma"
    if os.path.exists(candidate):
        return candidate
    return "data/chroma"


def build_components() -> Tuple[BaseEmbedder, BaseVectorStore, BaseLLM]:
    """Build real components by default; mock implementations require opt-in."""
    embedder_choice = _choice("SOKKARY_EMBEDDER", "bge", {"bge", "mock"})
    store_choice = _choice("SOKKARY_VECTORSTORE", "chroma", {"chroma", "memory"})
    llm_choice = _choice("SOKKARY_LLM", "multiprovider", {"extractive", "ollama", "groq", "gemini", "openai", "multiprovider", "mock"})
    embedder = BGEEmbedder(os.getenv("SOKKARY_EMBEDDING_MODEL", "BAAI/bge-m3")) if embedder_choice == "bge" else MockEmbedder()
    chroma_path = _resolve_chroma_path()
    store = (ChromaVectorStore(chroma_path, os.getenv("SOKKARY_COLLECTION", "sokkary"))
             if store_choice == "chroma" else InMemoryVectorStore())
    
    # Build LLM based on choice
    if llm_choice == "multiprovider":
        # Build multi-provider chain: Groq → Gemini → OpenAI → Ollama → EvidenceOnlyLLM
        providers = []
        
        # Groq (primary)
        groq_key = os.getenv("GROQ_API_KEY", "")
        if groq_key:
            providers.append(GroqLLM(groq_key, os.getenv("SOKKARY_GROQ_MODEL", "llama-3.3-70b-versatile")))
        
        # Gemini (secondary)
        gemini_key = os.getenv("GEMINI_API_KEY", "")
        if gemini_key:
            providers.append(GeminiLLM(gemini_key, os.getenv("SOKKARY_GEMINI_MODEL", "gemini-1.5-flash")))
        
        # OpenAI (tertiary)
        openai_key = os.getenv("OPENAI_API_KEY", "")
        if openai_key:
            providers.append(OpenAILLM(openai_key, os.getenv("SOKKARY_OPENAI_MODEL", "gpt-4o-mini")))
        
        # Ollama (local fallback)
        providers.append(LocalLLM(os.getenv("SOKKARY_OLLAMA_URL", "http://localhost:11434"), os.getenv("SOKKARY_OLLAMA_MODEL", "llama3.2:3b")))
        
        # EvidenceOnlyLLM (final fallback - always available)
        providers.append(EvidenceOnlyLLM())
        
        if not providers:
            print("Warning: No LLM providers configured, using EvidenceOnlyLLM")
            llm = EvidenceOnlyLLM()
        else:
            llm = MultiProviderLLM(providers, max_retries=2, initial_backoff=1.0, backoff_multiplier=2.0)
    
    elif llm_choice == "groq":
        llm: BaseLLM = GroqLLM(os.getenv("GROQ_API_KEY", ""), os.getenv("SOKKARY_GROQ_MODEL", "llama-3.3-70b-versatile"))
    elif llm_choice == "gemini":
        llm = GeminiLLM(os.getenv("GEMINI_API_KEY", ""), os.getenv("SOKKARY_GEMINI_MODEL", "gemini-1.5-flash"))
    elif llm_choice == "openai":
        llm = OpenAILLM(os.getenv("OPENAI_API_KEY", ""), os.getenv("SOKKARY_OPENAI_MODEL", "gpt-4o-mini"))
    elif llm_choice == "ollama":
        llm = LocalLLM(os.getenv("SOKKARY_OLLAMA_URL", "http://localhost:11434"), os.getenv("SOKKARY_OLLAMA_MODEL", "llama3.2:3b"))
    elif llm_choice == "extractive":
        llm = EvidenceOnlyLLM()
    else:
        llm = MockLLM()
    
    return embedder, store, llm


def build_reranker() -> Optional[BaseReranker]:
    choice = _choice("SOKKARY_RERANKER", "off", {"bge", "off"})
    if choice == "bge":
        try:
            return BGEReranker(os.getenv("SOKKARY_RERANKER_MODEL", "BAAI/bge-reranker-v2-m3"))
        except Exception as e:
            print(f"Warning: Failed to load BGE reranker ({e}), running without reranker.")
            return None
    return None
