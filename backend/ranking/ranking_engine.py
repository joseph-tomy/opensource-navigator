"""
ranking_engine.py

Combines Semantic Similarity, Existing AST Ranking, and Knowledge Graph Relevance
into a single weighted hybrid score.

Formula:
Final Score = 0.6 * Semantic Score + 0.2 * Existing Score + 0.2 * Graph Relevance
"""

from dataclasses import asdict
from typing import Any, Dict, List, Optional
from analyzers.issue_analyzer import analyze as analyze_issue
from services.analysis_service import (
    get_cached_analysis,
    get_cached_ir,
    run_repository_analysis,
    search_repository_code,
)


def compute_hybrid_score(
    semantic_score: float,
    existing_score: float,
    graph_relevance: float,
    w_semantic: float = 0.6,
    w_existing: float = 0.2,
    w_graph: float = 0.2,
) -> float:
    """
    Calculate weighted hybrid score.

    Args:
        semantic_score (float): FAISS cosine similarity (0.0 to 1.0).
        existing_score (float): AST analyzer score (0.0 to 1.0).
        graph_relevance (float): Knowledge graph connectivity score (0.0 to 1.0).
        w_semantic (float): Weight for semantic similarity (default: 0.6).
        w_existing (float): Weight for existing analyzer score (default: 0.2).
        w_graph (float): Weight for graph relevance (default: 0.2).

    Returns:
        float: Combined score rounded to 4 decimal places.
    """
    total_weight = w_semantic + w_existing + w_graph
    if total_weight <= 0:
        return 0.0
    final = (
        (w_semantic * semantic_score)
        + (w_existing * existing_score)
        + (w_graph * graph_relevance)
    ) / total_weight
    return round(max(0.0, min(1.0, final)), 4)


def rank_repository_hybrid(
    repo_id_or_path: str,
    query: str,
    top_k: int = 5,
    w_semantic: float = 0.6,
    w_existing: float = 0.2,
    w_graph: float = 0.2,
) -> List[Dict[str, Any]]:
    """
    Rank repository files/symbols using hybrid combination of Semantic Search, Existing AST Scores, and Graph Relevance.

    Args:
        repo_id_or_path (str): Repository ID or local directory path.
        query (str): Search query or issue description.
        top_k (int): Number of top results to return.
        w_semantic (float): Weight for semantic score (0.6).
        w_existing (float): Weight for existing score (0.2).
        w_graph (float): Weight for graph relevance (0.2).

    Returns:
        List[Dict[str, Any]]: Ranked results with detailed score breakdown.
    """
    if not query or not query.strip():
        return []

    # 1. Reuse cached repository analysis/IR if available; only run full pipeline on cache miss
    analysis_result = get_cached_analysis(repo_id_or_path)
    repo_ir = get_cached_ir(repo_id_or_path) if analysis_result else None

    if analysis_result and repo_ir:
        repo_id = analysis_result.repository_id
        issue_report_obj = analyze_issue(repo_ir, query)
        ranking_items = [
            match.to_dict() if hasattr(match, "to_dict") else asdict(match)
            for match in issue_report_obj.top_matched_symbols
        ]
    else:
        analysis_result = run_repository_analysis(repo_id_or_path, issue_description=query)
        repo_id = analysis_result.repository_id
        ranking_items = analysis_result.ranking or []

    # 2. Get FAISS Semantic Vector Search Results + Graph Context
    semantic_results = search_repository_code(repo_id, query=query, top_k=max(top_k * 2, 10))

    if not semantic_results:
        return []

    existing_ranking_map: Dict[str, float] = {}

    if ranking_items:
        scores = [
            item.get("final_score") if "final_score" in item else item.get("match_score", 0.0)
            for item in ranking_items
        ]
        max_ext_score = max(scores, default=1.0)
        for item in ranking_items:
            f_name = item.get("file") or item.get("file_path", "")
            raw_s = item.get("final_score") if "final_score" in item else item.get("match_score", 0.0)
            norm_s = round(raw_s / max_ext_score, 4) if max_ext_score > 0 else 0.5
            if f_name and norm_s > existing_ranking_map.get(f_name, -1.0):
                existing_ranking_map[f_name] = norm_s


    hybrid_results: List[Dict[str, Any]] = []

    for item in semantic_results:
        f_path = item.get("file", "")
        sem_score = item.get("similarity_score", 0.0)

        # Existing Score lookup
        ext_score = existing_ranking_map.get(f_path, 0.3)

        # Graph Relevance score (based on connected imports, calls, depends_on)
        graph_ctx = item.get("graph_context", {})
        n_imports = len(graph_ctx.get("imports", []))
        n_calls = len(graph_ctx.get("calls", []))
        n_deps = len(graph_ctx.get("depends_on", []))
        total_connections = n_imports + n_calls + n_deps

        # Normalize graph relevance between 0.0 and 1.0
        graph_rel = round(min(1.0, total_connections / 5.0), 4)

        # Compute weighted hybrid score
        final = compute_hybrid_score(
            semantic_score=sem_score,
            existing_score=ext_score,
            graph_relevance=graph_rel,
            w_semantic=w_semantic,
            w_existing=w_existing,
            w_graph=w_graph,
        )

        ranked_item = dict(item)
        ranked_item["final_score"] = final
        ranked_item["score_breakdown"] = {
            "semantic_score": sem_score,
            "existing_score": ext_score,
            "graph_relevance": graph_rel,
            "weights": {
                "semantic": w_semantic,
                "existing": w_existing,
                "graph": w_graph,
            },
        }

        hybrid_results.append(ranked_item)

    # Sort by final hybrid score descending
    hybrid_results.sort(key=lambda x: x["final_score"], reverse=True)
    return hybrid_results[:top_k]


def rank_repository(repo_path: str, issue: str) -> list:
    """Legacy backward compatibility wrapper."""
    return rank_repository_hybrid(repo_path, issue)