"""
Quick manual query against a built index — useful for testing cross-lingual
retrieval (English vs Egyptian Arabic) once BGE-M3 is wired in.

Usage:
    python query_cli.py "your question here"
    python query_cli.py "your question here" --diabetes-type Type_2 --age-group Adult
    SOKKARY_EMBEDDER=bge python query_cli.py "أنا حاسس برعشة وسكري 65"
"""

import argparse
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Set default ChromaDB path if not already set
if not os.getenv("SOKKARY_CHROMA_PATH"):
    os.environ["SOKKARY_CHROMA_PATH"] = os.path.join(PROJECT_ROOT, "data", "chroma")

from sokkary_rag.vectorstore import InMemoryVectorStore
from sokkary_rag.retriever import Retriever
from sokkary_rag.pipeline import SokkaryRAG
from sokkary_rag.schemas import PatientProfile
from sokkary_rag.config import build_components, build_reranker
from sokkary_rag.config import SIMILARITY_THRESHOLD, TOP_K


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--diabetes-type", default=None)
    parser.add_argument("--age-group", default=None)
    parser.add_argument("--treatment-type", default=None)
    parser.add_argument("--index-path", default="data/index/store.pkl")
    parser.add_argument("--top-k", type=int, default=TOP_K, help="Maximum chunks returned (default: %(default)s).")
    parser.add_argument("--min-score", "--similarity-threshold", dest="similarity_threshold", type=float,
                        default=SIMILARITY_THRESHOLD, help="Ignore chunks below this relevance score (default: %(default)s).")
    parser.add_argument(
        "--debug-scores",
        action="store_true",
        help="Print raw retrieved chunks with their similarity scores, "
        "bypassing the confidence label — use this to diagnose whether "
        "a bad answer is a threshold-calibration problem or a genuine "
        "retrieval miss.",
    )
    args = parser.parse_args()

    print("\n=== CLI RAG CONFIGURATION ===")
    print(f"Working Directory: {os.getcwd()}")
    print(f"PROJECT_ROOT: {PROJECT_ROOT}")
    print(f"SIMILARITY_THRESHOLD (from config): {SIMILARITY_THRESHOLD}")
    print(f"TOP_K (from config): {TOP_K}")
    print(f"CLI args top_k: {args.top_k}")
    print(f"CLI args similarity_threshold: {args.similarity_threshold}")
    print(f"Environment SIMILARITY_THRESHOLD: {os.getenv('SIMILARITY_THRESHOLD', 'NOT SET')}")
    print(f"Environment SOKKARY_CHROMA_PATH: {os.getenv('SOKKARY_CHROMA_PATH', 'NOT SET')}")
    print(f"Environment SOKKARY_VECTORSTORE: {os.getenv('SOKKARY_VECTORSTORE', 'NOT SET')}")
    print(f"Environment SOKKARY_COLLECTION: {os.getenv('SOKKARY_COLLECTION', 'NOT SET')}")
    print("=== END CLI RAG CONFIGURATION ===\n")

    embedder, vectorstore, llm = build_components()

    print(f"\n=== CLI COMPONENTS ===")
    print(f"Embedder type: {type(embedder).__name__}")
    print(f"VectorStore type: {type(vectorstore).__name__}")
    print(f"LLM type: {type(llm).__name__}")
    if hasattr(vectorstore, 'collection'):
        print(f"Chroma collection name: {vectorstore.collection.name}")
        print(f"Chroma collection count: {vectorstore.collection.count()}")
    if hasattr(vectorstore, 'persist_directory'):
        print(f"Chroma persist directory: {vectorstore.persist_directory}")
    print("=== END CLI COMPONENTS ===\n")

    if isinstance(vectorstore, InMemoryVectorStore) and os.path.exists(args.index_path):
        vectorstore = InMemoryVectorStore.load(args.index_path)
    elif isinstance(vectorstore, InMemoryVectorStore):
        print(f"No index found at {args.index_path} — run build_index.py first.")
        return

    if args.debug_scores:
        retriever = Retriever(embedder, vectorstore)
        results = retriever.retrieve(args.query, top_k=args.top_k, min_score=0.0)
        print(f"Top {len(results)} raw matches for: {args.query!r}\n")
        for chunk, score in results:
            section = f" — {chunk.section_title}" if chunk.section_title else ""
            print(f"{score:.4f}  {chunk.document_name} p.{chunk.page_number}{section}")
            print(f"         {chunk.text[:100]}")
        return

    profile = PatientProfile(
        diabetes_type=args.diabetes_type,
        age_group=args.age_group,
        treatment_type=args.treatment_type,
    )

    rag = SokkaryRAG(Retriever(embedder, vectorstore, reranker=build_reranker()), llm,
                     top_k=args.top_k, min_score=args.similarity_threshold)
    response = rag.answer(args.query, profile)

    print("\n=== SOKKARY MEDICAL RAG ===")
    print("ANSWER:\n", response.answer)
    print("CONFIDENCE:", response.confidence)
    print("SAFETY STATUS:", response.safety_status)
    metrics = response.retrieval_metrics
    print("\nRetrieval Metrics\n-----------------")
    print(f"Top-K: {args.top_k}")
    print(f"Retrieved: {metrics.retrieved_count if metrics else 0}")
    print(f"Average Similarity: {metrics.average_similarity:.2f}" if metrics else "Average Similarity: N/A")
    print(f"Highest Similarity: {metrics.max_similarity:.2f}" if metrics else "Highest Similarity: N/A")
    print(f"Lowest Similarity: {metrics.min_similarity:.2f}" if metrics else "Lowest Similarity: N/A")
    print(f"Precision@{args.top_k}: {metrics.precision_at_k:.0%}" if metrics else f"Precision@{args.top_k}: N/A")
    print("CITATIONS:")
    if not response.citations:
        print("  (none — no evidence cleared the confidence threshold)")
    score_by_chunk = {item.chunk.chunk_id: item.score for item in response.retrieved_chunks}
    for c in response.citations:
        section = f" — {c.section_title}" if c.section_title else ""
        source = f" · {c.source_url}" if c.source_url else ""
        print(f"  - {c.document_name} · p.{c.page_number}{section} · [{c.chunk_id}] · Score: {score_by_chunk[c.chunk_id]:.2f}{source}")


if __name__ == "__main__":
    main()
