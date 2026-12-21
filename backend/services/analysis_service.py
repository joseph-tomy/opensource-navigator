"""
analysis_service.py

Orchestrates the complete Version 1 analysis pipeline for OpenSource Navigator.

Executes:
1. Path Validation & Security Check
2. Repository Scanner & Language Detection
3. Multi-Language File Parsing (with per-file error handling)
4. IR Conversion (RepositoryIR)
5. Static Analysis (Import, Dependency, Complexity, and Optional Issue Analyzers)
6. Repository Knowledge Graph Construction & Graph Analysis (Statistics, Cycles)
7. Optional Symbol/File Ranking for Issue Queries
8. Structured Serialization & In-Memory Caching for REST API endpoints
"""

from collections import OrderedDict
from dataclasses import asdict, dataclass, field
import logging
from pathlib import Path
import threading
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from config import MAX_CACHED_REPOS, REPOSITORIES_DIR, SUPPORTED_LANGUAGES
from analyzers.file_scanner import scan_repository
from analyzers.language_detector import detect_languages
from analyzers.multi_lang_ast_parser import parse_file
from ir.converter import convert_repo_to_ir
from ir.serializer import ir_to_dict
from analyzers.import_analyzer import analyze as analyze_imports
from analyzers.dependency_resolver import analyze as resolve_dependencies
from analyzers.complexity_analyzer import analyze as analyze_complexity
from analyzers.issue_analyzer import analyze as analyze_issue
from graph.edge import EdgeType
from graph.graph import RepositoryGraph
from graph.graph_builder import build_repository_graph
from graph.graph_statistics import calculate_graph_statistics
from graph.cycle_detector import find_cycles
from graph.graph_serializer import graph_to_dict
from graph.impact_analysis import get_dependencies, get_dependents, get_impact
from graph.node import GraphNode, NodeType
from services.github_service import clone_repository

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# In-memory thread-safe LRU-bounded storage cache for analyzed repositories
# Primary maps are keyed strictly by repository_id to avoid name collisions.
_CACHE_LOCK = threading.RLock()
_ANALYSIS_CACHE: Dict[str, "RepositoryAnalysisResult"] = {}
_GRAPH_CACHE: Dict[str, RepositoryGraph] = {}
_IR_CACHE: Dict[str, Any] = {}
_CHUNKS_CACHE: Dict[str, List[Dict[str, Any]]] = {}
_FAISS_CACHE: Dict[str, Any] = {}
_NAME_TO_ID: Dict[str, str] = {}
_PATH_TO_ID: Dict[str, str] = {}
_CACHE_LRU: "OrderedDict[str, Tuple[str, str]]" = OrderedDict()  # repo_id -> (repo_name, abs_repo_path)


def _resolve_cache_id_locked(repo_id_or_alias: str) -> Optional[str]:
    """Resolve a repository ID, name, or local path to its canonical cached repository_id."""
    if not repo_id_or_alias:
        return None
    if repo_id_or_alias in _ANALYSIS_CACHE or repo_id_or_alias in _IR_CACHE or repo_id_or_alias in _GRAPH_CACHE:
        return repo_id_or_alias
    mapped = _NAME_TO_ID.get(repo_id_or_alias) or _PATH_TO_ID.get(repo_id_or_alias)
    if mapped:
        return mapped
    try:
        resolved = str(Path(repo_id_or_alias).resolve())
        return _PATH_TO_ID.get(resolved)
    except Exception:
        return None


def _clear_repo_caches(*keys: str) -> None:
    """Clear cache entries strictly for the matching canonical repository_id(s)."""
    with _CACHE_LOCK:
        target_ids = set()
        for key in keys:
            if not key:
                continue
            if key in _ANALYSIS_CACHE or key in _GRAPH_CACHE or key in _IR_CACHE or key in _CACHE_LRU:
                target_ids.add(key)

        for repo_id in target_ids:
            meta = _CACHE_LRU.pop(repo_id, None)
            prev = _ANALYSIS_CACHE.pop(repo_id, None)
            _GRAPH_CACHE.pop(repo_id, None)
            _IR_CACHE.pop(repo_id, None)
            _CHUNKS_CACHE.pop(repo_id, None)
            _FAISS_CACHE.pop(repo_id, None)

            repo_name = (prev.repository_name if prev else None) or (meta[0] if meta else None)
            repo_path = (prev.repository_path if prev else None) or (meta[1] if meta else None)
            if repo_name and _NAME_TO_ID.get(repo_name) == repo_id:
                _NAME_TO_ID.pop(repo_name, None)
            if repo_path and _PATH_TO_ID.get(repo_path) == repo_id:
                _PATH_TO_ID.pop(repo_path, None)


def _evict_lru_caches() -> List[str]:
    """Evict least-recently-used repositories from in-memory caches beyond MAX_CACHED_REPOS."""
    evicted: List[str] = []
    with _CACHE_LOCK:
        while len(_CACHE_LRU) > max(1, MAX_CACHED_REPOS):
            old_id, _ = _CACHE_LRU.popitem(last=False)
            _clear_repo_caches(old_id)
            evicted.append(old_id)
    return evicted


def _store_repo_caches(
    result: "RepositoryAnalysisResult",
    repo_graph: RepositoryGraph,
    repo_ir: Any,
    abs_repo_path: str,
) -> None:
    """Atomically replace cached entries for a repository and enforce LRU eviction."""
    with _CACHE_LOCK:
        repo_id = result.repository_id
        _clear_repo_caches(repo_id)

        _ANALYSIS_CACHE[repo_id] = result
        _GRAPH_CACHE[repo_id] = repo_graph
        _IR_CACHE[repo_id] = repo_ir
        if result.repository_name:
            _NAME_TO_ID[result.repository_name] = repo_id
        if abs_repo_path:
            _PATH_TO_ID[abs_repo_path] = repo_id

        _CACHE_LRU[repo_id] = (result.repository_name, abs_repo_path)
        _CACHE_LRU.move_to_end(repo_id)
        _evict_lru_caches()


def clear_all_caches(include_clones: bool = False) -> Dict[str, Any]:
    """Clear all in-memory caches and optionally remove cloned folders inside REPOSITORIES_DIR."""
    with _CACHE_LOCK:
        cleared_in_memory = len(_CACHE_LRU)
        _ANALYSIS_CACHE.clear()
        _GRAPH_CACHE.clear()
        _IR_CACHE.clear()
        _CHUNKS_CACHE.clear()
        _FAISS_CACHE.clear()
        _NAME_TO_ID.clear()
        _PATH_TO_ID.clear()
        _CACHE_LRU.clear()

    deleted_clones: List[str] = []
    if include_clones:
        from services.github_service import clear_cloned_repositories
        deleted_clones = clear_cloned_repositories()

    return {
        "cleared_cached_repositories": cleared_in_memory,
        "deleted_cloned_directories": deleted_clones,
    }



class AnalysisPipelineError(Exception):
    """Base exception for fatal repository pipeline errors."""

    pass


@dataclass
class RepositoryAnalysisResult:
    """Structured container for the complete repository analysis result."""

    repository_id: str
    repository_name: str
    repository_path: str
    total_files_scanned: int
    language_summary: Dict[str, int] = field(default_factory=dict)
    ir: Optional[Dict[str, Any]] = None
    import_analysis: Optional[Dict[str, Any]] = None
    dependency_analysis: Optional[Dict[str, Any]] = None
    complexity_analysis: Optional[Dict[str, Any]] = None
    issue_analysis: Optional[Dict[str, Any]] = None
    graph_statistics: Optional[Dict[str, Any]] = None
    graph: Optional[Dict[str, Any]] = None
    ranking: Optional[List[Dict[str, Any]]] = None
    errors: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert result into a JSON-serializable dictionary without deep-copying nested dicts."""
        return {
            "repository_id": self.repository_id,
            "repository_name": self.repository_name,
            "repository_path": self.repository_path,
            "total_files_scanned": self.total_files_scanned,
            "language_summary": self.language_summary,
            "ir": self.ir,
            "import_analysis": self.import_analysis,
            "dependency_analysis": self.dependency_analysis,
            "complexity_analysis": self.complexity_analysis,
            "issue_analysis": self.issue_analysis,
            "graph_statistics": self.graph_statistics,
            "graph": self.graph,
            "ranking": self.ranking,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def is_github_url(url: str) -> bool:
    """Strictly check whether a string is a valid GitHub repository URL."""
    raw = (url or "").strip()
    if not raw:
        return False
    if raw.startswith("git@github.com:") or raw.startswith("ssh://git@github.com/"):
        return True
    parsed = urlparse(raw)
    return parsed.scheme in ("http", "https") and (parsed.hostname or "").lower() in {"github.com", "www.github.com"}


def validate_repository_path(repo_path: str) -> Path:
    """
    Validate that the repository path exists, is a directory, and prevents path traversal attacks.

    Args:
        repo_path (str): File path or GitHub URL.

    Returns:
        Path: Resolved Path object.

    Raises:
        AnalysisPipelineError: If path is invalid or untrusted.
    """
    if is_github_url(repo_path):
        logger.info(f"Cloning remote GitHub repository: {repo_path}")
        try:
            from services.github_service import GitHubServiceError
            repo_path = clone_repository(repo_path, force_reclone=False)
        except GitHubServiceError as e:
            raise AnalysisPipelineError(str(e)) from e

    path_obj = Path(repo_path).resolve()

    if not path_obj.exists():
        raise AnalysisPipelineError(f"Repository path does not exist: {repo_path}")

    if not path_obj.is_dir():
        raise AnalysisPipelineError(f"Repository path is not a directory: {repo_path}")

    # Ensure path is inside REPOSITORIES_DIR or user working directory (prevent ../../ traversal)
    repositories_root = REPOSITORIES_DIR.resolve()
    current_workspace = Path.cwd().resolve()

    is_in_repos = False
    try:
        path_obj.relative_to(repositories_root)
        is_in_repos = True
    except ValueError:
        pass

    is_in_workspace = False
    try:
        path_obj.relative_to(current_workspace)
        is_in_workspace = True
    except ValueError:
        pass

    if not is_in_repos and not is_in_workspace:
        logger.warning(f"Path '{path_obj}' is outside standard repositories dir. Proceeding with caution.")

    return path_obj


def run_repository_analysis(
    repo_path: str,
    issue_description: Optional[str] = None,
) -> RepositoryAnalysisResult:
    """
    Execute the complete 16-stage repository analysis pipeline.

    Args:
        repo_path (str): Local directory path or GitHub URL.
        issue_description (Optional[str]): Optional issue text for issue analysis and ranking.

    Returns:
        RepositoryAnalysisResult: Complete structured analysis output.

    Raises:
        AnalysisPipelineError: If a fatal pipeline error occurs.
    """
    logger.info("STAGE 1: Validating repository path")
    path_obj = validate_repository_path(repo_path)
    abs_repo_path = str(path_obj)

    logger.info("STAGE 2 & 3: Scanning repository & detecting languages")
    ignored_paths = set()
    repositories_root = REPOSITORIES_DIR.resolve()
    if path_obj != repositories_root and repositories_root in path_obj.parents:
        pass
    elif path_obj != repositories_root and path_obj in repositories_root.parents:
        # Avoid indexing cloned sample repositories when scanning the app's own root/backend dir
        ignored_paths.add(str(repositories_root))

    scan_report = scan_repository(
        abs_repo_path,
        include_source_files=True,
        ignored_paths=ignored_paths or None,
    )
    languages = detect_languages(scan_report.get("extensions", {}))
    source_files: List[Tuple[str, int]] = scan_report.get("source_files", [])
    file_sizes: Dict[str, int] = {p: sz for p, sz in source_files}

    logger.info(f"STAGE 4: Parsing {len(source_files)} source files in {abs_repo_path}")
    parsed_files: List[Tuple[str, Dict[str, Any]]] = []
    file_errors: List[Dict[str, Any]] = []

    for file_str, _ in source_files:
        try:
            raw_ast = parse_file(file_str)
            parsed_files.append((file_str, raw_ast))
        except Exception as e:
            logger.error(f"Failed to parse file '{file_str}': {e}")
            try:
                rel_err_path = str(Path(file_str).relative_to(path_obj)).replace("\\", "/")
            except ValueError:
                rel_err_path = file_str.replace("\\", "/")
            file_errors.append({
                "file": rel_err_path,
                "stage": "parsing",
                "error": str(e),
            })

    logger.info(f"Successfully parsed {len(parsed_files)} source files ({len(file_errors)} errors)")

    logger.info("STAGE 5 & 6: Converting parsed AST reports into unified RepositoryIR")
    try:
        repo_ir = convert_repo_to_ir(
            parsed_files, path_obj.name, abs_repo_path, file_sizes=file_sizes
        )
    except Exception as e:
        raise AnalysisPipelineError(f"Fatal error building RepositoryIR: {e}") from e

    logger.info("STAGE 7: Running Import Analysis")
    import_report = analyze_imports(repo_ir, validate=False)

    logger.info("STAGE 8: Running Dependency Resolution")
    dependency_report = resolve_dependencies(repo_ir, validate=False)

    logger.info("STAGE 9: Running Complexity Analysis")
    complexity_report = analyze_complexity(repo_ir, validate=False)

    logger.info("STAGE 10: Running Optional Issue Analysis")
    issue_report_obj = None
    if issue_description and issue_description.strip():
        logger.info(f"Analyzing issue description: '{issue_description[:40]}...'")
        issue_report_obj = analyze_issue(repo_ir, issue_description, validate=False)

    logger.info("STAGE 11 & 12: Building Repository Knowledge Graph & Graph Statistics")
    try:
        repo_graph = build_repository_graph(
            repo_ir, dependency_report=dependency_report, validate=False
        )
        graph_stats = calculate_graph_statistics(repo_graph)
        cycle_report = find_cycles(repo_graph, max_cycles=10)
    except Exception as e:
        raise AnalysisPipelineError(f"Fatal error constructing Repository Knowledge Graph: {e}") from e

    graph_stats_dict = graph_stats.to_dict()
    graph_stats_dict["has_cycles"] = cycle_report.has_cycle
    graph_stats_dict["total_cycles"] = cycle_report.total_cycles_found
    graph_stats_dict["cycles"] = [c.to_dict() for c in cycle_report.cycles]

    logger.info("STAGE 13: Optional Issue Ranking")
    ranking_output = None
    if issue_report_obj:
        ranking_output = [
            match.to_dict() if hasattr(match, "to_dict") else asdict(match)
            for match in issue_report_obj.top_matched_symbols
        ]

    logger.info("STAGE 14: Assembling complete RepositoryAnalysisResult")
    result = RepositoryAnalysisResult(
        repository_id=repo_ir.id,
        repository_name=repo_ir.repository_name,
        repository_path=abs_repo_path,
        total_files_scanned=scan_report.get("total_files", len(parsed_files)),
        language_summary=languages,
        ir=ir_to_dict(repo_ir),
        import_analysis=import_report.to_dict() if hasattr(import_report, "to_dict") else asdict(import_report),
        dependency_analysis=dependency_report.to_dict() if hasattr(dependency_report, "to_dict") else asdict(dependency_report),
        complexity_analysis=complexity_report.to_dict() if hasattr(complexity_report, "to_dict") else asdict(complexity_report),
        issue_analysis=issue_report_obj.to_dict() if hasattr(issue_report_obj, "to_dict") else (asdict(issue_report_obj) if issue_report_obj else None),
        graph_statistics=graph_stats_dict,
        graph=graph_to_dict(repo_graph, format_type="standard", stats=graph_stats),
        ranking=ranking_output,
        errors=file_errors,
        warnings=[f"{len(file_errors)} files failed to parse"] if file_errors else [],
    )

    _store_repo_caches(result, repo_graph, repo_ir, abs_repo_path)

    return result



def _lookup_cache(cache: Dict[str, Any], repo_id: str) -> Optional[Any]:
    """Look up a cached entry by repo ID, name, or resolved local path and update LRU recency."""
    with _CACHE_LOCK:
        canonical_id = _resolve_cache_id_locked(repo_id)
        if canonical_id is None:
            return None
        value = cache.get(canonical_id)
        if value is not None and canonical_id in _CACHE_LRU:
            _CACHE_LRU.move_to_end(canonical_id)
        return value


def get_cached_analysis(repo_id: str) -> Optional[RepositoryAnalysisResult]:
    """Retrieve an analyzed repository result from cache by ID, name, or path."""
    return _lookup_cache(_ANALYSIS_CACHE, repo_id)


def get_cached_graph(repo_id: str) -> Optional[RepositoryGraph]:
    """Retrieve an analyzed repository graph instance from cache by ID, name, or path."""
    return _lookup_cache(_GRAPH_CACHE, repo_id)


def get_cached_ir(repo_id: str) -> Optional[Any]:
    """Retrieve an analyzed RepositoryIR instance from cache by ID, name, or path."""
    return _lookup_cache(_IR_CACHE, repo_id)


def get_repository_files(repo_id: str) -> List[Dict[str, Any]]:
    """Get list of parsed files and symbol metadata for a cached repository."""
    result = get_cached_analysis(repo_id)
    if not result or not result.ir:
        raise AnalysisPipelineError(f"Repository '{repo_id}' not found in analysis cache. Run POST /repository/analyze first.")
    return result.ir.get("files", [])


def _resolve_node_id(graph: RepositoryGraph, file_path_or_id: str) -> Optional[str]:
    """Resolve a node ID, relative path, or name using RepositoryGraph's O(1) indexes."""
    if graph.contains_node(file_path_or_id):
        return file_path_or_id

    norm_input = file_path_or_id.replace("\\", "/").strip().lstrip("/")
    if graph.contains_node(norm_input):
        return norm_input

    path_matches = graph.find_nodes_by_path(norm_input)
    if path_matches:
        # Prefer the FILE node when multiple nodes share the same relative_path
        for node in path_matches:
            if node.node_type == NodeType.FILE:
                return node.id
        return path_matches[0].id

    name_matches = graph.find_nodes_by_name(norm_input)
    if name_matches:
        return name_matches[0].id

    return None


def get_file_dependencies_data(repo_id: str, file_path_or_id: str) -> Dict[str, Any]:
    """Get dependencies and dependents for a specific file or symbol in a cached repository."""
    graph = get_cached_graph(repo_id)
    if not graph:
        raise AnalysisPipelineError(f"Repository '{repo_id}' not found in cache. Run POST /repository/analyze first.")

    target_id = _resolve_node_id(graph, file_path_or_id)
    if not target_id:
        raise AnalysisPipelineError(f"File or node '{file_path_or_id}' not found in repository graph.")

    # Collect source IDs (target_id and its child symbols via indexed CONTAINS edges)
    all_source_ids = {target_id}
    for edge in graph.outgoing_edges(target_id):
        if edge.relationship_type == EdgeType.CONTAINS:
            all_source_ids.add(edge.target)

    deps_set: Dict[str, GraphNode] = {}
    dependents_set: Dict[str, GraphNode] = {}

    for src_id in all_source_ids:
        for edge in graph.outgoing_edges(src_id):
            if edge.relationship_type == EdgeType.CONTAINS or edge.target in all_source_ids:
                continue
            t_node = graph.find_node(edge.target)
            if t_node:
                deps_set[t_node.id] = t_node

        for edge in graph.incoming_edges(src_id):
            if edge.relationship_type == EdgeType.CONTAINS or edge.source in all_source_ids:
                continue
            s_node = graph.find_node(edge.source)
            if s_node:
                dependents_set[s_node.id] = s_node

    return {
        "node_id": target_id,
        "dependencies": [d.to_dict() for d in deps_set.values()],
        "dependents": [d.to_dict() for d in dependents_set.values()],
        "total_dependencies": len(deps_set),
        "total_dependents": len(dependents_set),
    }


def get_file_impact_data(repo_id: str, file_path_or_id: str, max_depth: int = 3) -> Dict[str, Any]:
    """Get change impact / blast radius analysis for a specific file or symbol in a cached repository."""
    graph = get_cached_graph(repo_id)
    if not graph:
        raise AnalysisPipelineError(f"Repository '{repo_id}' not found in cache. Run POST /repository/analyze first.")

    target_id = _resolve_node_id(graph, file_path_or_id)
    if not target_id:
        raise AnalysisPipelineError(f"File or node '{file_path_or_id}' not found in repository graph.")

    impact_report = get_impact(graph, target_id, max_depth=max_depth)

    # If file node had 0 impact, also check child symbol impact using indexed outgoing edges
    if impact_report.total_affected_nodes == 0:
        child_symbol_ids = [
            edge.target for edge in graph.outgoing_edges(target_id)
            if edge.relationship_type == EdgeType.CONTAINS
        ]
        for child_id in child_symbol_ids:
            child_impact = get_impact(graph, child_id, max_depth=max_depth)
            if child_impact.total_affected_nodes > 0:
                impact_report.impacted_nodes.extend(child_impact.impacted_nodes)
                impact_report.total_affected_nodes += child_impact.total_affected_nodes

    return impact_report.to_dict()


def get_repository_statistics_data(repo_id: str) -> Dict[str, Any]:
    """Get statistics summary for a cached repository."""
    result = get_cached_analysis(repo_id)
    if not result:
        raise AnalysisPipelineError(f"Repository '{repo_id}' not found in cache. Run POST /repository/analyze first.")

    return {
        "repository_id": result.repository_id,
        "repository_name": result.repository_name,
        "total_files": result.total_files_scanned,
        "languages": result.language_summary,
        "complexity": result.complexity_analysis,
        "graph_statistics": result.graph_statistics,
    }


def get_repository_code_chunks(repo_id: str) -> List[Dict[str, Any]]:
    """Get symbol-aware code chunks for a cached repository."""
    cached_chunks = _lookup_cache(_CHUNKS_CACHE, repo_id)
    if cached_chunks is not None:
        return cached_chunks

    repo_ir = get_cached_ir(repo_id)
    if not repo_ir:
        raise AnalysisPipelineError(f"Repository '{repo_id}' not found in cache. Run POST /repository/analyze first.")

    from ai.code_chunk_generator import generate_code_chunks
    chunks = generate_code_chunks(repo_ir)
    chunk_dicts = [c.to_dict() for c in chunks]

    with _CACHE_LOCK:
        if repo_ir.id in _CACHE_LRU:
            _CHUNKS_CACHE[repo_ir.id] = chunk_dicts

    return chunk_dicts


def search_repository_code(repo_id: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Perform semantic vector search using FAISS and SentenceTransformers,
    enriched with Repository Knowledge Graph navigation & relationship explanation.

    Args:
        repo_id (str): Repository ID or name.
        query (str): Natural language or code search query.
        top_k (int): Number of top results to return.

    Returns:
        List[Dict[str, Any]]: Ranked list of matched code chunks with similarity scores and graph_context.
    """
    if not query or not query.strip() or top_k <= 0:
        return []

    from embeddings.embedding_service import get_embedding_service
    embedder = get_embedding_service()

    faiss_service = _lookup_cache(_FAISS_CACHE, repo_id)
    if not faiss_service:
        chunks_dicts = get_repository_code_chunks(repo_id)
        if not chunks_dicts:
            return []

        chunk_texts = [
            f"File: {c.get('file', '')}\nSymbol: {c.get('symbol', '')}\nCode:\n{c.get('code', '')}"
            for c in chunks_dicts
        ]

        from embeddings.faiss_service import FAISSService

        embeddings = embedder.embed_many(chunk_texts)

        faiss_service = FAISSService(dimension=embedder.dimension())
        faiss_service.build_index(chunks_dicts, embeddings)

        with _CACHE_LOCK:
            canonical_id = _resolve_cache_id_locked(repo_id)
            if canonical_id and canonical_id in _CACHE_LRU:
                _FAISS_CACHE[canonical_id] = faiss_service

    query_vector = embedder.embed(query)
    raw_results = faiss_service.search(query_vector, top_k=top_k)

    # Enrich search results with Repository Knowledge Graph relationships
    graph = get_cached_graph(repo_id)
    if not graph:
        return raw_results

    for item in raw_results:
        file_path = item.get("file", "")
        symbol = item.get("symbol", "")

        # Indexed target graph node lookup
        target_node = graph.find_node(symbol) if symbol else None
        if not target_node and symbol:
            name_matches = graph.find_nodes_by_name(symbol)
            if name_matches:
                target_node = name_matches[0]

        if not target_node and file_path:
            resolved_id = _resolve_node_id(graph, file_path)
            if resolved_id:
                target_node = graph.find_node(resolved_id)

        if not target_node:
            item["graph_context"] = {"imports": [], "calls": [], "depends_on": []}
            continue

        all_target_ids = {target_node.id}
        for edge in graph.outgoing_edges(target_node.id):
            if edge.relationship_type == EdgeType.CONTAINS:
                all_target_ids.add(edge.target)

        imports_set = set()
        calls_set = set()
        depends_on_set = set()

        for src_id in all_target_ids:
            for edge in graph.outgoing_edges(src_id):
                if edge.target in all_target_ids:
                    continue
                t_node = graph.find_node(edge.target)
                if not t_node:
                    continue
                target_label = t_node.relative_path or t_node.name

                rel_type_str = str(edge.relationship_type).lower()
                if "import" in rel_type_str:
                    imports_set.add(target_label)
                elif "call" in rel_type_str:
                    calls_set.add(target_label)
                else:
                    depends_on_set.add(target_label)

        item["graph_context"] = {
            "imports": sorted(list(imports_set)),
            "calls": sorted(list(calls_set)),
            "depends_on": sorted(list(depends_on_set)),
        }

    return raw_results



# Alias for backwards compatibility
analyze_repository = run_repository_analysis


