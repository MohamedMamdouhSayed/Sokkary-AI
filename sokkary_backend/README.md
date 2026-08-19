# Sokkary Backend — FastAPI Skeleton

هيكل أولي شغّال بالكامل للـ Backend، مبني بحيث الـRAG الحقيقي (Qdrant +
BGE-M3 + Groq/Gemini) يركب مكان الـ Mock من غير ما تتغير أي حاجة في باقي
الكود أو في الـFrontend.

## التشغيل محلياً

```bash
python -m venv venv
source venv/bin/activate        # على ويندوز: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

السيرفر هيشتغل على `http://127.0.0.1:8000`، والتوثيق التفاعلي (Swagger)
على `http://127.0.0.1:8000/docs`.

## بنية المشروع

```
app/
  main.py              # نقطة الدخول + تركيب الـ routers
  config.py            # الإعدادات (secret key, DB url, confidence threshold)
  database.py          # SQLAlchemy engine + session
  models.py            # جداول قاعدة البيانات (User, PatientProfile, Message, ...)
  schemas.py           # Pydantic request/response models
  security.py          # JWT + password hashing
  deps.py              # get_current_user / require_role dependencies
  routers/
    auth.py            # /auth/register /auth/login /auth/me
    patients.py        # /patients/profile
    chat.py            # /chat/query — الـ pipeline الأساسي كله
    doctor.py           # /doctor/patients /doctor/escalations (read-only)
    caregiver.py        # /caregiver/add /caregiver/my-patients
    judge.py            # /judge/trace/{message_id} — لعرض الـpipeline live
  services/
    decision_engine.py  # التصنيف الست فئات + الـHard Safety Boundary
    rag_interface.py    # الـ interface اللي هيتربط بيه الـRAG الحقيقي
```

## نقطة الربط بالـ RAG الحقيقي

كل حاجة في الـchat router بتتكلم مع `RAGProvider` (في
`app/services/rag_interface.py`)، مش مع أي مكتبة retrieval مباشرة.

عشان تركّب الـRAG بتاعك:

1. اعمل class جديد وريث من `RAGProvider`
2. نفّذ `retrieve_and_generate()` بحيث يرجّع `RAGResult` بنفس الشكل
   (recommendation, supporting_evidence, citations, confidence, max_similarity)
3. غيّر سطر واحد بس في `get_rag_provider()` في نفس الملف

مفيش أي تعديل مطلوب في الـrouters ولا الـmodels ولا الـFrontend.

## الحالة الحالية (Mock)

الـ `MockRAGProvider` بيرجّع نتيجة ثابتة عشان تقدر تختبر كل الـendpoints
والـsafety routing والـJudge Mode trace من دلوقتي، من غير ما تستنى الـRAG
الحقيقي يخلص.

## اللي لسه محتاج شغل عليه

- استبدال `MockRAGProvider` بالـpipeline الحقيقي (Qdrant + embeddings + LLM)
- الـ unsupported-claim post-check (مذكور في الاقتراح، مش متنفذ في الهيكل ده)
- الـ evaluation script (Precision@K, Citation Accuracy) على الـtest set
- ربط الـ DoctorLink فعلياً وقت الـonboarding (دلوقتي الجدول موجود بس مفيش
  endpoint لعمل الربط — قرار مقصود لحد ما نتأكد شكل الـflow ده هيبقى إزاي
  في الـFrontend)
