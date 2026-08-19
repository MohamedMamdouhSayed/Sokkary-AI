# Sokkary Frontend — v2 (full design spec)

React + Vite + Tailwind. مبني على الـ backend اللي في `sokkary_backend/`.
النسخة دي تطبيق كامل لمستند الـ design spec: نظام لغتين، dashboard shell،
onboarding متعدد الخطوات، وصفحات Home/Evidence/Profile الجديدة.

## التشغيل

```bash
npm install
npm run dev
```

هيفتح على `http://localhost:5173`. لازم الـ backend يكون شغال على
`http://127.0.0.1:8000` في نفس الوقت — الـ Vite dev server بيعمل proxy
تلقائي من `/api/*` للـ backend.

## Chat History (persistent, backend-tied)

- Old chats are **never** auto-deleted. Every conversation lives in the
  `conversations` table tied to the patient's account, not frontend state.
- Each chat gets a `title` set once from the first message (frozen after
  that), and `updated_at` drives sidebar ordering — most recently active
  chat first.
- **New Chat**: the "+" button in the sidebar (or in the Chat header once
  a conversation is open) navigates to `/chat` with no id — the next
  message sent creates a fresh conversation and the URL updates to
  `/chat/:conversationId`.
- **Opening an old chat**: clicking any title in the sidebar navigates to
  `/chat/:conversationId`, which fetches the full message history from
  `GET /chat/history/{id}` and renders it — a page refresh doesn't lose
  anything, because nothing was ever only in memory.
- New backend endpoint: `GET /chat/conversations` — list of the patient's
  conversations with `title`, `message_count`, `created_at`, `updated_at`.

**Scope note**: on mobile, the bottom nav's "Ask" always opens a *new*
chat — there's no chat-history drawer on small screens yet. The desktop
sidebar is the only place to browse old conversations for now.

## Patient Platform (Glucose Log, Meals, Trends, Patterns, Reminders, Reports, Care Team)

New sidebar sections, all backend-persisted (not frontend state), and
deliberately kept in their own backend module (`app/routers/tracking.py`)
that never imports from the RAG side of the codebase:

- **Glucose Log** (`/glucose`) — log a reading (value, type, note), see recent history
- **Meals** (`/meals`) — log a meal (description, carbs, type)
- **Trends** (`/trends`) — line chart (recharts) + average/in-range%/lows/highs over 7/14/30 days
- **Patterns** (`/patterns`) — a few rule-based, explainable insights over the last 14 days (e.g. "post-meal readings trending high"). Pure arithmetic over the patient's own numbers — **not** routed through the RAG/LLM, so no citations or safety classification apply to these; they're observations, not clinical guidance.
- **Reminders** (`/reminders`) — medication/glucose-check/appointment reminders with a daily "mark done" that feeds the adherence % in Reports
- **Reports** (`/reports`) — one screen combining Trends + Patterns + escalation counts + adherence %. This is the only place that reads across both halves of the architecture (Patient Platform data + RAG-derived escalation history) — still doesn't reach into RAG internals, just the already-persisted `EscalationEvent` rows.
- **Care Team** (`/care-team`) — connect a doctor by email (simplified, no approval handshake — documented scope cut below) and manage the Care Circle (reuses the existing `/caregiver/add` endpoint, which had a working API but no UI until now)

**Doctor side**: clicking a linked patient in the Doctor Dashboard now opens
`/doctor/patients/:id`, a read-only view built from the exact same report
builder the patient sees — doctor and patient always see the same numbers.

### Scope decisions worth knowing about

- **Doctor connection has no approval step.** Entering a doctor's email
  links immediately if that email belongs to a registered doctor account.
  A real deployment needs the doctor to confirm the link first — this was
  cut to keep the hackathon MVP moving; the `DoctorLink` table already
  supports adding a `status` column for that later without a schema
  rewrite.
- **Reminders have no push notifications.** "Mark done" is a manual daily
  check-in the patient does inside the app; there's no OS-level or email
  reminder firing at the scheduled time.
- **Adherence % is an approximation**: `completed logs in the last 7 days`
  ÷ `(active reminders × 7)`. It doesn't distinguish "reminder was created
  mid-week" from "reminder existed the whole week," so a newly-created
  reminder will show a lower adherence % than it deserves for its first
  few days.

## What's in v2 (full design spec)


- **نظام لغتين حقيقي**: إنجليزي افتراضي، عربي مصري اختياري من Profile،
  بيتحفظ في `localStorage` وبيتزامن مع `preferred_language` في الباك إند.
  الاتجاه (RTL/LTR) بيتغيّر تلقائي مع اللغة.
- **٤ حالات أمان بصرية منفصلة** بدل التلاتة القدام: Allowed (أخضر)،
  Needs Caution (برتقالي)، Emergency (أحمر — منفصل بصرياً عن أي
  Needs_Caution تانية)، Refused (رمادي محايد). المنطق في
  `src/components/SafetyBadge.jsx` بيفرّق بينهم بناءً على
  `internal_class` مش بس `official_category`.
- **Dashboard shell**: `Sidebar` للديسكتوب، `BottomNav` للموبايل، بدل
  النافبار البسيط القديم.
- **Onboarding كـ wizard**: ٥ خطوات منفصلة (Welcome → Diabetes Type →
  Age Group → Treatment → Language → Ready) بدل فورم واحد.
- **صفحات جديدة**: `Home` (dashboard)، `Evidence` (مكتبة أدلة + viewer)،
  `Profile` (بتبديل اللغة).
- **الشات اتقسّم لبطاقات منفصلة**: Recommendation / Supporting Evidence /
  Citation / Confidence & Safety، بدل بطاقة واحدة مجمّعة.

## قرارات نطاق (Scope) لازم تعرفيها

**Evidence Library بتتجمع من الجلسة الحالية بس.** الباك إند مفهوش حالياً
endpoint بيرجّع كل citations المريض عبر كل المحادثات القديمة، بس
`/chat/history/{conversation_id}`. عشان كده `EvidenceContext` بيجمّع
citations أول ما بترجع من كل رد شات أثناء الجلسة، ومش بتفضل بعد
refresh للصفحة. لو عايزين مكتبة أدلة حقيقية تفضل بعد الخروج والدخول،
محتاجين endpoint جديد في الباك إند يجمّع citations عبر كل محادثات المريض.

**نص الدليل الطبي نفسه لسه بالإنجليزي بس في الـ Mock.** الجمل التمهيدية
("بناءً على الإرشادات الرسمية...") بقت ثنائية اللغة، بس النص المسترجع من
`MockRAGProvider` (زي نص NICE_NG17) لسه إنجليزي بس لأنه نص ثابت مش
مولّد. الترجمة الفعلية للمحتوى محتاجة الـ LLM الحقيقي وقت التوليد، مش
حاجة نقدر نعملها بمحاكاة ثابتة.

## البق اللي اتصلح من v1

`Citation` schema في الباك إند كانت ناقصة حقل `text` — نص الدليل نفسه
كان بيتقطع من رد الـ API صامتاً. اتصلح.

## Design tokens

الألوان الدقيقة من الـ spec في `tailwind.config.js` تحت `brand.*`
(Primary Dark Blue #075A9C، Primary Blue #087FC1، إلخ) و`allowed` /
`caution` / `emergency` / `refused` لحالات السلامة الأربعة.

