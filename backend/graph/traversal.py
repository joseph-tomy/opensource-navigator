"""
traversal.py

Implements Breadth-First Search (BFS), Depth-First Search (DFS), and Priority-based
Weighted Traversal algorithms for the Repository Knowledge Graph.

Consumes the generic RepositoryGraph structure to explore node relationships,
support depth bounds, filter by edge types, and prioritize high-weight connections for GraphRAG.
"""

from collections import deque
from dataclasses import dataclass, field
import heapq
from typing import Dict, List, Optional, Set, Union

from graph.edge import EdgeType
from graph.graph import RepositoryGraph
from graph.node import GraphNode


class TraversalError(Exception):
    """Base exception for graph traversal operations."""

    pass


@dataclass
class TraversalResult:
    """Structured result returned by graph traversal algorithms."""

    start_node_id: str
    visited_nodes: List[GraphNode]
    visited_ids: List[str]
    depth_map: Dict[str, int]
    traversal_type: str  # "BFS", "DFS", "WEIGHTED"
    score_map: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert TraversalResult to a dictionary representation."""
        return {
            "start_node_id": self.start_node_id,
            "visited_ids": self.visited_ids,
            "depth_map": self.depth_map,
            "traversal_type": self.traversal_type,
            "score_map": self.score_map,
            "total_visited": len(self.visited_ids),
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


def bfs(
    graph: RepositoryGraph,
    start_node_id: str,
    max_depth: Optional[int] = None,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> TraversalResult:
    """
    Perform a Breadth-First Search (BFS) level by level starting from start_node_id.

    Algorithm: Iterative Queue-based BFS (Level-Order Traversal).
    Time Complexity: O(V + E) where V is visited nodes and E is outgoing edges evaluated.
    Space Complexity: O(V) for visited set and queue storage.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        start_node_id (str): ID of the initial node.
        max_depth (Optional[int]): Maximum traversal depth (0-indexed for start node).
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for outgoing edge types.

    Returns:
        TraversalResult: Visited nodes, ordering, and depth mappings.

    Raises:
        TraversalError: If start_node_id does not exist in graph or max_depth < 0.
    """
    if not graph.contains_node(start_node_id):
        raise TraversalError(f"Start node '{start_node_id}' does not exist in RepositoryGraph.")

    if max_depth is not None and max_depth < 0:
        raise TraversalError(f"max_depth must be non-negative, got {max_depth}")

    allowed_types = _normalize_edge_types(edge_types)

    start_node = graph.find_node(start_node_id)
    visited_ids: List[str] = [start_node_id]
    visited_nodes: List[GraphNode] = [start_node]  # type: ignore
    visited_set: Set[str] = {start_node_id}
    depth_map: Dict[str, int] = {start_node_id: 0}

    queue = deque([(start_node_id, 0)])

    # Pre-index outgoing edges per node for performance
    edges_by_source = {}
    for edge in graph.all_edges():
        edges_by_source.setdefault(edge.source, []).append(edge)

    while queue:
        curr_id, curr_depth = queue.popleft()

        if max_depth is not None and curr_depth >= max_depth:
            continue

        outgoing_edges = edges_by_source.get(curr_id, [])

        # Filter edges by type if specified
        if allowed_types is not None:
            outgoing_edges = [
                e for e in outgoing_edges
                if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
            ]

        # Deterministic ordering: sort target nodes by ID ascending
        outgoing_edges.sort(key=lambda e: (e.target, e.id))

        for edge in outgoing_edges:
            target_id = edge.target
            if target_id not in visited_set and graph.contains_node(target_id):
                visited_set.add(target_id)
                visited_ids.append(target_id)
                visited_nodes.append(graph.find_node(target_id))  # type: ignore
                depth_map[target_id] = curr_depth + 1
                queue.append((target_id, curr_depth + 1))

    return TraversalResult(
        start_node_id=start_node_id,
        visited_nodes=visited_nodes,
        visited_ids=visited_ids,
        depth_map=depth_map,
        traversal_type="BFS",
    )


def dfs(
    graph: RepositoryGraph,
    start_node_id: str,
    max_depth: Optional[int] = None,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> TraversalResult:
    """
    Perform a Depth-First Search (DFS) starting from start_node_id.

    Algorithm: Iterative Stack-based DFS (safe against Python recursion limit).
    Time Complexity: O(V + E) where V is visited nodes and E is evaluated edges.
    Space Complexity: O(V) for visited tracking and stack storage.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        start_node_id (str): ID of the initial node.
        max_depth (Optional[int]): Maximum traversal depth.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for outgoing edge types.

    Returns:
        TraversalResult: Visited nodes, deterministic ordering, and depth mappings.

    Raises:
        TraversalError: If start_node_id does not exist in graph or max_depth < 0.
    """
    if not graph.contains_node(start_node_id):
        raise TraversalError(f"Start node '{start_node_id}' does not exist in RepositoryGraph.")

    if max_depth is not None and max_depth < 0:
        raise TraversalError(f"max_depth must be non-negative, got {max_depth}")

    allowed_types = _normalize_edge_types(edge_types)

    visited_ids: List[str] = []
    visited_nodes: List[GraphNode] = []
    visited_set: Set[str] = set()
    depth_map: Dict[str, int] = {}

    edges_by_source = {}
    for edge in graph.all_edges():
        edges_by_source.setdefault(edge.source, []).append(edge)

    # Stack stores (node_id, depth)
    stack: List[tuple[str, int]] = [(start_node_id, 0)]

    while stack:
        curr_id, curr_depth = stack.pop()

        if curr_id in visited_set:
            continue

        visited_set.add(curr_id)
        visited_ids.append(curr_id)
        visited_nodes.append(graph.find_node(curr_id))  # type: ignore
        depth_map[curr_id] = curr_depth

        if max_depth is not None and curr_depth >= max_depth:
            continue

        outgoing_edges = edges_by_source.get(curr_id, [])
        if allowed_types is not None:
            outgoing_edges = [
                e for e in outgoing_edges
                if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
            ]

        # Reverse sort by target ID so when pushed to stack, lowest target ID is popped first (deterministic)
        outgoing_edges.sort(key=lambda e: (e.target, e.id), reverse=True)

        for edge in outgoing_edges:
            target_id = edge.target
            if target_id not in visited_set and graph.contains_node(target_id):
                stack.append((target_id, curr_depth + 1))

    return TraversalResult(
        start_node_id=start_node_id,
        visited_nodes=visited_nodes,
        visited_ids=visited_ids,
        depth_map=depth_map,
        traversal_type="DFS",
    )


def weighted_traversal(
    graph: RepositoryGraph,
    start_node_id: str,
    max_depth: Optional[int] = None,
    max_nodes: Optional[int] = None,
    min_edge_weight: float = 0.0,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> TraversalResult:
    """
    Perform a Priority-based Weighted Traversal, prioritizing higher edge weights.

    Algorithm: Priority Queue (Max-Heap via negated scores) with depth & node bounds.
    High-weight relationships (e.g. CALLS=1.0, INHERITS=0.9) take precedence over low-weight (e.g. USES=0.3).
    Time Complexity: O((V + E) log V) using binary heap priority queue.
    Space Complexity: O(V) for heap and visited mappings.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        start_node_id (str): Initial node ID.
        max_depth (Optional[int]): Depth boundary limit.
        max_nodes (Optional[int]): Maximum total nodes to visit (bounds RAG context expansion).
        min_edge_weight (float): Minimum weight threshold for edge traversal.
        edge_types (Optional[List[Union[EdgeType, str]]]): Allowed edge types.

    Returns:
        TraversalResult: Nodes ordered by accumulated priority score and relevance.

    Raises:
        TraversalError: If start_node_id is missing or bounds are invalid.
    """
    if not graph.contains_node(start_node_id):
        raise TraversalError(f"Start node '{start_node_id}' does not exist in RepositoryGraph.")

    if max_depth is not None and max_depth < 0:
        raise TraversalError(f"max_depth must be non-negative, got {max_depth}")

    if max_nodes is not None and max_nodes <= 0:
        raise TraversalError(f"max_nodes must be positive, got {max_nodes}")

    allowed_types = _normalize_edge_types(edge_types)

    # Priority Queue stores (-accumulated_score, depth, count, node_id)
    # count is used for tie-breaking in heap tuples
    heap: List[tuple[float, int, int, str]] = [(-1.0, 0, 0, start_node_id)]
    counter = 1

    visited_set: Set[str] = set()
    visited_ids: List[str] = []
    visited_nodes: List[GraphNode] = []
    depth_map: Dict[str, int] = {}
    score_map: Dict[str, float] = {}

    edges_by_source = {}
    for edge in graph.all_edges():
        edges_by_source.setdefault(edge.source, []).append(edge)

    while heap:
        if max_nodes is not None and len(visited_ids) >= max_nodes:
            break

        neg_score, curr_depth, _, curr_id = heapq.heappop(heap)
        curr_score = -neg_score

        if curr_id in visited_set:
            continue

        visited_set.add(curr_id)
        visited_ids.append(curr_id)
        visited_nodes.append(graph.find_node(curr_id))  # type: ignore
        depth_map[curr_id] = curr_depth
        score_map[curr_id] = round(curr_score, 4)

        if max_depth is not None and curr_depth >= max_depth:
            continue

        outgoing_edges = edges_by_source.get(curr_id, [])
        for edge in outgoing_edges:
            if edge.weight < min_edge_weight:
                continue

            rel_str = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
            if allowed_types is not None and rel_str not in allowed_types:
                continue

            target_id = edge.target
            if target_id not in visited_set and graph.contains_node(target_id):
                # Accumulated decay score: parent_score * edge_weight
                next_score = curr_score * edge.weight
                heapq.heappush(heap, (-next_score, curr_depth + 1, counter, target_id))
                counter += 1

    return TraversalResult(
        start_node_id=start_node_id,
        visited_nodes=visited_nodes,
        visited_ids=visited_ids,
        depth_map=depth_map,
        score_map=score_map,
        traversal_type="WEIGHTED",
    )
