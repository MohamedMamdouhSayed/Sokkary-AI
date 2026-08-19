"""
Deterministic language detection — Arabic vs English vs Egyptian Arabic.

Deliberately NOT an LLM call and NOT a third-party langdetect-style library:
- No extra dependency, no network, no model download.
- Deterministic and auditable, matching how the rest of the safety/routing
  logic in this project works (Hard Dosage Safety, refusal logic) — a
  language-selection bug should be as traceable as any other routing bug,
  not "the LLM felt like switching languages".
- Works fine at the granularity this needs (Arabic vs English), which a
  general-purpose language-ID library is overkill for.

This only decides RESPONSE LANGUAGE. It never touches retrieval — the
same multilingual embeddings, the same retrieved evidence, regardless of
which language wins here. Only the final generation prompt changes.
"""

import re

_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
_LATIN_RE = re.compile(r"[A-Za-z]")

# Egyptian Arabic dialect markers (common words/phrases)
_EGYPTIAN_MARKERS = {
    # Common Egyptian words
    "عايز", "عايزة", "عيز", "بص", "يا سلام", "يا ريس", "يا زميلي",
    "مش", "مفيش", "مفيش", "هنجيب", "هنجيبك", "هنجيبها",
    "قولولي", "قولي", "قولي", "هو", "هي", "دي", "ده",
    "انتو", "انتي", "احنا", "هم", "هن", "هتنفع", "هتنفع",
    "بص يا", "يا بطل", "يا سيدي", "يا ست", "يا رجل",
    # Common Egyptian phrases
    "ايه", "ايه اللي", "ايه ده", "ايه اللي ده",
    "ازاي", "نخليك", "نخليك في حالك", "نخليك في حالك",
    "بجد", "بجد يا", "بجد يا ريس",
    "والله", "والله يا", "والله يا زميلي",
    "يا أخي", "يا أختي", "يا بني", "يا بنتي",
    # Egyptian question words
    "ليه", "على لي", "على ليه", "على إيه",
    "مين", "مين اللي", "مين ده",
    "إيه", "إيه اللي", "إيه ده",
    "ازاي", "أزاي", "أزاي أعمل",
    # Egyptian negation
    "مش", "ممش", "ممشك", "ممشك",
    "مفيش", "مفيش حاجة", "مفيش حاجة",
    # Egyptian future
    "هعمل", "هعمل إيه", "هعمل كده",
    "هروح", "هروح فين", "هروح لفي",
    "هيجي", "هيجي منين", "هيجي لفي",
}

# Below this many total letters, the ratio is too noisy to trust (e.g. a
# bare number like "65", or a two-letter reply) — treat as no signal.
MIN_LETTERS_FOR_SIGNAL = 3


def detect_egyptian_dialect(text: str) -> bool:
    """Detect if Arabic text contains Egyptian dialect markers.
    
    Returns True if Egyptian dialect markers are detected, False otherwise.
    This is a heuristic detection - not perfect but good enough for
    distinguishing Egyptian Arabic from Modern Standard Arabic.
    """
    text_lower = text.lower()
    # Check for Egyptian markers
    marker_count = sum(1 for marker in _EGYPTIAN_MARKERS if marker in text_lower)
    return marker_count >= 2  # Require at least 2 markers for confidence


def detect_query_language(text: str):
    """Returns "ar", "ar-eg", "en", or None (no reliable signal).
    
    - "en": English
    - "ar": Modern Standard Arabic
    - "ar-eg": Egyptian Arabic
    - None: No reliable signal (caller should fall back to profile language)
    
    Mixed-language input is resolved by whichever script has more letters,
    i.e. the dominant language, per the product decision — not a 50/50 tie-break.
    """
    arabic_count = len(_ARABIC_RE.findall(text))
    latin_count = len(_LATIN_RE.findall(text))

    if arabic_count + latin_count < MIN_LETTERS_FOR_SIGNAL:
        return None

    if arabic_count == latin_count:
        return None  # genuine tie — no dominant language, defer to profile

    if arabic_count > latin_count:
        # Arabic detected - check for Egyptian dialect
        if detect_egyptian_dialect(text):
            return "ar-eg"
        return "ar"
    
    return "en"


def resolve_response_language(query: str, profile_language: str) -> str:
    """The actual decision point: query language wins when it's detectable,
    profile language is the fallback otherwise. `profile_language` is
    expected in the PatientProfile.language shape (e.g. "ar-EG", "en") —
    normalized down to "ar"/"en"/"ar-eg" here so callers don't have to."""
    detected = detect_query_language(query)
    if detected is not None:
        return detected

    if profile_language:
        profile_lower = profile_language.lower()
        if "eg" in profile_lower or "egyptian" in profile_lower:
            return "ar-eg"
        if profile_lower.startswith("ar"):
            return "ar"
        if profile_lower.startswith("en"):
            return "en"
    
    return "en"  # Default to English
