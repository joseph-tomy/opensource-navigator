"""
algorithms.py

Public facade and specialized integration routines for the Repository Knowledge Graph Algorithms engine.

Provides high-level APIs for:
- Subgraph Extraction (React Flow / RAG context)
- Call Graph Traversal (forward callees & reverse callers)
- Dependency Graph Traversal (IMPORTS & DEPENDS_ON chains)
- GraphRAG Context Expansion (multi-seed weighted relevance context building)

Also re-exports traversal, path finding, cycle detection, centrality, and impact analysis routines.
"""

from collections import deque
from dataclasses import dataclass, field
import heapq
from typing import Dict, List, Optional, Set, Union

from graph.centrality import CentralityReport, CentralityResult, betweenness_centrality, degree_centrality, top_central_nodes
from graph.cycle_detector import CycleAnalysisReport, CycleResult, find_cycles, has_cycle
from graph.edge import DEFAULT_EDGE_WEIGHTS, EdgeType, GraphEdge
from graph.graph import RepositoryGraph
from graph.impact_analysis import ImpactAnalysisReport, ImpactedNodeResult, get_dependencies, get_dependents, get_impact
from graph.node import GraphNode, NodeType
from graph.path_finder import PathResult, find_paths, shortest_distance, shortest_path
from graph.traversal import TraversalResult, bfs, dfs, weighted_traversal


class GraphAlgorithmError(Exception):
    """Base exception for graph algorithm facade operations."""

    pass


@dataclass
class ContextNodeResult:
    """Represents a ranked node for GraphRAG prompt context expansion."""

    node_id: str
    node_name: str
    qualified_name: str
    node_type: str
    relative_path: str
    score: float
    relationship: str  # e.g., "SEED", "CALLS", "IMPORTS", "INHERITS"

    def to_dict(self) -> Dict:
        """Convert ContextNodeResult to a dictionary representation."""
        return {
            "node_id": self.node_id,
            "node_name": self.node_name,
            "qualified_name": self.qualified_name,
            "node_type": self.node_type,
            "relative_path": self.relative_path,
            "score": round(self.score, 4),
            "relationship": self.relationship,
        }


def _normalize_edge_types(edge_types: Optional[List[Union[EdgeType, str]]]) -> Optional[Set[str]]:
    """Helper to normalize edge types into a set of string values."""
    if edge_types is None:
        return None
    normalized = set()
    for et in edge_types:
        val = et.value if hasattr(et, "value") else str(et)
        normalized.add(val)
    return normalized


def extract_subgraph(
    graph: RepositoryGraph,
    start_node_id: str,
    max_depth: int = 2,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
    max_nodes: int = 50,
) -> RepositoryGraph:
    """
    Extract an induced subgraph around start_node_id up to max_depth and max_nodes.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        start_node_id (str): Center node ID for extraction.
        max_depth (int): Traversal depth limit.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for edge types.
        max_nodes (int): Maximum total nodes in extracted subgraph.

    Returns:
        RepositoryGraph: Induced subgraph containing visited nodes and their connecting edges.

    Raises:
        GraphAlgorithmError: If start_node_id is missing or bounds are invalid.
    """
    if not graph.contains_node(start_node_id):
        raise GraphAlgorithmError(f"Start node '{start_node_id}' does not exist in RepositoryGraph.")

    traversal_res = weighted_traversal(
        graph=graph,
        start_node_id=start_node_id,
        max_depth=max_depth,
        max_nodes=max_nodes,
        edge_types=edge_types,
    )

    return graph.subgraph(traversal_res.visited_ids)


def get_callers(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """Get all function/method nodes that call node_id (incoming CALLS edges)."""
    if not graph.contains_node(node_id):
        raise GraphAlgorithmError(f"Node '{node_id}' does not exist in RepositoryGraph.")
    callers: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.target == node_id and edge.relationship_type == EdgeType.CALLS:
            node = graph.find_node(edge.source)
            if node:
                callers.append(node)
    return callers


def get_callees(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """Get all function/method nodes that node_id calls (outgoing CALLS edges)."""
    if not graph.contains_node(node_id):
        raise GraphAlgorithmError(f"Node '{node_id}' does not exist in RepositoryGraph.")
    callees: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.source == node_id and edge.relationship_type == EdgeType.CALLS:
            node = graph.find_node(edge.target)
            if node:
                callees.append(node)
    return callees


def call_graph_traversal(
    graph: RepositoryGraph,
    start_node_id: str,
    direction: str = "forward",
    max_depth: int = 5,
) -> TraversalResult:
    """
    Perform a traversal restricted strictly to CALLS edges.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        start_node_id (str): Initial function/method node ID.
        direction (str): "forward" for callees, "reverse" for callers.
        max_depth (int): Depth boundary limit.

    Returns:
        TraversalResult: Traversal metrics over call graph.

    Raises:
        GraphAlgorithmError: If parameters are invalid.
    """
    if direction not in ("forward", "reverse"):
        raise GraphAlgorithmError(f"Invalid direction '{direction}'. Must be 'forward' or 'reverse'.")

    if direction == "forward":
        return bfs(graph, start_node_id, max_depth=max_depth, edge_types=[EdgeType.CALLS])

    # Reverse direction: trace callers using incoming CALLS edges
    if not graph.contains_node(start_node_id):
        raise GraphAlgorithmError(f"Start node '{start_node_id}' does not exist in RepositoryGraph.")

    visited_ids: List[str] = [start_node_id]
    visited_nodes: List[GraphNode] = [graph.find_node(start_node_id)]  # type: ignore
    visited_set: Set[str] = {start_node_id}
    depth_map: Dict[str, int] = {start_node_id: 0}

    incoming_calls: Dict[str, List] = {}
    for edge in graph.all_edges():
        if edge.relationship_type == EdgeType.CALLS:
            incoming_calls.setdefault(edge.target, []).append(edge)

    queue = deque([(start_node_id, 0)])
    while queue:
        curr_id, curr_depth = queue.popleft()
        if curr_depth >= max_depth:
            continue

        callers_edges = incoming_calls.get(curr_id, [])
        callers_edges.sort(key=lambda e: (e.source, e.id))

        for edge in callers_edges:
            src_id = edge.source
            if src_id not in visited_set and graph.contains_node(src_id):
                visited_set.add(src_id)
                visited_ids.append(src_id)
                visited_nodes.append(graph.find_node(src_id))  # type: ignore
                depth_map[src_id] = curr_depth + 1
                queue.append((src_id, curr_depth + 1))

    return TraversalResult(
        start_node_id=start_node_id,
        visited_nodes=visited_nodes,
        visited_ids=visited_ids,
        depth_map=depth_map,
        traversal_type="CALL_GRAPH_REVERSE",
    )


def dependency_traversal(
    graph: RepositoryGraph,
    start_node_id: str,
    max_depth: int = 5,
    direction: str = "forward",
) -> TraversalResult:
    """
    Perform a traversal restricted strictly to IMPORTS and DEPENDS_ON edges.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        start_node_id (str): Initial node ID.
        max_depth (int): Depth limit.
        direction (str): "forward" for dependencies, "reverse" for dependents.

    Returns:
        TraversalResult: Traversal metrics over dependency graph.
    """
    if direction not in ("forward", "reverse"):
        raise GraphAlgorithmError(f"Invalid direction '{direction}'. Must be 'forward' or 'reverse'.")

    dep_edge_types = [EdgeType.IMPORTS, EdgeType.DEPENDS_ON]

    if direction == "forward":
        return bfs(graph, start_node_id, max_depth=max_depth, edge_types=dep_edge_types)

    # Reverse direction: trace dependents
    if not graph.contains_node(start_node_id):
        raise GraphAlgorithmError(f"Start node '{start_node_id}' does not exist in RepositoryGraph.")

    visited_ids: List[str] = [start_node_id]
    visited_nodes: List[GraphNode] = [graph.find_node(start_node_id)]  # type: ignore
    visited_set: Set[str] = {start_node_id}
    depth_map: Dict[str, int] = {start_node_id: 0}

    allowed = _normalize_edge_types(dep_edge_types)
    incoming_deps: Dict[str, List] = {}
    for edge in graph.all_edges():
        rel_str = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
        if allowed and rel_str in allowed:
            incoming_deps.setdefault(edge.target, []).append(edge)

    queue = deque([(start_node_id, 0)])
    while queue:
        curr_id, curr_depth = queue.popleft()
        if curr_depth >= max_depth:
            continue

        dep_edges = incoming_deps.get(curr_id, [])
        dep_edges.sort(key=lambda e: (e.source, e.id))

        for edge in dep_edges:
            src_id = edge.source
            if src_id not in visited_set and graph.contains_node(src_id):
                visited_set.add(src_id)
                visited_ids.append(src_id)
                visited_nodes.append(graph.find_node(src_id))  # type: ignore
                depth_map[src_id] = curr_depth + 1
                queue.append((src_id, curr_depth + 1))

    return TraversalResult(
        start_node_id=start_node_id,
        visited_nodes=visited_nodes,
        visited_ids=visited_ids,
        depth_map=depth_map,
        traversal_type="DEPENDENCY_REVERSE",
    )


def get_relevant_context_nodes(
    graph: RepositoryGraph,
    seed_node_ids: List[str],
    max_nodes: int = 20,
    max_depth: int = 2,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> List[ContextNodeResult]:
    """
    Expand candidate seed nodes into a ranked set of relevant neighbor nodes for GraphRAG context building.

    Algorithm: Multi-Seed Priority Expansion with Distance Decay & Relationship Labeling.
    Combines priority traversals across all seed nodes, removing duplicates and ranking by score.
    Time Complexity: O(S * (V + E) log V) where S is number of seed nodes.
    Space Complexity: O(V) for score maps.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        seed_node_ids (List[str]): Initial seed node IDs (from vector search / BM25).
        max_nodes (int): Maximum total context nodes to return.
        max_depth (int): Maximum expansion depth per seed.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for edge types.

    Returns:
        List[ContextNodeResult]: Ranked list of context nodes with relevance scores and relationships.
    """
    if not seed_node_ids:
        return []

    context_map: Dict[str, ContextNodeResult] = {}

    # Pre-index edges for relationship tracking
    edges_by_src: Dict[str, List[GraphEdge]] = {}
    for edge in graph.all_edges():
        edges_by_src.setdefault(edge.source, []).append(edge)

    # 1. Add Seed Nodes with Score = 1.0 and Relationship = "SEED"
    for seed_id in seed_node_ids:
        if graph.contains_node(seed_id):
            node = graph.find_node(seed_id)
            if node and seed_id not in context_map:
                context_map[seed_id] = ContextNodeResult(
                    node_id=node.id,
                    node_name=node.name,
                    qualified_name=node.qualified_name,
                    node_type=node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type),
                    relative_path=node.relative_path,
                    score=1.0,
                    relationship="SEED",
                )

    # 2. Expand each seed node using weighted_traversal
    for seed_id in seed_node_ids:
        if not graph.contains_node(seed_id):
            continue

        t_res = weighted_traversal(
            graph=graph,
            start_node_id=seed_id,
            max_depth=max_depth,
            max_nodes=max_nodes,
            edge_types=edge_types,
        )

        for nid in t_res.visited_ids:
            if nid == seed_id:
                continue

            node = graph.find_node(nid)
            if not node:
                continue

            score = t_res.score_map.get(nid, 0.5)

            # Determine dominant relationship type from seed to nid if possible
            rel_label = "NEIGHBOR"
            out_edges = edges_by_src.get(seed_id, [])
            for e in out_edges:
                if e.target == nid:
                    rel_label = e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)
                    break

            if nid not in context_map or score > context_map[nid].score:
                context_map[nid] = ContextNodeResult(
                    node_id=node.id,
                    node_name=node.name,
                    qualified_name=node.qualified_name,
                    node_type=node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type),
                    relative_path=node.relative_path,
                    score=score,
                    relationship=rel_label,
                )

    # Sort deterministically: score descending, then SEED nodes first, then node_id ascending
    ranked = sorted(
        context_map.values(),
        key=lambda item: (-item.score, 0 if item.relationship == "SEED" else 1, item.node_id),
    )
    return ranked[:max_nodes]
