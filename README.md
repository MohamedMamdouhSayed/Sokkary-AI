# Sokkary AI 🩺

**Sokkary AI** is a bilingual (English / Arabic / Egyptian Arabic) medical RAG (Retrieval-Augmented Generation) assistant focused on diabetes care and education. It retrieves evidence directly from trusted clinical guidelines (WHO, IDF, and others) and generates safe, citation-backed, easy-to-understand answers — never guessing beyond the evidence.

🔗 Live demo: [sokkary-ai.vercel.app](https://sokkary-ai.vercel.app)

---

## ✨ Features

- **Evidence-only answers** — responses are grounded in retrieved document chunks, with citations back to the source guideline, so the assistant never fabricates medical facts.
- **Multilingual support** — understands and responds in English, Modern Standard Arabic, and Egyptian Arabic dialect, with deterministic language detection (character ratio + dialect markers, no extra LLM calls).
- **Multi-provider LLM fallback chain** — Groq → Gemini → OpenAI → Ollama → Evidence-only mode, with retry/backoff logic, so the assistant never crashes even if a provider is down.
- **Hybrid retrieval** — dense (vector) + lexical search combined via Reciprocal Rank Fusion (RRF), plus optional MMR re-ranking for more diverse results.
- **Automatic document classification** — ingested PDFs are chunked and tagged across 22 medical categories (Type 1/2 Diabetes, Insulin, Nutrition, Emergency, Pregnancy, etc.) and by issuing organization (WHO, ADA, IDF, NICE, CDC, NIH).
- **Duplicate-safe ingestion pipeline** — SHA256 hashing at both the PDF and chunk level prevents re-indexing the same content.
- **Streaming chat UI** — Server-Sent Events (SSE) power a live "typing" response experience, with full RTL layout support for Arabic.
- **Safety guardrails** — dosage and emergency queries are flagged and handled with extra caution, always recommending consultation with a physician where appropriate.
- **Structured backend logging** — JSON logs, request ID tracking, and global exception handling for observability.

---

## 🏗️ Architecture

```
Sokkary-AI/
├── sokkary_backend/     # FastAPI backend (API, auth, streaming chat endpoint)
├── sokkary_frontend/    # React frontend (chat UI, RTL support, streaming)
├── sokkary_rag/         # RAG pipeline: ingestion, chunking, embeddings, retrieval, LLM orchestration
└── data/chroma/         # ChromaDB vector store
```

**Pipeline overview:**

1. **Ingestion** — PDFs are parsed, chunked, deduplicated, classified into medical categories, and enriched with metadata (organization, language, publication year, keywords).
2. **Embedding** — chunks are embedded with the **BGE-M3** model and stored in **ChromaDB**.
3. **Retrieval** — incoming queries are embedded and matched via hybrid dense + lexical search (RRF), with optional MMR re-ranking for diversity. Default config: `Top-K = 3`, `similarity threshold = 0.60`.
4. **Generation** — retrieved evidence + a language-specific system prompt (English / MSA / Egyptian Arabic) are sent to the active LLM provider, which must answer strictly from the provided evidence and cite sources.
5. **Delivery** — the backend streams the response to the frontend via SSE for a real-time typing effect.

---

## 🛠️ Tech Stack

| Layer          | Technology                                              |
|----------------|-----------------------------------------------------------|
| Frontend       | React (Vite/CRA), SSE streaming, RTL support               |
| Backend        | FastAPI, Pydantic, structured JSON logging                 |
| RAG / NLP      | ChromaDB, BGE-M3 embeddings, hybrid search (dense + RRF)    |
| LLM Providers  | Groq (Llama 3.3 70B), Gemini 1.5 Flash, OpenAI (GPT-4o mini), Ollama (Llama 3.2 3B), Evidence-only fallback |
| Data           | WHO, IDF, and other diabetes clinical guideline PDFs        |
| Deployment     | Vercel (frontend), Railway (backend)                        |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- An API key for at least one LLM provider (Groq and/or Gemini recommended)

### 1. Clone the repository

```bash
git clone https://github.com/MohamedMamdouhSayed/Sokkary-AI.git
cd Sokkary-AI
```

### 2. Set up the RAG pipeline & backend

```bash
cd sokkary_backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# configure environment variables
cp .env.example .env.production   # add your API keys (Groq, Gemini, OpenAI, etc.)
```

Build the vector index from the source PDFs:

```bash
cd ../sokkary_rag
python build_index.py --skip-duplicates
```

Run the backend:

```bash
cd ../sokkary_backend
uvicorn app.main:app --reload
```

### 3. Set up the frontend

```bash
cd ../sokkary_frontend
npm install
npm run dev
```

The app should now be running locally, with the frontend talking to the backend's `/chat` and `/chat/stream` endpoints.

---

## ⚙️ Configuration

Key environment variables (backend `.env.production`):

| Variable                | Description                                      |
|--------------------------|--------------------------------------------------|
| `GROQ_API_KEY`            | Primary LLM provider                              |
| `GEMINI_API_KEY`          | Secondary LLM provider                            |
| `OPENAI_API_KEY`          | Optional tertiary LLM provider                    |
| `TOP_K`                   | Number of chunks retrieved per query (default: 3) |
| `SIMILARITY_THRESHOLD`    | Minimum similarity score to accept a match (default: 0.60) |
| `USE_MMR`                 | Enable MMR re-ranking for retrieval diversity     |

---

## 📊 Evaluation

The project ships with a 190-question evaluation dataset spanning 19 medical categories (diagnosis, insulin, nutrition, emergencies, pregnancy, Arabic MSA, Egyptian Arabic, etc.) used to benchmark retrieval quality and answer accuracy. See `RETRIEVAL_EVALUATION_REPORT.md` for the latest results.

---

## ⚠️ Medical Disclaimer

Sokkary AI is an educational tool built on public clinical guidelines. It is **not a substitute for professional medical advice, diagnosis, or treatment**. Always consult a qualified healthcare provider for medical concerns, especially regarding medication dosages or emergencies.

---

## 🗺️ Roadmap

- [ ] Add ADA 2026, NICE, CDC, and NIH guideline sources
- [ ] Embeddings caching & retrieval latency optimization
- [ ] Automated evaluation runner
- [ ] Stronger dosage-query safety detection
- [ ] Rate limiting & security hardening

---

## 🤝 Contributing

Contributions, issue reports, and suggestions are welcome. Feel free to open an issue or submit a pull request.

## 📄 License

No license has been specified yet for this repository. Please contact the maintainer before reuse or redistribution.

## 👤 Author

**Mohamed Mamdouh Sayed** — [GitHub](https://github.com/MohamedMamdouhSayed)
