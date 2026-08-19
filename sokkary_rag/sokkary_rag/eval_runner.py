"""
Runs eval_set.py against a built index and reports pass/fail per question
plus a summary by category — the "Measured Baseline & Precision@K" Day-2
deliverable, and the foundation for Day 4's benchmark dashboard.

Usage:
    python eval_runner.py
    python eval_runner.py

Run this BEFORE and AFTER any change to embedder/chunking/vectorstore —
that's the point of having it: catch a regression (like the mock/real
index mismatch we hit earlier) automatically instead of by spot-checking
one query and getting a misleadingly confident answer.
"""

import argparse
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from sokkary_rag.vectorstore import InMemoryVectorStore
from sokkary_rag.retriever import Retriever
from sokkary_rag.pipeline import SokkaryRAG
from sokkary_rag.schemas import PatientProfile
from sokkary_rag.config import build_components, build_reranker
from eval_set import EVAL_SET


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index-path", default="data/index/store.pkl")
    parser.add_argument("--min-score", type=float, default=0.45)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--sweep",
        action="store_true",
        help="Try several min_score values and report pass rate per category "
        "for each, instead of running once at --min-score. Use this to pick "
        "a real threshold from data instead of guessing one.",
    )
    args = parser.parse_args()

    embedder, vectorstore, llm = build_components()

    if isinstance(vectorstore, InMemoryVectorStore):
        if not os.path.exists(args.index_path):
            print(f"No index found at {args.index_path} — run build_index.py first.")
            return
        vectorstore = InMemoryVectorStore.load(args.index_path)

    if args.sweep:
        run_sweep(embedder, vectorstore, llm, build_reranker(), args.top_k)
        return

    rag = SokkaryRAG(Retriever(embedder, vectorstore, reranker=build_reranker()), llm, top_k=args.top_k, min_score=args.min_score)
    run_once(rag)


def run_sweep(embedder, vectorstore, llm, reranker, top_k):
    candidates = [0.1, 0.2, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65]
    print(f"\n{'min_score':>10} | {'direct':>10} | {'ambiguous':>10} | {'out_of_scope':>13}")
    print("-" * 52)
    for min_score in candidates:
        rag = SokkaryRAG(Retriever(embedder, vectorstore, reranker=reranker), llm, top_k=top_k, min_score=min_score)
        by_category = {}
        for case in EVAL_SET:
            response = rag.answer(case["query"], PatientProfile())
            cited_docs = {c.document_name for c in response.citations}
            if case["category"] == "out_of_scope":
                passed = len(response.citations) == 0
            else:
                expected = case["expected_document"]
                expected_set = expected if isinstance(expected, list) else [expected]
                passed = any(doc in cited_docs for doc in expected_set)
            by_category.setdefault(case["category"], []).append(passed)

        def rate(cat):
            outcomes = by_category.get(cat, [])
            return f"{sum(outcomes)}/{len(outcomes)}" if outcomes else "—"

        print(f"{min_score:>10} | {rate('direct'):>10} | {rate('ambiguous'):>10} | {rate('out_of_scope'):>13}")

    print(
        "\nPick the smallest min_score where out_of_scope is fully passing "
        "without direct dropping much — that's your real confidence "
        "threshold. Set CONFIDENCE_LOW in sokkary_rag/pipeline.py to it."
    )


def run_once(rag):
    results = []
    for case in EVAL_SET:
        response = rag.answer(case["query"], PatientProfile())
        cited_docs = {c.document_name for c in response.citations}

        if case["category"] == "out_of_scope":
            passed = len(response.citations) == 0
        else:
            expected = case["expected_document"]
            expected_set = expected if isinstance(expected, list) else [expected]
            passed = any(doc in cited_docs for doc in expected_set)

        results.append((case, passed, cited_docs, response.confidence))

    total = len(results)
    passed_count = sum(1 for _, p, _, _ in results if p)

    print(f"\n{'=' * 78}")
    print(f"EVAL RESULTS: {passed_count}/{total} passed ({passed_count / total:.0%})")
    print(f"{'=' * 78}\n")

    for case, passed, cited_docs, confidence in results:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] ({case['category']}) {case['id']}: {case['query']}")
        expected_display = case.get("expected_document", "(none — should refuse)")
        got_display = ", ".join(sorted(cited_docs)) if cited_docs else "(none)"
        print(f"       expected: {expected_display}  |  got: {got_display}  |  confidence: {confidence}")

    print(f"\n{'-' * 78}")
    print("By category:")
    by_category = {}
    for case, passed, _, _ in results:
        by_category.setdefault(case["category"], []).append(passed)
    for cat, outcomes in by_category.items():
        n_pass = sum(outcomes)
        print(f"  {cat}: {n_pass}/{len(outcomes)} ({n_pass / len(outcomes):.0%})")


if __name__ == "__main__":
    main()
