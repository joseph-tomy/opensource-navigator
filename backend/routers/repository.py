"""
routers/repository.py

FastAPI router exposing repository analysis, graph, dependency, impact, chunks, and statistics endpoints.
"""

from typing import Optional
from fastapi import APIRouter, Body, HTTPException, Query

from graph.graph_serializer import graph_to_dict
from schemas.request import IssueRequest, RepositoryRequest, SearchRequest
from services.analysis_service import (
    AnalysisPipelineError,
    clear_all_caches,
    get_cached_graph,
    get_file_dependencies_data,
    get_file_impact_data,
    get_repository_code_chunks,
    get_repository_files,
    get_repository_statistics_data,
    run_repository_analysis,
)

router = APIRouter(
    prefix="/repository",
    tags=["Repository"]
)


@router.post("/analyze")
def analyze_repository_route(request: RepositoryRequest):
    """
    Analyze a repository (local directory or GitHub URL).
    Executes scanning, multi-language parsing, IR, static analysis, and Knowledge Graph creation.
    """
    target_path = request.repo_url or request.repo_path
    if not target_path:
        raise HTTPException(status_code=400, detail="Either 'repo_url' or 'repo_path' must be provided.")

    try:
        result = run_repository_analysis(target_path, issue_description=request.issue)
        return result.to_dict()
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal pipeline error: {str(e)}")


@router.delete("/cache")
def clear_repository_cache_route(
    include_clones: bool = Query(True, description="Also delete cloned folders inside backend/repositories/"),
):
    """Clear in-memory analysis caches and optionally delete cloned repository directories."""
    try:
        return clear_all_caches(include_clones=include_clones)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{id}/files")
def get_repository_files_route(id: str):
    """
    Get all parsed files and symbol metadata for an analyzed repository.
    """
    try:
        files = get_repository_files(id)
        return {"repository_id": id, "total_files": len(files), "files": files}
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{id}/graph")
def get_repository_graph_route(
    id: str,
    format: Optional[str] = Query("standard", description="Format: 'standard', 'react_flow', or 'cytoscape'"),
):
    """
    Get the Repository Knowledge Graph representation.
    """
    graph = get_cached_graph(id)
    if not graph:
        raise HTTPException(
            status_code=404,
            detail=f"Repository graph for '{id}' not found. Run POST /repository/analyze first.",
        )

    if format not in ("standard", "react_flow", "cytoscape"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid graph format '{format}'. Expected 'standard', 'react_flow', or 'cytoscape'.",
        )

    try:
        return graph_to_dict(graph, format_type=format)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/graph")
def post_repository_graph_legacy_route(request: IssueRequest):
    """Legacy POST endpoint to analyze repo and return graph dict directly."""
    try:
        result = run_repository_analysis(request.repo_path, issue_description=request.issue)
        return result.graph or {}
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{id}/dependencies/{file_path:path}")
def get_file_dependencies_route(id: str, file_path: str):
    """
    Get direct dependencies and dependents for a specific file or symbol in an analyzed repository.
    """
    try:
        return get_file_dependencies_data(id, file_path)
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{id}/impact/{file_path:path}")
def get_file_impact_route(
    id: str,
    file_path: str,
    max_depth: int = Query(3, description="Maximum reverse impact traversal depth"),
):
    """
    Get change impact / blast radius analysis for a specific file or symbol.
    """
    try:
        return get_file_impact_data(id, file_path, max_depth=max_depth)
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{id}/statistics")
def get_repository_statistics_route(id: str):
    """
    Get overall repository and graph statistics.
    """
    try:
        return get_repository_statistics_data(id)
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{id}/chunks")
def get_repository_code_chunks_route(id: str):
    """
    Get symbol-aware code chunks (Class, Method, Function, Interface) extracted from RepositoryIR.
    """
    try:
        chunks = get_repository_code_chunks(id)
        return {"repository_id": id, "total_chunks": len(chunks), "chunks": chunks}
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _execute_vector_search(id: str, search_term: str, top_k: int):
    if not search_term.strip():
        raise HTTPException(status_code=400, detail="Query parameter 'q' or 'query' must be provided.")
    if top_k < 1:
        raise HTTPException(status_code=400, detail="'top_k' must be a positive integer.")

    try:
        from services.analysis_service import search_repository_code
        results = search_repository_code(id, query=search_term, top_k=top_k)
        return {
            "repository_id": id,
            "query": search_term,
            "total_results": len(results),
            "results": results,
        }
    except AnalysisPipelineError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{id}/search")
def search_repository_vector_get_route(
    id: str,
    q: Optional[str] = Query(None, description="Natural language query string"),
    query: Optional[str] = Query(None, description="Alternative query string parameter"),
    top_k: int = Query(5, ge=1, le=50, description="Number of top similar code chunks to return"),
):
    """
    Perform AI-powered vector search using FAISS and SentenceTransformers (Cosine Similarity).
    """
    return _execute_vector_search(id, q or query or "", top_k)


@router.post("/{id}/search")
def search_repository_vector_post_route(
    id: str,
    payload: Optional[SearchRequest] = Body(None),
    q: Optional[str] = Query(None, description="Natural language query string"),
    query: Optional[str] = Query(None, description="Alternative query string parameter"),
    top_k: int = Query(5, ge=1, le=50, description="Number of top similar code chunks to return"),
):
    """
    Perform AI-powered vector search accepting either a JSON body or query parameters.
    """
    search_term = ""
    effective_top_k = top_k
    if payload is not None:
        search_term = payload.query or payload.q or ""
        if payload.top_k is not None:
            effective_top_k = payload.top_k
    if not search_term:
        search_term = q or query or ""
    return _execute_vector_search(id, search_term, effective_top_k)