"""
path_finder.py

Implements Shortest Path (Dijkstra / BFS), Shortest Distance, and Bounded All Paths
algorithms for the Repository Knowledge Graph.

Consumes RepositoryGraph to trace execution flows, API-to-Database call paths,
and dependency chains across source code entities.
"""

from dataclasses import dataclass, field
import heapq
from typing import Dict, List, Optional, Set, Union

from graph.edge import EdgeType
from graph.graph import RepositoryGraph
from graph.node import GraphNode


class PathError(Exception):
    """Base exception for path finding operations."""

    pass


@dataclass
class PathResult:
    """Structured result representing a directed path between two graph nodes."""

    source_id: str
    target_id: str
    path_ids: List[str]
    path_nodes: List[GraphNode]
    total_cost: float
    hop_count: int

    def to_dict(self) -> Dict:
        """Convert PathResult to a dictionary representation."""
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "path_ids": self.path_ids,
            "total_cost": round(self.total_cost, 4),
            "hop_count": self.hop_count,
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


def _edge_weight_to_cost(weight: float) -> float:
    """
    Convert relationship strength weight (e.g., CALLS=1.0, IMPORTS=0.5) into traversal cost.
    Higher relationship strength = lower traversal cost (cost = 1.0 / max(weight, 0.01)).
    """
    w = max(weight, 0.01)
    return 1.0 / w


def shortest_path(
    graph: RepositoryGraph,
    source_id: str,
    target_id: str,
    weighted: bool = True,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> PathResult:
    """
    Find the shortest path between source_id and target_id in the RepositoryGraph.

    Algorithm: Dijkstra's Algorithm (weighted=True) or BFS (weighted=False).
    For weighted paths, relationship strength is converted to cost via `cost = 1.0 / weight`.
    Time Complexity:
      - Weighted: O((V + E) log V) using Fibonacci/Binary Heap Dijkstra.
      - Unweighted: O(V + E) using BFS.
    Space Complexity: O(V) for distance and predecessor maps.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        source_id (str): Source node ID.
        target_id (str): Target node ID.
        weighted (bool): If True, use Dijkstra with relationship costs; else unweighted hop distance.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for allowed edge types.

    Returns:
        PathResult: Path details including node IDs, nodes, total cost, and hop count.

    Raises:
        PathError: If source_id or target_id does not exist in graph.
    """
    if not graph.contains_node(source_id):
        raise PathError(f"Source node '{source_id}' does not exist in RepositoryGraph.")

    if not graph.contains_node(target_id):
        raise PathError(f"Target node '{target_id}' does not exist in RepositoryGraph.")

    allowed_types = _normalize_edge_types(edge_types)

    # Base case: source == target
    if source_id == target_id:
        node = graph.find_node(source_id)
        return PathResult(
            source_id=source_id,
            target_id=target_id,
            path_ids=[source_id],
            path_nodes=[node] if node else [],
            total_cost=0.0,
            hop_count=0,
        )

    edges_by_source: Dict[str, List] = {}
    for edge in graph.all_edges():
        edges_by_source.setdefault(edge.source, []).append(edge)

    # Dijkstra Algorithm (Weighted)
    if weighted:
        # Priority queue stores (cost, current_node_id, path_list)
        heap: List[tuple[float, str, List[str]]] = [(0.0, source_id, [source_id])]
        visited_costs: Dict[str, float] = {source_id: 0.0}

        while heap:
            curr_cost, curr_id, curr_path = heapq.heappop(heap)

            if curr_id == target_id:
                path_nodes = [graph.find_node(nid) for nid in curr_path if graph.find_node(nid)]
                return PathResult(
                    source_id=source_id,
                    target_id=target_id,
                    path_ids=curr_path,
                    path_nodes=path_nodes,  # type: ignore
                    total_cost=curr_cost,
                    hop_count=len(curr_path) - 1,
                )

            if curr_cost > visited_costs.get(curr_id, float("inf")):
                continue

            outgoing_edges = edges_by_source.get(curr_id, [])
            if allowed_types is not None:
                outgoing_edges = [
                    e for e in outgoing_edges
                    if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
                ]

            # Deterministic sorting
            outgoing_edges.sort(key=lambda e: (e.target, e.id))

            for edge in outgoing_edges:
                nxt_id = edge.target
                if not graph.contains_node(nxt_id):
                    continue

                cost = _edge_weight_to_cost(edge.weight)
                new_cost = curr_cost + cost

                if new_cost < visited_costs.get(nxt_id, float("inf")):
                    visited_costs[nxt_id] = new_cost
                    heapq.heappush(heap, (new_cost, nxt_id, curr_path + [nxt_id]))

    # Unweighted BFS
    else:
        from collections import deque
        queue = deque([(source_id, [source_id])])
        visited = {source_id}

        while queue:
            curr_id, curr_path = queue.popleft()

            if curr_id == target_id:
                path_nodes = [graph.find_node(nid) for nid in curr_path if graph.find_node(nid)]
                return PathResult(
                    source_id=source_id,
                    target_id=target_id,
                    path_ids=curr_path,
                    path_nodes=path_nodes,  # type: ignore
                    total_cost=float(len(curr_path) - 1),
                    hop_count=len(curr_path) - 1,
                )

            outgoing_edges = edges_by_source.get(curr_id, [])
            if allowed_types is not None:
                outgoing_edges = [
                    e for e in outgoing_edges
                    if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
                ]
            outgoing_edges.sort(key=lambda e: (e.target, e.id))

            for edge in outgoing_edges:
                nxt_id = edge.target
                if nxt_id not in visited and graph.contains_node(nxt_id):
                    visited.add(nxt_id)
                    queue.append((nxt_id, curr_path + [nxt_id]))

    # Unreachable
    return PathResult(
        source_id=source_id,
        target_id=target_id,
        path_ids=[],
        path_nodes=[],
        total_cost=float("inf"),
        hop_count=-1,
    )


def shortest_distance(
    graph: RepositoryGraph,
    source_id: str,
    target_id: str,
    weighted: bool = True,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> float:
    """
    Calculate the shortest distance/cost between source_id and target_id.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        source_id (str): Source node ID.
        target_id (str): Target node ID.
        weighted (bool): Use weighted relationship costs if True, else hop count.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for allowed edge types.

    Returns:
        float: Shortest path cost, or float("inf") if unreachable.
    """
    res = shortest_path(graph, source_id, target_id, weighted=weighted, edge_types=edge_types)
    return res.total_cost


def find_paths(
    graph: RepositoryGraph,
    source_id: str,
    target_id: str,
    max_depth: int = 5,
    max_paths: int = 20,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> List[PathResult]:
    """
    Find bounded all paths between source_id and target_id up to max_depth and max_paths.

    Algorithm: Backtracking DFS with Cycle Protection and Bounded Limits.
    Prevents exponential path explosion via max_depth and max_paths bounds.
    Time Complexity: O(B^D) bounded by max_depth D and max_paths limit.
    Space Complexity: O(D) for recursion/stack depth.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        source_id (str): Source node ID.
        target_id (str): Target node ID.
        max_depth (int): Maximum depth (hop count) allowed for any path.
        max_paths (int): Maximum total paths to discover.
        edge_types (Optional[List[Union[EdgeType, str]]]): Allowed edge types.

    Returns:
        List[PathResult]: List of PathResult objects sorted by cost and length.

    Raises:
        PathError: If nodes do not exist or limits are invalid.
    """
    if not graph.contains_node(source_id):
        raise PathError(f"Source node '{source_id}' does not exist in RepositoryGraph.")

    if not graph.contains_node(target_id):
        raise PathError(f"Target node '{target_id}' does not exist in RepositoryGraph.")

    if max_depth <= 0:
        raise PathError(f"max_depth must be positive, got {max_depth}")

    if max_paths <= 0:
        raise PathError(f"max_paths must be positive, got {max_paths}")

    allowed_types = _normalize_edge_types(edge_types)

    edges_by_source: Dict[str, List] = {}
    for edge in graph.all_edges():
        edges_by_source.setdefault(edge.source, []).append(edge)

    discovered_paths: List[PathResult] = []

    def _dfs_find_paths(curr_id: str, path: List[str], current_cost: float, current_depth: int):
        if len(discovered_paths) >= max_paths:
            return

        if curr_id == target_id:
            path_nodes = [graph.find_node(nid) for nid in path if graph.find_node(nid)]
            discovered_paths.append(
                PathResult(
                    source_id=source_id,
                    target_id=target_id,
                    path_ids=list(path),
                    path_nodes=path_nodes,  # type: ignore
                    total_cost=current_cost,
                    hop_count=len(path) - 1,
                )
            )
            return

        if current_depth >= max_depth:
            return

        outgoing_edges = edges_by_source.get(curr_id, [])
        if allowed_types is not None:
            outgoing_edges = [
                e for e in outgoing_edges
                if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
            ]

        # Deterministic sorting
        outgoing_edges.sort(key=lambda e: (e.target, e.id))

        for edge in outgoing_edges:
            nxt_id = edge.target
            if nxt_id not in path and graph.contains_node(nxt_id):  # Cycle protection
                cost = _edge_weight_to_cost(edge.weight)
                _dfs_find_paths(nxt_id, path + [nxt_id], current_cost + cost, current_depth + 1)

    _dfs_find_paths(source_id, [source_id], 0.0, 0)

    # Sort discovered paths deterministically by total_cost ascending, then hop_count
    discovered_paths.sort(key=lambda p: (p.total_cost, p.hop_count, p.path_ids))

    return discovered_paths
