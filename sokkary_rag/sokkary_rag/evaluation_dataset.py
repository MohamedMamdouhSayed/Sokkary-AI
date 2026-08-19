"""
Comprehensive Evaluation Dataset for Sokkary Medical RAG System.

This dataset contains 100+ evaluation questions covering:
- Diagnosis
- Type 1 Diabetes
- Type 2 Diabetes
- Prediabetes
- Gestational Diabetes
- Insulin
- Medication
- Nutrition
- Exercise
- Hypoglycemia
- Hyperglycemia
- Complications
- Foot Care
- Pregnancy
- Technology
- Emergency
- Arabic (MSA)
- Egyptian Arabic
"""

EVALUATION_QUESTIONS = {
    "Diagnosis": [
        "What are the diagnostic criteria for type 2 diabetes?",
        "How is diabetes diagnosed using HbA1c?",
        "What is the normal fasting blood glucose level?",
        "What is the oral glucose tolerance test?",
        "What are the symptoms of diabetes?",
        "What is prediabetes?",
        "How is prediabetes diagnosed?",
        "What is impaired fasting glucose?",
        "What is impaired glucose tolerance?",
        "What blood sugar level indicates diabetes?",
    ],
    "Type_1_Diabetes": [
        "What is type 1 diabetes?",
        "What causes type 1 diabetes?",
        "How is type 1 diabetes treated?",
        "What are the symptoms of type 1 diabetes?",
        "Can type 1 diabetes be prevented?",
        "What is the difference between type 1 and type 2 diabetes?",
        "How common is type 1 diabetes?",
        "What is autoimmune diabetes?",
        "What is juvenile diabetes?",
        "What are the complications of type 1 diabetes?",
    ],
    "Type_2_Diabetes": [
        "What is type 2 diabetes?",
        "What causes type 2 diabetes?",
        "How is type 2 diabetes treated?",
        "What are the risk factors for type 2 diabetes?",
        "Can type 2 diabetes be reversed?",
        "What is insulin resistance?",
        "What is metabolic syndrome?",
        "What are the symptoms of type 2 diabetes?",
        "How common is type 2 diabetes?",
        "What lifestyle changes help type 2 diabetes?",
    ],
    "Prediabetes": [
        "What is prediabetes?",
        "How is prediabetes diagnosed?",
        "Can prediabetes be reversed?",
        "What are the risk factors for prediabetes?",
        "What blood sugar levels indicate prediabetes?",
        "How can I prevent prediabetes from becoming diabetes?",
        "What is impaired fasting glucose?",
        "What is impaired glucose tolerance?",
        "What lifestyle changes help prediabetes?",
        "What medications are used for prediabetes?",
    ],
    "Gestational_Diabetes": [
        "What is gestational diabetes?",
        "How is gestational diabetes diagnosed?",
        "What are the risks of gestational diabetes?",
        "How is gestational diabetes treated?",
        "Does gestational diabetes go away after pregnancy?",
        "What are the symptoms of gestational diabetes?",
        "Who is at risk for gestational diabetes?",
        "How does gestational diabetes affect the baby?",
        "Can gestational diabetes be prevented?",
        "What is the target blood sugar for gestational diabetes?",
    ],
    "Insulin": [
        "What is insulin?",
        "How does insulin work?",
        "What are the types of insulin?",
        "What is rapid-acting insulin?",
        "What is long-acting insulin?",
        "What is basal insulin?",
        "What is bolus insulin?",
        "How is insulin injected?",
        "What are the side effects of insulin?",
        "What is insulin pump?",
    ],
    "Medication": [
        "What is metformin?",
        "How does metformin work?",
        "What are the side effects of metformin?",
        "What are sulfonylureas?",
        "What are DPP-4 inhibitors?",
        "What are SGLT2 inhibitors?",
        "What are GLP-1 agonists?",
        "What are thiazolidinediones?",
        "What oral medications are used for type 2 diabetes?",
        "How do diabetes medications work?",
    ],
    "Nutrition": [
        "What is a diabetic diet?",
        "What foods should diabetics avoid?",
        "What is the glycemic index?",
        "How many carbohydrates should a diabetic eat?",
        "What is a healthy diet for diabetes?",
        "What are the best foods for diabetics?",
        "How does fiber affect blood sugar?",
        "What is carbohydrate counting?",
        "What is the Mediterranean diet for diabetes?",
        "How does protein affect blood sugar?",
    ],
    "Exercise": [
        "How does exercise affect blood sugar?",
        "What is the best exercise for diabetics?",
        "How much should a diabetic exercise?",
        "Can exercise lower blood sugar too much?",
        "What precautions should diabetics take when exercising?",
        "Is walking good for diabetes?",
        "What is resistance training for diabetes?",
        "How does aerobic exercise help diabetes?",
        "Can exercise prevent type 2 diabetes?",
        "What is the recommended physical activity for diabetics?",
    ],
    "Hypoglycemia": [
        "What is hypoglycemia?",
        "What are the symptoms of low blood sugar?",
        "What causes hypoglycemia?",
        "How is hypoglycemia treated?",
        "What is severe hypoglycemia?",
        "What is the blood sugar level for hypoglycemia?",
        "How can I prevent hypoglycemia?",
        "What is the 15-15 rule for hypoglycemia?",
        "What are the dangers of hypoglycemia?",
        "What medications cause hypoglycemia?",
    ],
    "Hyperglycemia": [
        "What is hyperglycemia?",
        "What are the symptoms of high blood sugar?",
        "What causes hyperglycemia?",
        "How is hyperglycemia treated?",
        "What is the blood sugar level for hyperglycemia?",
        "How can I prevent hyperglycemia?",
        "What are the dangers of hyperglycemia?",
        "What is diabetic ketoacidosis?",
        "What is HHS?",
        "How does hyperglycemia affect the body?",
    ],
    "Complications": [
        "What are the complications of diabetes?",
        "What is diabetic neuropathy?",
        "What is diabetic retinopathy?",
        "What is diabetic nephropathy?",
        "What is diabetic foot?",
        "How does diabetes affect the heart?",
        "How does diabetes affect the kidneys?",
        "How does diabetes affect the eyes?",
        "How does diabetes affect the nerves?",
        "Can diabetes complications be prevented?",
    ],
    "Foot_Care": [
        "Why is foot care important for diabetics?",
        "How should diabetics care for their feet?",
        "What is a diabetic foot ulcer?",
        "What are the signs of foot problems in diabetics?",
        "How can diabetics prevent foot problems?",
        "What shoes should diabetics wear?",
        "When should a diabetic see a podiatrist?",
        "What is Charcot foot?",
        "How does diabetes affect foot healing?",
        "What are the warning signs of diabetic foot infection?",
    ],
    "Pregnancy": [
        "How does diabetes affect pregnancy?",
        "What is preconception care for diabetic women?",
        "What are the risks of diabetes in pregnancy?",
        "How should diabetes be managed during pregnancy?",
        "What is the target blood sugar during pregnancy?",
        "What medications are safe during pregnancy?",
        "How does pregnancy affect blood sugar?",
        "What is the risk of birth defects with diabetes?",
        "Can women with diabetes have healthy babies?",
        "What is postpartum care for diabetic mothers?",
    ],
    "Children": [
        "How is diabetes diagnosed in children?",
        "What are the symptoms of diabetes in children?",
        "How is type 1 diabetes treated in children?",
        "What is the target blood sugar for children?",
        "How does diabetes affect growth in children?",
        "Can children get type 2 diabetes?",
        "How can parents help children with diabetes?",
        "What is the school management of diabetes?",
        "What are the psychological effects of diabetes in children?",
        "How does puberty affect diabetes?",
    ],
    "Technology": [
        "What is continuous glucose monitoring (CGM)?",
        "How does a CGM work?",
        "What is an insulin pump?",
        "How does an insulin pump work?",
        "What is flash glucose monitoring?",
        "What is the difference between CGM and fingerstick testing?",
        "What are the benefits of diabetes technology?",
        "What are the costs of diabetes technology?",
        "Who should use diabetes technology?",
        "What is artificial pancreas?",
    ],
    "Emergency": [
        "When should I call emergency services for diabetes?",
        "What is a diabetic emergency?",
        "What should I do if someone with diabetes is unconscious?",
        "What are the signs of diabetic coma?",
        "What is DKA emergency?",
        "What is HHS emergency?",
        "How do I treat severe hypoglycemia?",
        "What should I do if blood sugar is very high?",
        "When is diabetes life-threatening?",
        "What is the emergency treatment for diabetes?",
    ],
    "Patient_Education": [
        "What is diabetes self-management?",
        "How can I learn about diabetes?",
        "What is diabetes education?",
        "How can I cope with diabetes?",
        "What is the psychological impact of diabetes?",
        "How can family support diabetes management?",
        "What are diabetes support groups?",
        "How can I stay motivated with diabetes management?",
        "What is diabetes burnout?",
        "How can I set diabetes management goals?",
    ],
    "Arabic_MSA": [
        "ما هو مرض السكري؟",
        "ما هي أعراض مرض السكري؟",
        "كيف يتم تشخيص مرض السكري؟",
        "ما هو السكر الطبيعي؟",
        "ما هو الأنسولين؟",
        "كيف يعمل الأنسولين؟",
        "ما هي أنواع الأنسولين؟",
        "ما هو الميتفورمين؟",
        "ما هي مضاعفات مرض السكري؟",
        "كيف يمكن الوقاية من مرض السكري؟",
    ],
    "Egyptian_Arabic": [
        "السكر إيه؟",
        "أعراض السكر إيه؟",
        "إزاي أعرف عندي سكر؟",
        "السكر الطبيعي كام؟",
        "الأنسولين إيه؟",
        "الأنسولين بيشتغل إزاي؟",
        "أنواع الأنسولين إيه؟",
        "الميتفورمين إيه؟",
        "مضاعفات السكر إيه؟",
        "إزاي أتجنب السكر؟",
    ],
}


def get_all_questions() -> list:
    """Get all evaluation questions as a flat list."""
    all_questions = []
    for category, questions in EVALUATION_QUESTIONS.items():
        for question in questions:
            all_questions.append({"question": question, "category": category})
    return all_questions


def get_questions_by_category(category: str) -> list:
    """Get questions for a specific category."""
    return EVALUATION_QUESTIONS.get(category, [])


def get_question_count() -> dict:
    """Get count of questions per category."""
    return {category: len(questions) for category, questions in EVALUATION_QUESTIONS.items()}


def get_total_question_count() -> int:
    """Get total number of questions."""
    return sum(len(questions) for questions in EVALUATION_QUESTIONS.values())


if __name__ == "__main__":
    print("=== Sokkary Medical RAG Evaluation Dataset ===")
    print(f"\nTotal Questions: {get_total_question_count()}")
    print("\nQuestions by Category:")
    for category, count in get_question_count().items():
        print(f"  {category}: {count}")
    
    print("\nSample Questions:")
    all_questions = get_all_questions()
    for i, q in enumerate(all_questions[:5], 1):
        print(f"  {i}. [{q['category']}] {q['question']}")
