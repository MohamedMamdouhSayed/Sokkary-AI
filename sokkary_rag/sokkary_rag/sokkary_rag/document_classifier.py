"""
Document Classification for Knowledge Base Organization.

Automatically classifies documents into categories based on content analysis.
This enables better filtering, retrieval precision, and user experience.
"""

import re
from typing import Optional, List
from .schemas import Chunk


# Medical categories for diabetes knowledge base
CATEGORIES = {
    "Diagnosis": [
        "diagnos", "diabetes diagnos", "diagnostic criteria", "screening",
        "hba1c", "fasting glucose", "oral glucose tolerance", "ogtt",
        "random glucose", "prediabetes", "impaired fasting", "impaired glucose",
        "تشخيص", "معايير التشخيص", "فحص السكر", "سكر صائم", "تحمل الجلوكوز"
    ],
    "Type_1_Diabetes": [
        "type 1", "type 1 diabetes", "t1dm", "t1", "juvenile",
        "insulin-dependent", "autoimmune", "beta cell destruction",
        "النوع الأول", "سكر الأطفال", "اعتماد على الأنسولين", "مناعة ذاتية"
    ],
    "Type_2_Diabetes": [
        "type 2", "type 2 diabetes", "t2dm", "t2", "adult-onset",
        "insulin resistance", "non-insulin dependent", "metabolic syndrome",
        "النوع الثاني", "سكر البالغين", "مقاومة الأنسولين", "متلازمة التمثيل الغذائي"
    ],
    "Prediabetes": [
        "prediabetes", "impaired fasting glucose", "impaired glucose tolerance",
        "borderline diabetes", "at risk", "pre-diabetic",
        "ما قبل السكر", "سكر الحدودي", "مخاطر", "ضعف سكر الصائم"
    ],
    "Gestational_Diabetes": [
        "gestational", "pregnancy", "pregnant", "maternal", "fetal",
        "gdm", "gestational diabetes mellitus",
        "سكر الحمل", "الحوامل", "أمومة", "جنين"
    ],
    "Insulin": [
        "insulin", "injection", "inject", "basal", "bolus", "rapid-acting",
        "long-acting", "intermediate", "premixed", "analog", "human insulin",
        "انسولين", "حقن", "حقنة", "قاعدة", "مفعول سريع", "مفعول طويل"
    ],
    "Medication": [
        "medication", "medicine", "drug", "oral medication", "oral agent",
        "metformin", "sulfonylurea", "dpp-4", "sglt2", "glp-1", "thiazolidinedione",
        "دواء", "علاج", "ميتفورمين", "سلفونيليوريا", "دواء فموي"
    ],
    "Nutrition": [
        "nutrition", "diet", "dietary", "food", "eating", "meal", "carbohydrate",
        "protein", "fat", "fiber", "calorie", "glycemic index", "gi",
        "تغذية", "نظام غذائي", "طعام", "أكل", "وجبة", "كربوهيدرات", "بروتين", "دهون"
    ],
    "Exercise": [
        "exercise", "physical activity", "activity", "fitness", "workout",
        "aerobic", "resistance", "walking", "running", "sport",
        "تمرين", "نشاط بدني", "لياقة", "رياضة", "مشي", "جري"
    ],
    "Hypoglycemia": [
        "hypoglycemia", "low blood sugar", "low glucose", "hypoglycemic",
        "hypoglycaemia", "below 70", "low bg", "hypo",
        "انخفاض السكر", "سكر منخفض", "جلوكوز منخفض", "هيبوجليسيميا"
    ],
    "Hyperglycemia": [
        "hyperglycemia", "high blood sugar", "high glucose", "hyperglycemic",
        "hyperglycaemia", "high bg", "hyper", "elevated glucose",
        "ارتفاع السكر", "سكر مرتفع", "جلوكوز مرتفع", "هايبرجليسيميا"
    ],
    "DKA": [
        "diabetic ketoacidosis", "dka", "ketoacidosis", "ketones", "ketone",
        "acidosis", "ketogenic", "ketone bodies",
        "حماض كيتوني", "سكر حاد", "كيتونات", "حماض"
    ],
    "HHS": [
        "hyperosmolar hyperglycemic state", "hhs", "hyperosmolar",
        "hyperglycemic hyperosmolar", "hyperosmolar syndrome",
        "الحالة فرط التناضح", "فرط سكر الدم", "حالة فرط التناضح"
    ],
    "Neuropathy": [
        "neuropathy", "nerve damage", "peripheral neuropathy", "autonomic",
        "diabetic neuropathy", "nerve pain", "numbness", "tingling",
        "اعتلال عصبي", "ضرر عصبي", "اعتلال عصبي محيطي", "خدر", "تنميل"
    ],
    "Retinopathy": [
        "retinopathy", "diabetic retinopathy", "eye damage", "eye disease",
        "vision", "retina", "macular edema", "proliferative",
        "اعتلال الشبكية", "ضرر العين", "مرض العين", "رؤية", "شبكية"
    ],
    "Nephropathy": [
        "nephropathy", "kidney disease", "renal", "kidney damage",
        "diabetic nephropathy", "albuminuria", "proteinuria", "gfr",
        "اعتلال الكلى", "مرض الكلى", "كلوي", "ضرر الكلى", "ألبومينوريا"
    ],
    "Foot_Care": [
        "foot", "feet", "diabetic foot", "foot ulcer", "foot care",
        "podiatry", "amputation", "foot infection", "charcot",
        "قدم", "قدم السكري", "قرحة القدم", "عناية بالقدم", "بتر"
    ],
    "Pregnancy": [
        "pregnancy", "pregnant", "maternal", "fetal", "gestational",
        "preconception", "conception", "fertility",
        "حمل", "حوامل", "أمومة", "جنين", "ما قبل الحمل"
    ],
    "Children": [
        "pediatric", "children", "child", "adolescent", "teen", "youth",
        "school-age", "infant", "toddler",
        "أطفال", "طفل", "مراهق", "شباب", "رضيع"
    ],
    "Technology": [
        "technology", "device", "pump", "cgm", "continuous glucose monitor",
        "sensor", "insulin pump", "flash glucose", "freestyle libre", "dexcom",
        "تكنولوجيا", "جهاز", "مضخة", "مراقبة مستمرة", "مستشعر"
    ],
    "Complications": [
        "complication", "chronic complication", "acute complication",
        "long-term", "macrovascular", "microvascular",
        "مضاعفات", "مضاعفات مزمنة", "مضاعفات حادة", "وعائية كبيرة", "وعائية صغيرة"
    ],
    "Emergency": [
        "emergency", "urgent", "severe", "critical", "life-threatening",
        "unconscious", "seizure", "coma", "call 911", "hospital",
        "طوارئ", "عاجل", "شديد", "حرج", "غير واعي", "تشنج", "غيبوبة", "مستشفى"
    ],
    "Patient_Education": [
        "education", "self-management", "self-care", "lifestyle",
        "behavior", "adherence", "compliance", "coping", "psychosocial",
        "تعليم", "إدارة الذات", "رعاية الذات", "نمط الحياة", "سلوك", "التزام"
    ],
}


# Organizations for source tracking
ORGANIZATIONS = {
    "ADA": ["american diabetes association", "ada", "standards of care"],
    "WHO": ["world health organization", "who", "hearts"],
    "IDF": ["international diabetes federation", "idf", "diabetes atlas"],
    "NICE": ["national institute for health and care excellence", "nice", "guideline"],
    "CDC": ["centers for disease control", "cdc", "prevention"],
    "NIH": ["national institutes of health", "nih", "niddk", "national institute of diabetes"],
}


def classify_document(document_name: str, text: str) -> Optional[str]:
    """Classify a document into a category based on its content.
    
    Args:
        document_name: Name of the document (used for filename-based classification)
        text: Full text content of the document
    
    Returns:
        Category name or None if no category matches
    """
    text_lower = text.lower()
    document_name_lower = document_name.lower()
    
    # Score each category based on keyword matches
    category_scores = {}
    
    for category, keywords in CATEGORIES.items():
        score = 0
        # Check document name
        for keyword in keywords:
            if keyword in document_name_lower:
                score += 3  # Higher weight for filename matches
            if keyword in text_lower:
                score += 1
        category_scores[category] = score
    
    # Return category with highest score (if score > 0)
    if category_scores:
        best_category = max(category_scores, key=category_scores.get)
        if category_scores[best_category] > 0:
            return best_category
    
    return None


def classify_organization(document_name: str, text: str) -> Optional[str]:
    """Classify the organization that produced the document.
    
    Args:
        document_name: Name of the document
        text: Full text content of the document
    
    Returns:
        Organization name or None if no organization matches
    """
    text_lower = text.lower()
    document_name_lower = document_name.lower()
    
    for org, keywords in ORGANIZATIONS.items():
        for keyword in keywords:
            if keyword in document_name_lower or keyword in text_lower:
                return org
    
    return None


def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """Extract important medical keywords from text.
    
    Args:
        text: Text content
        max_keywords: Maximum number of keywords to extract
    
    Returns:
        List of keywords
    """
    # Simple keyword extraction based on medical terms
    text_lower = text.lower()
    keywords = []
    
    # Collect all medical terms from categories
    all_terms = set()
    for category_keywords in CATEGORIES.values():
        all_terms.update(category_keywords)
    
    # Find terms present in text
    for term in all_terms:
        if term in text_lower:
            keywords.append(term)
    
    # Return top keywords (by frequency or first N)
    return keywords[:max_keywords]


def extract_publication_year(document_name: str, text: str) -> Optional[int]:
    """Extract publication year from document name or text.
    
    Args:
        document_name: Name of the document
        text: Text content
    
    Returns:
        Year as integer or None if not found
    """
    # Look for 4-digit years in document name (e.g., "2025", "2026")
    year_match = re.search(r'\b(20[0-2][0-9])\b', document_name)
    if year_match:
        return int(year_match.group(1))
    
    # Look for years in text (first occurrence)
    year_match = re.search(r'\b(20[0-2][0-9])\b', text[:500])  # Check first 500 chars
    if year_match:
        return int(year_match.group(1))
    
    return None


def detect_document_language(text: str) -> Optional[str]:
    """Detect the primary language of a document.
    
    Args:
        text: Text content
    
    Returns:
        "en" for English, "ar" for Arabic, or None
    """
    arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
    latin_chars = len(re.findall(r'[A-Za-z]', text))
    
    if arabic_chars > latin_chars:
        return "ar"
    elif latin_chars > arabic_chars:
        return "en"
    
    return None


def enrich_chunk_metadata(chunk: Chunk, document_text: str) -> Chunk:
    """Enrich a chunk with additional metadata.
    
    Args:
        chunk: Chunk to enrich
        document_text: Full document text for context
    
    Returns:
        Chunk with enriched metadata
    """
    # Classify category
    if not chunk.category:
        chunk.category = classify_document(chunk.document_name, document_text)
    
    # Classify organization
    if not chunk.organization:
        chunk.organization = classify_organization(chunk.document_name, document_text)
    
    # Detect language
    if not chunk.language:
        chunk.language = detect_document_language(document_text)
    
    # Extract publication year
    if not chunk.publication_year:
        chunk.publication_year = extract_publication_year(chunk.document_name, document_text)
    
    # Extract keywords
    if not chunk.keywords:
        chunk.keywords = extract_keywords(chunk.text)
    
    return chunk
