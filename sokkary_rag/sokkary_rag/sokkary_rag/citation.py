from typing import List, Tuple

from .schemas import Chunk, Citation


def build_citations(retrieved: List[Tuple[Chunk, float]]) -> List[Citation]:
    """Citations are deterministically derived from chunk metadata —
    never generated from model memory, per the proposal's grounding rule."""
    return [
        Citation(
            document_name=chunk.document_name,
            section_title=chunk.section_title,
            page_number=chunk.page_number,
            chunk_id=chunk.chunk_id,
            source_url=chunk.source_url,
        )
        for chunk, _ in retrieved
    ]
