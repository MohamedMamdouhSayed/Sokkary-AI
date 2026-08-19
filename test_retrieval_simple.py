import os
import sys

RAG_PATH = os.path.join(os.path.dirname(__file__), "sokkary_rag", "sokkary_rag")
sys.path.insert(0, RAG_PATH)

# Use the correct ChromaDB path (same as backend uses)
# Backend uses: ../../sokkary_rag/sokkary_rag/data/chroma relative to backend
# From root: sokkary_rag/sokkary_rag/data/chroma
os.environ["SOKKARY_CHROMA_PATH"] = os.path.join(os.path.dirname(__file__), "sokkary_rag", "sokkary_rag", "data", "chroma")

from sokkary_rag.config import build_components

print("=== RAG RETRIEVAL TEST ===")
print(f"RAG Path: {RAG_PATH}")
print(f"Chroma Path: {os.environ.get('SOKKARY_CHROMA_PATH')}")

embedder, vectorstore, llm = build_components()

print(f"\nComponents:")
print(f"  Embedder: {type(embedder).__name__}")
print(f"  VectorStore: {type(vectorstore).__name__}")
print(f"  LLM: {type(llm).__name__}")

if hasattr(vectorstore, 'collection'):
    print(f"  Collection: {vectorstore.collection.name}")
    print(f"  Count: {vectorstore.collection.count()}")

query = "What is diabetes?"
print(f"\nQuery: {query}")

# Embed query
query_vector = embedder.embed([query])[0]
print(f"Query vector shape: {query_vector.shape}")

# Search
results = vectorstore.search(query_vector, top_k=3)
print(f"\nRetrieved {len(results)} chunks:")

for i, (chunk, score) in enumerate(results):
    print(f"\n  [{i+1}] Score: {score:.4f}")
    print(f"      ID: {chunk.chunk_id}")
    print(f"      Document: {chunk.document_name}")
    print(f"      Page: {chunk.page_number}")
    print(f"      Section: {chunk.section_title}")
    print(f"      Text: {chunk.text[:100]}...")

print("\n=== TEST COMPLETE ===")
