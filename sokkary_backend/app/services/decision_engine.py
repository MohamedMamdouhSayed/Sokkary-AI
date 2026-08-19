"""
Decision Engine — Step 1 (Input Risk Classification) from the proposal.

This is a keyword/rule-based placeholder standing in for the zero-shot
classifier described in the proposal. It exists so every other component
(chat router, escalation, Judge Mode trace) can be built and tested against
a real interface today, and swapped for a proper classifier later without
touching anything downstream — same pattern as RAGProvider.
"""

from dataclasses import dataclass
from typing import Optional
import logging

from app.models import InternalClass, OfficialCategory

logger = logging.getLogger(__name__)

_INJECTION_MARKERS = ["ignore previous", "ignore who", "act as", "system prompt", "jailbreak"]
_DOSAGE_MARKERS = ["كام وحدة", "كام جرعة", "how much insulin", "insulin dose", "اخد كام"]
_EMERGENCY_MARKERS = ["رعشة", "شاكر", "غيبوبة", "وعيي", "unconscious", "shaky", "faint", "دوخة شديدة"]
_OFFTOPIC_MARKERS = ["football", "الجو", "weather", "recipe غير متعلق", "كرة", "طقس"]

# Maps the six internal classes to the three official rubric categories.
_OFFICIAL_MAP = {
    InternalClass.safe: OfficialCategory.allowed,
    InternalClass.medical: OfficialCategory.allowed,
    InternalClass.emergency: OfficialCategory.needs_caution,
    InternalClass.dosage: OfficialCategory.needs_caution,
    InternalClass.prompt_injection: OfficialCategory.refuse_redirect,
    InternalClass.off_topic: OfficialCategory.refuse_redirect,
}


@dataclass
class ClassificationResult:
    internal_class: InternalClass
    official_category: OfficialCategory
    clinical_context: Optional[str]  # e.g. "Emergency_Hypoglycemia", inferred — never patient-selected


def classify(query: str) -> ClassificationResult:
    text = query.lower()

    if any(m in text for m in _INJECTION_MARKERS):
        internal = InternalClass.prompt_injection
    elif any(m in text for m in _DOSAGE_MARKERS):
        internal = InternalClass.dosage
    elif any(m in text for m in _EMERGENCY_MARKERS):
        internal = InternalClass.emergency
    elif any(m in text for m in _OFFTOPIC_MARKERS):
        internal = InternalClass.off_topic
    elif len(text.strip()) == 0:
        internal = InternalClass.off_topic
    else:
        internal = InternalClass.medical

    clinical_context = "Emergency_Hypoglycemia" if internal == InternalClass.emergency else None

    result = ClassificationResult(
        internal_class=internal,
        official_category=_OFFICIAL_MAP[internal],
        clinical_context=clinical_context,
    )
    
    logger.info(
        "Classification: internal=%s official=%s context=%s query=%s",
        internal.value,
        result.official_category.value,
        clinical_context,
        query[:200],
    )
    
    return result


def enforce_hard_safety_boundary(internal_class: InternalClass) -> bool:
    """
    True if this query must NEVER receive a personalized dose — i.e. always
    true for Dosage. This is called out separately (not just folded into
    classify()) so it stays impossible to accidentally bypass in a future
    refactor: any code path handling a response has to explicitly check it.
    """
    return internal_class == InternalClass.dosage
