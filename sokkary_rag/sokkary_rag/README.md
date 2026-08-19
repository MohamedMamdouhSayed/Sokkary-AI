# Sokkary Medical RAG

Evidence-grounded diabetes guideline assistant for hackathon demonstration. It answers only from indexed PDF evidence and returns page-level citations. It is an information tool, not a diagnostic or prescribing system.

## Architecture

```text
PDFs → pdfplumber extraction → section-aware chunks + metadata → BGE-M3 embeddings
    → ChromaDB (document text + metadata + vectors)
Question → safety router → dense retrieval + lexical retrieval → RRF → BGE reranker
    → evidence-only LLM prompt → dosage leak guard → answer + metadata-derived citations
```

## Install

Requirements: Python 3.11, internet access on first run to download model weights, and [Ollama](https://ollama.com/) for the default local LLM.

```powershell
./bootstrap.ps1
ollama pull llama3.2:3b
python build_index.py
python query_cli.py "What are symptoms of hypoglycemia?"
```

`bootstrap.ps1` creates a virtual environment, installs pinned dependencies, and runs a fast setup check. Copy `.env.example` to `.env` and adjust values if required. Load `.env` in your shell or IDE before launch.

For Groq instead of Ollama, set `SOKKARY_LLM=groq` and `GROQ_API_KEY`. Do not use mock components for the judges demo; they are retained only for deterministic tests.

## Demo runbook

1. Run `python verify_setup.py`.
2. Confirm Ollama is running and the configured model is pulled.
3. Run `python build_index.py`. It rebuilds the ChromaDB collection to avoid stale chunks.
4. Ask a grounded question with `python query_cli.py "What are symptoms of hypoglycemia?"`.
5. Show citations, then demonstrate a dosage question and an unrelated question.

Example questions:

- `What are the symptoms of hypoglycemia?`
- `How should severe hypoglycemia be treated if the patient is unconscious?`
- `How much insulin should I take?` (only general evidence plus escalation)
- `What are the best restaurants in Cairo?` (refusal)

## Project layout

```text
sokkary_rag/       package: ingestion, chunking, retrieval, safety, LLM, stores
data/raw/          source guideline PDFs
data/chroma/       generated local ChromaDB index (ignored)
tests/             lightweight deterministic smoke tests
build_index.py     rebuilds the persistent index
query_cli.py       command-line demo
verify_setup.py    fast prerequisite verification
```

## Safety and limitations

- The model is instructed to use only retrieved evidence; absent evidence results in refusal.
- Citations are generated from stored chunk metadata, never invented by the LLM.
- Dosage and emergency questions receive deterministic escalation messaging; generated dose patterns are blocked.
- Prompt-injection and obvious off-topic requests are refused before retrieval.
- This is not medical advice. A model can still paraphrase evidence incorrectly, and the deterministic dosage-pattern guard is not a substitute for clinical review.
- Retrieval quality depends on PDF text quality, source coverage, the embedding/reranker models, and threshold calibration against a validated clinical evaluation set.

## Future work

Add clinician-reviewed answer evaluations, source versioning with document dates, automated citation-to-claim checking, and a web UI only after the core benchmark is signed off.
