"""
Stage 0: PDF Extraction + Cleaning + Duplicate Detection.

Uses pdfplumber (already available, no extra install needed). Swap to
PyMuPDF (fitz) later if you need faster extraction on large guideline PDFs
— same function signature, same output shape, so nothing downstream changes.
"""

import hashlib
import re
from pathlib import Path
from typing import List, Tuple, Set, Dict

import pdfplumber


# Global set to track processed PDF hashes for duplicate detection
_PROCESSED_PDF_HASHES: Set[str] = set()
# Global dict to track processed chunk hashes for duplicate detection
_PROCESSED_CHUNK_HASHES: Dict[str, str] = {}  # hash -> chunk_id


def compute_pdf_hash(pdf_path: str) -> str:
    """Compute SHA256 hash of PDF file for duplicate detection."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")
    
    sha256_hash = hashlib.sha256()
    with open(path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def compute_chunk_hash(chunk_text: str) -> str:
    """Compute SHA256 hash of chunk text for duplicate detection."""
    return hashlib.sha256(chunk_text.encode('utf-8')).hexdigest()


def is_duplicate_pdf(pdf_path: str) -> bool:
    """Check if PDF has already been processed."""
    pdf_hash = compute_pdf_hash(pdf_path)
    return pdf_hash in _PROCESSED_PDF_HASHES


def mark_pdf_processed(pdf_path: str):
    """Mark PDF as processed to prevent duplicate ingestion."""
    pdf_hash = compute_pdf_hash(pdf_path)
    _PROCESSED_PDF_HASHES.add(pdf_hash)


def is_duplicate_chunk(chunk_text: str) -> Tuple[bool, str]:
    """Check if chunk text has already been processed.
    
    Returns:
        (is_duplicate, existing_chunk_id) - if duplicate, returns existing chunk_id
    """
    chunk_hash = compute_chunk_hash(chunk_text)
    if chunk_hash in _PROCESSED_CHUNK_HASHES:
        return True, _PROCESSED_CHUNK_HASHES[chunk_hash]
    return False, ""


def mark_chunk_processed(chunk_text: str, chunk_id: str):
    """Mark chunk as processed to prevent duplicate ingestion."""
    chunk_hash = compute_chunk_hash(chunk_text)
    _PROCESSED_CHUNK_HASHES[chunk_hash] = chunk_id


def reset_duplicate_tracking():
    """Reset duplicate tracking (useful for full rebuilds)."""
    global _PROCESSED_PDF_HASHES, _PROCESSED_CHUNK_HASHES
    _PROCESSED_PDF_HASHES = set()
    _PROCESSED_CHUNK_HASHES = {}


def extract_pdf_pages(pdf_path: str) -> List[Tuple[int, str]]:
    """Returns [(page_number, raw_text), ...] — page_number is 1-indexed,
    exactly what ends up in Chunk.page_number and therefore in citations."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            pages.append((i, text))
    return pages


def clean_text(text: str) -> str:
    """Strips extraction artifacts: hyphenated line-wraps, repeated
    whitespace/newlines, and non-printable/glyph characters (checkbox
    icons, bullet-symbol placeholders, etc.) that pdfplumber sometimes
    pulls out of tables/form-field PDFs as raw Unicode private-use
    codepoints — these render as boxes or junk symbols, not real text.
    Header/footer stripping is guideline-specific and left as a TODO
    once more real WHO/NICE PDFs are ingested (running headers differ
    per document)."""
    text = re.sub(r"-\n", "", text)
    text = re.sub(r"\n+", " ", text)
    # Drop characters outside common printable ranges (keeps Latin,
    # Arabic, digits, standard punctuation; removes PUA/control/glyph junk).
    text = re.sub(
        r"[^\w\s\u0600-\u06FF.,;:!?()%°/\-]",
        " ",
        text,
    )
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()
