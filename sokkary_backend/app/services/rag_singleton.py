"""
Singleton RAG provider to ensure the RAG pipeline is loaded only once.
This prevents reloading SentenceTransformer and ChromaDB on every request.
The provider is lazy-loaded on first request to ensure fast startup.
"""

import logging
from app.services.rag_interface import SokkaryRAGProvider, MockRAGProvider

logger = logging.getLogger(__name__)

# Singleton RAG provider instance - loaded on first request
_rag_provider_instance = None
_rag_initialization_error = None


def get_rag_provider_singleton():
    """
    Returns a singleton instance of the RAG provider.
    This ensures the RAG pipeline (SentenceTransformer, ChromaDB) is loaded only once.
    The provider is lazy-loaded on first request to ensure fast startup.
    If initialization fails, returns a MockRAGProvider as fallback.
    """
    global _rag_provider_instance, _rag_initialization_error
    
    if _rag_provider_instance is not None:
        return _rag_provider_instance
    
    if _rag_initialization_error is not None:
        # If initialization failed before, return mock provider
        logger.warning("RAG provider previously failed to initialize, using mock provider")
        return MockRAGProvider()
    
    try:
        logger.info("Lazy-loading RAG provider singleton...")
        _rag_provider_instance = SokkaryRAGProvider()
        logger.info("RAG provider singleton initialized successfully.")
        return _rag_provider_instance
    except Exception as e:
        logger.error(f"Failed to initialize RAG provider: {e}")
        _rag_initialization_error = str(e)
        # Return mock provider as fallback to keep API alive
        logger.warning("Using MockRAGProvider as fallback")
        return MockRAGProvider()
