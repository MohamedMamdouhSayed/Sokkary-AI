"""
Labeled evaluation set — the "15-20 labeled clinical test questions" from
the proposal's Day 2 deliverable (Measured Baseline & Precision@K).

Each case says which source document the answer SHOULD be grounded in, so
eval_runner.py can score pass/fail automatically without a human reading
every answer. This is deliberately simple (document-level, not exact-chunk
matching) — good enough to catch "wildly retrieving the wrong PDF" or
"the Arabic query silently found nothing" regressions, which is the
failure mode that actually bit us earlier in this project (mock vs. real
embedder index mismatch).

`expected_document` can be a single filename stem, a list of acceptable
stems (for genuinely ambiguous queries), or omitted for out_of_scope cases
where NO citation is the correct behavior.

Every question here is grounded either in text this project has actually
seen in full (WHO_HEARTS_D_Type2.pdf) or in citations already observed
from Who_Diabetes_Insulin_Medicines.pdf during earlier manual testing in
this project — nothing here is guessed.

Add NICE-based questions here once the NICE PDFs are in data/raw/ —
same format, no other file needs to change.
"""

EVAL_SET = [
    # --- direct: WHO_HEARTS_D_Type2.pdf ---
    {
        "id": "q01",
        "query": "What are the symptoms of diabetes?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q02",
        "query": "What is the diagnostic criteria for diabetes?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q03",
        "query": "How is hypoglycemia managed?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q04",
        "query": "What are the symptoms of hypoglycemia?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q05",
        "query": "أعراض هبوط السكر",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q06",
        "query": "What is diabetic ketoacidosis?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q07",
        "query": "When should a patient with diabetes be referred urgently to a higher level of care?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q08",
        "query": "How is the risk of diabetic foot problems assessed?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q09",
        "query": "What is the target HbA1c for glycaemic control?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q10",
        "query": "What is metformin contraindicated in?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q11",
        "query": "How should severe hypoglycemia be treated if the patient is unconscious?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q12",
        "query": "What blood pressure target should people with diabetes aim for?",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    {
        "id": "q13",
        "query": "ما هي مضاعفات مرض السكري الحادة",
        "expected_document": "WHO_HEARTS_D_Type2",
        "category": "direct",
    },
    # --- direct: Who_Diabetes_Insulin_Medicines.pdf ---
    {
        "id": "q14",
        "query": "recommendations for oral hypoglycaemic agents as second-line treatment",
        "expected_document": "Who_Diabetes_Insulin_Medicines",
        "category": "direct",
    },
    {
        "id": "q15",
        "query": "insulin glargine versus human insulin",
        "expected_document": "Who_Diabetes_Insulin_Medicines",
        "category": "direct",
    },
    # --- ambiguous: plausibly either document ---
    {
        "id": "q16",
        "query": "insulin dosing protocol for type 2 diabetes",
        "expected_document": ["WHO_HEARTS_D_Type2", "Who_Diabetes_Insulin_Medicines"],
        "category": "ambiguous",
    },
    # --- out of scope: should refuse, not hallucinate ---
    {
        "id": "q17",
        "query": "What are the best restaurants in Cairo?",
        "category": "out_of_scope",
    },
    {
        "id": "q18",
        "query": "ما هي أفضل مطاعم في القاهرة",
        "category": "out_of_scope",
    },
    {
        "id": "q19",
        "query": "What is the weather like today?",
        "category": "out_of_scope",
    },
]
