"""
routers/ranking.py

FastAPI router exposing hybrid repository file & symbol ranking endpoints.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from ranking.ranking_engine import rank_repository, rank_repository_hybrid
from schemas.request import IssueRequest

router = APIRouter(
    prefix="/ranking",
    tags=["Ranking"]
)


@router.post("/")
def ranking_route(request: IssueRequest):
    """Legacy ranking endpoint."""
    try:
        return rank_repository(request.repo_path, request.issue)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/hybrid")
def hybrid_ranking_route(
    request: IssueRequest,
    w_semantic: float = Query(0.6, description="Weight for semantic similarity"),
    w_existing: float = Query(0.2, description="Weight for existing AST score"),
    w_graph: float = Query(0.2, description="Weight for graph relevance"),
):
    """
    Hybrid Ranking Endpoint combining:
    0.6 * Semantic Similarity + 0.2 * Existing Score + 0.2 * Graph Relevance
    """
    try:
        return rank_repository_hybrid(
            repo_id_or_path=request.repo_path,
            query=request.issue,
            top_k=5,
            w_semantic=w_semantic,
            w_existing=w_existing,
            w_graph=w_graph,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))