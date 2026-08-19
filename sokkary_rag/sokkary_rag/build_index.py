"""
Ingestion CLI: scans data/raw/*.pdf and runs extraction -> cleaning ->
section-aware chunking -> metadata -> embeddings -> ChromaDB indexing.

Usage:
    python build_index.py
        # scans data/raw/, mock embedder + in-memory store (offline-safe)

    SOKKARY_EMBEDDER=bge python build_index.py
        # real BGE-M3 embedder, still in-memory store

    python build_index.py
        # default production stack: BGE-M3 + persistent ChromaDB
"""

import argparse
import glob
import os
import sys
import logging
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from sokkary_rag.ingestion import (
    extract_pdf_pages,
    is_duplicate_pdf,
    mark_pdf_processed,
    is_duplicate_chunk,
    mark_chunk_processed,
    reset_duplicate_tracking,
)
from sokkary_rag.chunking import chunk_document
from sokkary_rag.vectorstore import ChromaVectorStore, InMemoryVectorStore
from sokkary_rag.config import build_components

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/raw", help="Folder of PDFs to ingest")
    parser.add_argument(
        "--index-path",
        default="data/index/store.pkl",
        help="Legacy in-memory index path (only used with SOKKARY_VECTORSTORE=memory)",
    )
    parser.add_argument("--append", action="store_true", help="Keep existing ChromaDB documents instead of rebuilding the collection.")
    parser.add_argument("--skip-duplicates", action="store_true", help="Skip duplicate PDFs and chunks during ingestion.")
    parser.add_argument("--reset-tracking", action="store_true", help="Reset duplicate tracking before ingestion.")
    args = parser.parse_args()

    logger.info(f"Starting indexing process from {args.input}/")
    start_time = time.time()

    # Reset duplicate tracking if requested
    if args.reset_tracking:
        reset_duplicate_tracking()
        logger.info("Duplicate tracking reset.")

    pdf_paths = sorted(glob.glob(os.path.join(args.input, "*.pdf")))
    if not pdf_paths:
        logger.warning(f"No PDFs found in {args.input}/ — drop guideline PDFs there first.")
        print(f"No PDFs found in {args.input}/ — drop guideline PDFs there first.")
        return

    logger.info(f"Found {len(pdf_paths)} PDF(s) to process")
    logger.info(f"Building RAG components...")
    embedder, vectorstore, _ = build_components()

    all_chunks = []
    skipped_pdfs = 0
    skipped_chunks = 0
    
    for pdf_path in pdf_paths:
        document_name = os.path.splitext(os.path.basename(pdf_path))[0]
        
        # Check for duplicate PDF
        if args.skip_duplicates and is_duplicate_pdf(pdf_path):
            logger.info(f"Skipping duplicate PDF: {document_name}")
            skipped_pdfs += 1
            continue
        
        logger.info(f"Processing {document_name}...")
        pages = extract_pdf_pages(pdf_path)  # page_number preserved here, 1-indexed
        chunks = chunk_document(pages, document_name=document_name, source_url=pdf_path)
        
        # Filter duplicate chunks
        filtered_chunks = []
        for chunk in chunks:
            if args.skip_duplicates:
                is_dup, existing_id = is_duplicate_chunk(chunk.text)
                if is_dup:
                    skipped_chunks += 1
                    logger.debug(f"Skipping duplicate chunk: {chunk.chunk_id} (duplicate of {existing_id})")
                    continue
                mark_chunk_processed(chunk.text, chunk.chunk_id)
            filtered_chunks.append(chunk)
        
        # Mark PDF as processed
        if args.skip_duplicates:
            mark_pdf_processed(pdf_path)
        
        print(f"{document_name}: {len(pages)} pages -> {len(filtered_chunks)} chunks (skipped {len(chunks) - len(filtered_chunks)} duplicates)")
        logger.info(f"{document_name}: {len(pages)} pages -> {len(filtered_chunks)} chunks (skipped {len(chunks) - len(filtered_chunks)} duplicates)")
        all_chunks.extend(filtered_chunks)

    logger.info(f"Total chunks to embed: {len(all_chunks)}")
    print(f"Skipped {skipped_pdfs} duplicate PDFs and {skipped_chunks} duplicate chunks.")
    
    if not all_chunks:
        logger.warning("No chunks to embed after duplicate filtering.")
        print("No chunks to embed after duplicate filtering.")
        return
    
    print(f"\nEmbedding {len(all_chunks)} chunks...")
    embedding_start = time.time()
    vectors = embedder.embed([c.text for c in all_chunks])
    embedding_time = time.time() - embedding_start
    logger.info(f"Embedding completed in {embedding_time:.2f}s ({embedding_time/len(all_chunks)*1000:.2f}ms per chunk)")

    if isinstance(vectorstore, ChromaVectorStore) and not args.append:
        logger.info("Clearing existing ChromaDB collection...")
        vectorstore.clear()
    
    logger.info("Adding chunks to vectorstore...")
    vectorstore.add(all_chunks, vectors)

    if isinstance(vectorstore, InMemoryVectorStore):
        os.makedirs(os.path.dirname(args.index_path), exist_ok=True)
        vectorstore.save(args.index_path)
        print(f"Saved in-memory index -> {args.index_path}")
        logger.info(f"Saved in-memory index -> {args.index_path}")
    else:
        print("Indexed directly into persistent ChromaDB.")
        logger.info("Indexed directly into persistent ChromaDB.")

    total_time = time.time() - start_time
    logger.info(f"Indexing completed in {total_time:.2f}s")
    print(f"\nTotal indexing time: {total_time:.2f}s")


if __name__ == "__main__":
    main()
