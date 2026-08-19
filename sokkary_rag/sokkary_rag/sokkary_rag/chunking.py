"""
Stage 0(.5): Section-aware chunking + Metadata.

Detects heading-like lines within each page's raw text (before newline
collapsing) and chunks separately within each detected section, so
`Chunk.section_title` is populated for real — this is what lets citations
read as "document + section + page + chunk_id" instead of just
"document + page". The heading heuristic is intentionally simple and will
need retuning per real WHO/NICE PDF formatting (their heading styles
differ) — that tuning happens once real guideline PDFs are in data/raw/.
"""

import re
from typing import Dict, List, Optional, Tuple

from .ingestion import clean_text
from .schemas import Chunk
from .document_classifier import (
    classify_document,
    classify_organization,
    detect_document_language,
    extract_publication_year,
    extract_keywords,
)

_ENDS_LIKE_SENTENCE = (".", ",", ";", ":")


def infer_diabetes_type(document_name: str) -> Optional[str]:
    """Best-effort, filename-based diabetes_type tag applied to every chunk
    from a given source PDF — a document-level heuristic, not a per-chunk
    classification. Most clinical guideline PDFs are written entirely about
    one diabetes type (like WHO_HEARTS_D_Type2.pdf), so tagging at the
    source level is honest and free — no NLP needed. Returns None (applies
    to every patient type, never filtered out) when the filename gives no
    signal, rather than guessing. Rename/re-tag files that don't follow
    this convention instead of fighting the heuristic."""
    name = document_name.lower()
    # Enhanced patterns for Type 2 diabetes
    if "type_2" in name or "type2" in name or "type-2" in name:
        return "Type_2"
    if "t2dm" in name or "t2" in name:
        return "Type_2"
    # Enhanced patterns for Type 1 diabetes
    if "type_1" in name or "type1" in name or "type-1" in name:
        return "Type_1"
    if "t1dm" in name or "t1" in name:
        return "Type_1"
    # Check for insulin/medicines documents (often cover both types)
    if "insulin" in name or "medicines" in name or "medication" in name:
        # Default to Type_2 as it's more common, but could be None
        # to include both types in results
        return "Type_2"  # Conservative default for hackathon
    return None


def _looks_like_heading(line: str) -> bool:
    line = line.strip()
    if not line or len(line) > 90:
        return False
    if line.endswith(_ENDS_LIKE_SENTENCE):
        return False
    words = line.split()
    if not words or len(words) > 12:
        return False
    cap_words = sum(1 for w in words if w[:1].isupper())
    return cap_words >= max(1, len(words) - 2)


def split_into_sections(raw_text: str, seen_headings: Optional[Dict[str, int]] = None) -> List[Tuple[str, str]]:
    """Splits one page's raw text into [(section_title, body_text), ...].
    Falls back to a single untitled section if no heading-like line is
    found, so it degrades gracefully rather than dropping content.

    `seen_headings` (shared across the whole document by the caller) lets
    this recognize generic recurring table-column headers — e.g. "Remarks"
    or "References" printed at the top of a different table on nearly
    every page — and stop treating them as real section boundaries after
    they've shown up a few times. A genuine section title normally appears
    once (or twice, if referenced back); a table-column header repeats
    across many pages with identical text."""
    if seen_headings is None:
        seen_headings = {}

    HEADING_REPEAT_LIMIT = 2

    lines = raw_text.split("\n")
    sections: List[Tuple[str, str]] = []
    current_title = ""
    current_lines: List[str] = []

    for line in lines:
        stripped = line.strip()
        is_heading = _looks_like_heading(line)

        if is_heading:
            seen_headings[stripped] = seen_headings.get(stripped, 0) + 1
            if seen_headings[stripped] > HEADING_REPEAT_LIMIT:
                # Seen this exact "heading" too many times already —
                # treat it as a recurring table/column label, not a
                # real section boundary. Keep it as body text instead.
                is_heading = False

        if is_heading:
            if current_lines:
                sections.append((current_title, " ".join(current_lines)))
            current_title = stripped
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_title, " ".join(current_lines)))

    return sections or [("", raw_text)]


def chunk_document(
    pages: List[Tuple[int, str]],
    document_name: str,
    source_url: str = "",
    chunk_words: int = 120,
    overlap_words: int = 20,
    diabetes_type="auto",
    enable_classification: bool = True,
) -> List[Chunk]:
    """`diabetes_type="auto"` (the default) infers the tag from the
    filename via infer_diabetes_type(). Pass an explicit "Type_1" /
    "Type_2" / None to override — e.g. once NICE PDFs arrive with
    filenames that don't follow the Type1/Type2 naming convention.
    
    `enable_classification=True` (the default) enables automatic
    document classification for category, organization, language, etc.
    Set to False for faster processing if classification is not needed."""
    if diabetes_type == "auto":
        diabetes_type = infer_diabetes_type(document_name)

    # Collect full document text for classification
    full_document_text = ""
    for page_number, raw_text in pages:
        full_document_text += raw_text + "\n"
    
    # Classify document once
    category = None
    organization = None
    language = None
    publication_year = None
    
    if enable_classification:
        category = classify_document(document_name, full_document_text)
        organization = classify_organization(document_name, full_document_text)
        language = detect_document_language(full_document_text)
        publication_year = extract_publication_year(document_name, full_document_text)

    chunks: List[Chunk] = []
    counter = 0
    if chunk_words <= 0 or overlap_words < 0 or overlap_words >= chunk_words:
        raise ValueError("chunk_words must be positive and overlap_words must be between 0 and chunk_words - 1")

    seen_headings: Dict[str, int] = {}

    for page_number, raw_text in pages:
        if not raw_text or not raw_text.strip():
            continue

        for section_title, section_raw in split_into_sections(raw_text, seen_headings):
            text = clean_text(section_raw)
            if not text:
                continue

            words = text.split(" ")
            start = 0
            while start < len(words):
                end = min(start + chunk_words, len(words))
                chunk_body = " ".join(words[start:end])
                
                # Skip very small chunks (< 50 characters) unless it's the only chunk
                # This filters out standalone headings and fragments
                if len(chunk_body) < 50 and (start > 0 or end < len(words)):
                    start = end - overlap_words
                    continue
                
                counter += 1
                chunk_id = f"{document_name}_p{page_number}_c{counter:03d}"

                # Extract keywords for this chunk
                keywords = extract_keywords(chunk_body) if enable_classification else []

                chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        text=chunk_body,
                        document_name=document_name,
                        page_number=page_number,
                        section_title=section_title,
                        source_url=source_url,
                        diabetes_type=diabetes_type,
                        category=category,
                        disease="Diabetes",  # Default disease for all chunks
                        organization=organization,
                        language=language,
                        publication_year=publication_year,
                        keywords=keywords,
                    )
                )

                if end == len(words):
                    break
                start = end - overlap_words

    return chunks
