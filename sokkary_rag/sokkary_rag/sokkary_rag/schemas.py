"""
Data contracts for the Sokkary RAG module.

Deliberately plain @dataclass, not pydantic — this module has zero required
external dependencies beyond pdfplumber + numpy, both already usable without
extra installs. If/when this gets wired into FastAPI, these convert to
pydantic models with a one-line `dataclasses.asdict()` bridge, or you swap
these for pydantic BaseModel directly — the field names/shape don't change.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PatientProfile:
    """Stage-1 fields (metadata filtering) live here. Gender deliberately
    excluded per the proposal decision — no field goes in here unless it
    actually changes retrieval or safety routing."""
    diabetes_type: Optional[str] = None     # "Type_1" | "Type_2"
    age_group: Optional[str] = None         # "Pediatric" | "Adult"
    treatment_type: Optional[str] = None    # "Insulin" | "Oral" | "Other"
    language: str = "ar-EG"


@dataclass
class Chunk:
    chunk_id: str
    text: str
    document_name: str
    page_number: int
    section_title: str = ""
    source_url: str = ""
    # Domain-extension metadata (Stage 1) — populated at ingestion time later,
    # not required for the Stage-0 end-to-end pipeline to run.
    diabetes_type: Optional[str] = None
    clinical_context: Optional[str] = None
    urgency_level: Optional[str] = None
    # Enhanced metadata for Phase 1
    category: Optional[str] = None  # Diagnosis, Type 1, Type 2, Prediabetes, etc.
    disease: Optional[str] = None  # Diabetes, Hypoglycemia, Hyperglycemia, etc.
    organization: Optional[str] = None  # ADA, WHO, IDF, NICE, CDC, NIH
    language: Optional[str] = None  # en, ar
    publication_year: Optional[int] = None
    guideline_version: Optional[str] = None
    keywords: List[str] = field(default_factory=list)


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float


@dataclass
class Citation:
    document_name: str
    section_title: str
    page_number: int
    chunk_id: str
    source_url: str = ""


@dataclass
class RetrievalMetrics:
    top_k: int
    retrieved_count: int
    average_similarity: float = 0.0
    max_similarity: float = 0.0
    min_similarity: float = 0.0
    precision_at_k: float = 0.0


@dataclass
class RAGResponse:
    """The ONE contract the rest of the system (FastAPI / React / Doctor
    Dashboard / Judge Mode) is built against. Matches exactly the shape
    agreed on: answer + retrieved_chunks + citations + classification +
    confidence + safety_status.

    `classification` and `safety_status` are Stage-2/Stage-3 fields
    (Decision Engine, Hard Dosage Safety) — they exist in this contract from
    day one, but the pipeline only fills them with real logic once those
    stages are built. Consumers should NOT special-case their absence later.
    """
    answer: str
    retrieved_chunks: List[RetrievedChunk] = field(default_factory=list)
    citations: List[Citation] = field(default_factory=list)
    classification: str = "UNCLASSIFIED"
    confidence: str = "Insufficient Evidence"   # High | Medium | Low | Insufficient Evidence
    safety_status: str = "OK"
    retrieval_metrics: Optional[RetrievalMetrics] = None
