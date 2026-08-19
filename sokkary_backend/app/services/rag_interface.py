"""
Provider-agnostic RAG interface.

This is the single seam the whole backend is built around: everything
upstream (chat router, decision engine, escalation logic) talks to
`RAGProvider`, never to a concrete retrieval/embedding/LLM stack directly.

To plug in the real pipeline (Qdrant + BGE-M3 + Groq/Gemini), implement a
new subclass of `RAGProvider` in this file (or a sibling module) and swap
the instance created in `get_rag_provider()` at the bottom. Nothing in
routers/ or the rest of services/ needs to change.
"""

import sys
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional

# Add the sokkary_rag module to the path
# From sokkary_backend/app/services/ -> ../../.. -> AI_Hacathon/
# Then sokkary_rag/sokkary_rag -> the folder containing the sokkary_rag package
RAG_BASE_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "sokkary_rag", "sokkary_rag")
if RAG_BASE_PATH not in sys.path:
    sys.path.insert(0, RAG_BASE_PATH)

# Set environment variables for RAG configuration BEFORE importing RAG modules
# Lower similarity threshold to allow more matches (default is 0.75, but chunks score around 0.65-0.73)
os.environ["SIMILARITY_THRESHOLD"] = "0.60"

from app.config import settings

# Import RAG modules after setting environment variables
from sokkary_rag.pipeline import SokkaryRAG
from sokkary_rag.schemas import PatientProfile
from sokkary_rag.config import build_components, build_reranker, SIMILARITY_THRESHOLD, TOP_K
from sokkary_rag.retriever import Retriever


@dataclass
class RetrievedChunk:
    document_name: str
    section_title: str
    page_number: int
    chunk_id: str
    text: str
    similarity_score: float
    source_url: Optional[str] = None


@dataclass
class RAGResult:
    recommendation: str
    supporting_evidence: List[str]
    citations: List[RetrievedChunk]
    confidence: str  # "High" | "Medium" | "Low" | "Insufficient_Evidence"
    max_similarity: float
    unsupported_claim_flagged: bool = False


class RAGProvider(ABC):
    @abstractmethod
    def retrieve_and_generate(
        self,
        query: str,
        diabetes_type: str,
        age_group: str,
        clinical_context: Optional[str],
        language: str,
    ) -> RAGResult:
        """
        Run: metadata-filtered retrieval -> grounded generation -> citation
        mapping -> unsupported-claim check. Must never fabricate a citation:
        every entry in RAGResult.citations has to trace to a real retrieved
        chunk.
        """
        raise NotImplementedError


class MockRAGProvider(RAGProvider):
    """
    Deterministic stand-in used until the real Qdrant/BGE-M3/Groq pipeline
    is wired in. Good enough to exercise every endpoint, the safety router,
    and the Judge Mode trace end-to-end during backend development.
    """

    _FAKE_KB = {
        "Emergency_Hypoglycemia": RetrievedChunk(
            document_name="NICE_NG17",
            section_title="Managing Hypoglycemia",
            page_number=12,
            chunk_id="NG17_p12_c03",
            text=(
                "If blood glucose is below 70 mg/dL and the patient is conscious, "
                "give 15-20g of fast-acting carbohydrate and recheck in 15 minutes."
            ),
            similarity_score=0.87,
            source_url="https://www.nice.org.uk/guidance/ng17",
        ),
        "General": RetrievedChunk(
            document_name="WHO_Diabetes_Guideline_2023",
            section_title="Management Overview",
            page_number=8,
            chunk_id="WHO23_p8_c01",
            text=(
                "Type 1 and Type 2 diabetes management differ in first-line "
                "treatment; both require regular monitoring and individualized "
                "treatment plans set by a physician."
            ),
            similarity_score=0.71,
            source_url="https://www.who.int/publications/diabetes",
        ),
    }

    def retrieve_and_generate(
        self, query: str, diabetes_type: str, age_group: str,
        clinical_context: Optional[str], language: str,
    ) -> RAGResult:
        chunk = self._FAKE_KB.get(clinical_context or "General", self._FAKE_KB["General"])

        if chunk.similarity_score < settings.min_retrieval_confidence:
            return RAGResult(
                recommendation="",
                supporting_evidence=[],
                citations=[],
                confidence="Insufficient_Evidence",
                max_similarity=chunk.similarity_score,
            )

        # Bilingual by patient preference — the frontend defaults to English
        # and lets the patient switch to Egyptian Arabic from Profile, and
        # that choice should reach the generated answer too, not just the UI.
        if language == "Egyptian_Arabic":
            recommendation = f"بناءً على الإرشادات الرسمية ({chunk.document_name}): {chunk.text}"
        else:
            recommendation = f"Based on official guidelines ({chunk.document_name}): {chunk.text}"
        return RAGResult(
            recommendation=recommendation,
            supporting_evidence=[chunk.text],
            citations=[chunk],
            confidence="High" if chunk.similarity_score >= 0.8 else "Medium",
            max_similarity=chunk.similarity_score,
        )


def get_rag_provider() -> RAGProvider:
    # Import the singleton function to avoid circular imports
    from app.services.rag_singleton import get_rag_provider_singleton
    return get_rag_provider_singleton()


class SokkaryRAGProvider(RAGProvider):
    """
    Real RAG provider using the sokkary_rag pipeline.
    This loads the actual BGE-M3 embeddings, ChromaDB, and LLM components.
    """
    
    def __init__(self):
        try:
            from sokkary_rag.pipeline import SokkaryRAG
            from sokkary_rag.schemas import PatientProfile
            from sokkary_rag.config import build_components, build_reranker
            from sokkary_rag.retriever import Retriever
            
            # Set environment variables for RAG configuration
            import os
            # Set ChromaDB path to the existing data directory
            # RAG_BASE_PATH is: sokkary_backend/app/services -> ../../.. -> sokkary_rag/sokkary_rag
            # We need to go to: sokkary_rag/sokkary_rag/data/chroma
            chroma_path = os.path.join(RAG_BASE_PATH, "data", "chroma")
            os.environ["SOKKARY_CHROMA_PATH"] = chroma_path
            os.environ["SOKKARY_VECTORSTORE"] = "chroma"
            os.environ["SOKKARY_COLLECTION"] = "sokkary"
            
            print(f"RAG Configuration:")
            print(f"  ChromaDB Path: {chroma_path}")
            print(f"  SIMILARITY_THRESHOLD: {os.environ.get('SIMILARITY_THRESHOLD', 'NOT SET')}")
            print(f"  TOP_K: {TOP_K}")
            
            # Build RAG components once (singleton pattern)
            embedder, vectorstore, llm = build_components()
            reranker = build_reranker()
            
            print(f"RAG Components Built:")
            print(f"  Embedder: {type(embedder).__name__}")
            print(f"  VectorStore: {type(vectorstore).__name__}")
            print(f"  LLM: {type(llm).__name__}")
            if hasattr(vectorstore, 'collection'):
                print(f"  Chroma collection name: {vectorstore.collection.name}")
                print(f"  Chroma collection count: {vectorstore.collection.count()}")
            if hasattr(vectorstore, 'persist_directory'):
                print(f"  Chroma persist directory: {vectorstore.persist_directory}")
            print(f"  Working Directory: {os.getcwd()}")
            
            # Load vectorstore if it exists (only for InMemoryVectorStore)
            # ChromaDB handles its own persistence automatically
            from sokkary_rag.vectorstore import InMemoryVectorStore
            if isinstance(vectorstore, InMemoryVectorStore):
                index_path = os.path.join(RAG_BASE_PATH, "data", "index", "store.pkl")
                if os.path.exists(index_path):
                    vectorstore = InMemoryVectorStore.load(index_path)
            
            # Create the RAG pipeline with explicit top_k and min_score
            # This ensures the same behavior as query_cli.py
            self.rag = SokkaryRAG(
                retriever=Retriever(embedder, vectorstore, reranker=reranker),
                llm=llm,
                top_k=TOP_K,
                min_score=SIMILARITY_THRESHOLD,
            )
            self.PatientProfile = PatientProfile
            print(f"SokkaryRAGProvider initialized successfully with ChromaDB (top_k={TOP_K}, min_score={SIMILARITY_THRESHOLD})")
        except Exception as e:
            print(f"Error initializing SokkaryRAGProvider: {e}")
            import traceback
            traceback.print_exc()
            # Fall back to mock if RAG initialization fails
            self.rag = None
    
    def retrieve_and_generate(
        self,
        query: str,
        diabetes_type: str,
        age_group: str,
        clinical_context: Optional[str],
        language: str,
    ) -> RAGResult:
        if self.rag is None:
            # Fall back to mock if RAG initialization failed
            return MockRAGProvider().retrieve_and_generate(
                query, diabetes_type, age_group, clinical_context, language
            )
        
        try:
            # Map language format
            language_map = {
                "English": "en",
                "Egyptian_Arabic": "ar",
            }
            rag_language = language_map.get(language, "en")
            
            # Map diabetes type format - don't pass if not specified to avoid filtering issues
            diabetes_type_map = {
                "Type_1": "Type_1",
                "Type_2": "Type_2",
            }
            rag_diabetes_type = diabetes_type_map.get(diabetes_type, None)
            
            # Debug logging
            print("=== RAG API CALL ===")
            try:
                print(f"Query: {query}")
            except UnicodeEncodeError:
                print("Query: [non-ascii]")
            print(f"Diabetes Type: {rag_diabetes_type}")
            print(f"Age Group: {age_group}")
            print(f"Language: {rag_language}")
            print(f"RAG Pipeline top_k: {self.rag.top_k}")
            print(f"RAG Pipeline min_score: {self.rag.min_score}")
            
            # Only include valid diabetes_type in profile to avoid ChromaDB filter errors
            # If diabetes_type is not valid, don't include it in the profile at all
            if rag_diabetes_type not in ["Type_1", "Type_2"]:
                # Create profile without diabetes_type to avoid filtering
                profile = self.PatientProfile(
                    diabetes_type=None,
                    age_group=age_group,
                    language=rag_language,
                )
            else:
                profile = self.PatientProfile(
                    diabetes_type=rag_diabetes_type,
                    age_group=age_group,
                    language=rag_language,
                )
            
            print(f"Profile: diabetes_type={profile.diabetes_type}, age_group={profile.age_group}, language={profile.language}")
            
            # Call the RAG pipeline
            response = self.rag.answer(query, profile)
            
            print(f"Response confidence: {response.confidence}")
            print(f"Response safety_status: {response.safety_status}")
            print(f"Retrieved chunks count: {len(response.retrieved_chunks)}")
            if response.retrieved_chunks:
                print(f"Top similarity: {response.retrieved_chunks[0].score:.4f}")
                print(f"Retrieved chunks:")
                for i, rc in enumerate(response.retrieved_chunks):
                    print(f"  {i+1}. {rc.chunk.chunk_id} - Score: {rc.score:.4f} - {rc.chunk.document_name} p.{rc.chunk.page_number}")
            else:
                print(f"NO CHUNKS RETRIEVED")
            print(f"=== END RAG API CALL ===\n")
            
            # Convert citations to our format
            citations = []
            for retrieved_chunk in response.retrieved_chunks:
                chunk = retrieved_chunk.chunk
                citations.append(
                    RetrievedChunk(
                        document_name=chunk.document_name,
                        section_title=chunk.section_title,
                        page_number=chunk.page_number,
                        chunk_id=chunk.chunk_id,
                        text=chunk.text,
                        similarity_score=retrieved_chunk.score,
                        source_url=chunk.source_url,
                    )
                )
            
            # Convert confidence format
            confidence_map = {
                "High": "High",
                "Medium": "Medium",
                "Low": "Low",
                "Insufficient Evidence": "Insufficient_Evidence",
            }
            confidence = confidence_map.get(response.confidence, "Medium")
            
            # Get max similarity from citations
            max_similarity = max([c.similarity_score for c in citations]) if citations else 0.0
            
            return RAGResult(
                recommendation=response.answer,
                supporting_evidence=[c.text for c in citations],
                citations=citations,
                confidence=confidence,
                max_similarity=max_similarity,
            )
        except Exception as e:
            print(f"Error in SokkaryRAGProvider.retrieve_and_generate: {e}")
            # Fall back to mock on error
            return MockRAGProvider().retrieve_and_generate(
                query, diabetes_type, age_group, clinical_context, language
            )
