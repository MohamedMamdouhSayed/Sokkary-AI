"""
Retrieval Optimization Script

Tests different Top-K and similarity threshold configurations
to find optimal retrieval settings for the Sokkary Medical RAG System.
"""

import os
import sys
import time
from typing import List, Tuple, Dict
from sokkary_rag.config import build_components
from sokkary_rag.retriever import Retriever

# Test configurations
TOP_K_VALUES = [3, 5, 7, 10]
THRESHOLD_VALUES = [0.40, 0.50, 0.60, 0.70]

# Sample queries for testing (subset of evaluation dataset)
TEST_QUERIES = [
    "What is diabetes?",
    "What are the symptoms of high blood sugar?",
    "How can I manage my diabetes?",
    "What foods should I avoid with diabetes?",
    "What is the normal blood sugar level?",
    "ما هو مرض السكري؟",
    "ما هي أعراض ارتفاع السكر؟",
]


def test_configuration(
    retriever: Retriever,
    query: str,
    top_k: int,
    threshold: float
) -> Dict:
    """Test a single configuration with a query."""
    start_time = time.time()
    
    results = retriever.retrieve(
        query=query,
        top_k=top_k,
        similarity_threshold=threshold
    )
    
    latency = time.time() - start_time
    
    if results:
        scores = [score for _, score in results]
        metrics = {
            "retrieved": len(results),
            "avg_similarity": sum(scores) / len(scores),
            "max_similarity": max(scores),
            "min_similarity": min(scores),
            "precision": sum(1 for s in scores if s >= threshold) / len(scores),
            "latency_ms": latency * 1000,
        }
    else:
        metrics = {
            "retrieved": 0,
            "avg_similarity": 0.0,
            "max_similarity": 0.0,
            "min_similarity": 0.0,
            "precision": 0.0,
            "latency_ms": latency * 1000,
        }
    
    return metrics


def optimize_retrieval():
    """Run optimization across all configurations."""
    print("=== Retrieval Optimization ===")
    print("Building RAG components...")
    
    embedder, vectorstore, llm = build_components()
    retriever = Retriever(embedder, vectorstore)
    
    print(f"Testing {len(TEST_QUERIES)} queries across {len(TOP_K_VALUES)} Top-K values and {len(THRESHOLD_VALUES)} thresholds")
    print(f"Total configurations: {len(TOP_K_VALUES) * len(THRESHOLD_VALUES)}")
    print()
    
    results = []
    
    for top_k in TOP_K_VALUES:
        for threshold in THRESHOLD_VALUES:
            print(f"Testing Top-K={top_k}, Threshold={threshold}")
            
            config_metrics = {
                "top_k": top_k,
                "threshold": threshold,
                "total_retrieved": 0,
                "avg_similarity": 0.0,
                "avg_precision": 0.0,
                "avg_latency_ms": 0.0,
                "zero_results": 0,
            }
            
            for query in TEST_QUERIES:
                metrics = test_configuration(retriever, query, top_k, threshold)
                
                config_metrics["total_retrieved"] += metrics["retrieved"]
                config_metrics["avg_similarity"] += metrics["avg_similarity"]
                config_metrics["avg_precision"] += metrics["precision"]
                config_metrics["avg_latency_ms"] += metrics["latency_ms"]
                
                if metrics["retrieved"] == 0:
                    config_metrics["zero_results"] += 1
            
            # Calculate averages
            num_queries = len(TEST_QUERIES)
            config_metrics["avg_similarity"] /= num_queries
            config_metrics["avg_precision"] /= num_queries
            config_metrics["avg_latency_ms"] /= num_queries
            
            results.append(config_metrics)
            
            print(f"  Avg Similarity: {config_metrics['avg_similarity']:.3f}")
            print(f"  Avg Precision: {config_metrics['avg_precision']:.3f}")
            print(f"  Avg Latency: {config_metrics['avg_latency_ms']:.2f}ms")
            print(f"  Zero Results: {config_metrics['zero_results']}/{num_queries}")
            print()
    
    # Find optimal configuration
    print("=== Optimization Results ===")
    print()
    
    # Sort by combined score (similarity + precision - penalty for zero results)
    def score_fn(r):
        score = r["avg_similarity"] + r["avg_precision"]
        score -= (r["zero_results"] / len(TEST_QUERIES)) * 0.5  # Penalty for zero results
        return score
    
    results.sort(key=score_fn, reverse=True)
    
    print("Top 5 Configurations:")
    for i, r in enumerate(results[:5], 1):
        print(f"{i}. Top-K={r['top_k']}, Threshold={r['threshold']}")
        print(f"   Avg Similarity: {r['avg_similarity']:.3f}")
        print(f"   Avg Precision: {r['avg_precision']:.3f}")
        print(f"   Avg Latency: {r['avg_latency_ms']:.2f}ms")
        print(f"   Zero Results: {r['zero_results']}/{len(TEST_QUERIES)}")
        print()
    
    # Recommendation
    best = results[0]
    print("=== Recommendation ===")
    print(f"Optimal Configuration: Top-K={best['top_k']}, Threshold={best['threshold']}")
    print(f"Expected Avg Similarity: {best['avg_similarity']:.3f}")
    print(f"Expected Avg Precision: {best['avg_precision']:.3f}")
    print(f"Expected Avg Latency: {best['avg_latency_ms']:.2f}ms")
    print()
    print("To use this configuration, set:")
    print(f"  export TOP_K={best['top_k']}")
    print(f"  export SIMILARITY_THRESHOLD={best['threshold']}")


if __name__ == "__main__":
    optimize_retrieval()
