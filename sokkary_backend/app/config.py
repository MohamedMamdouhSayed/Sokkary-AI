import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Central config. Values can be overridden with a .env file or real
    env vars — nothing here should need to change to run the demo locally.
    """
    app_name: str = "Sokkary API"
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./sokkary.db")
    environment: str = os.getenv("ENVIRONMENT", "development")

    # JWT
    secret_key: str = os.getenv("SECRET_KEY", "CHANGE_ME_BEFORE_ANY_REAL_DEPLOYMENT")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12  # 12h, generous for a demo day

    # Retrieval confidence gate — below this, we refuse instead of hallucinating.
    min_retrieval_confidence: float = 0.55

    # LLM API Keys
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # LLM Configuration
    sokkary_llm: str = os.getenv("SOKKARY_LLM", "multiprovider")
    sokkary_groq_model: str = os.getenv("SOKKARY_GROQ_MODEL", "llama-3.3-70b-versatile")
    sokkary_gemini_model: str = os.getenv("SOKKARY_GEMINI_MODEL", "gemini-1.5-flash")
    sokkary_openai_model: str = os.getenv("SOKKARY_OPENAI_MODEL", "gpt-4o-mini")
    sokkary_ollama_url: str = os.getenv("SOKKARY_OLLAMA_URL", "http://localhost:11434")
    sokkary_ollama_model: str = os.getenv("SOKKARY_OLLAMA_MODEL", "llama3.2:3b")

    # Embedding Configuration
    sokkary_embedder: str = os.getenv("SOKKARY_EMBEDDER", "bge")
    sokkary_embedding_model: str = os.getenv("SOKKARY_EMBEDDING_MODEL", "BAAI/bge-m3")

    # Vector Store Configuration
    sokkary_vectorstore: str = os.getenv("SOKKARY_VECTORSTORE", "chroma")
    sokkary_chroma_path: str = os.getenv("SOKKARY_CHROMA_PATH", "../../sokkary_rag/sokkary_rag/data/chroma")
    sokkary_collection: str = os.getenv("SOKKARY_COLLECTION", "sokkary")

    # Reranker Configuration
    sokkary_reranker: str = os.getenv("SOKKARY_RERANKER", "off")

    # Retrieval Configuration
    similarity_threshold: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.60"))
    top_k: int = int(os.getenv("TOP_K", "3"))

    # CORS Configuration
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")

    class Config:
        env_file = ".env.production"
        env_file_encoding = "utf-8"
        extra = "allow"  # Allow extra fields from environment


settings = Settings()
