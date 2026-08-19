"""
Singleton RAG provider to ensure the RAG pipeline is loaded only once.
This prevents reloading SentenceTransformer and ChromaDB on every request.
"""

from app.services.rag_interface import SokkaryRAGProvider

# Singleton RAG provider instance - loaded once at startup
_rag_provider_instance = None


def get_rag_provider_singleton():
    """
    Returns a singleton instance of the RAG provider.
    This ensures the RAG pipeline (SentenceTransformer, ChromaDB) is loaded only once.
    """
    global _rag_provider_instance
    if _rag_provider_instance is None:
        print("Initializing RAG provider singleton...")
        _rag_provider_instance = SokkaryRAGProvider()
        print("RAG provider singleton initialized.")
    return _rag_provider_instance
