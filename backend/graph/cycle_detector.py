"""
cycle_detector.py

Implements directed cycle detection and circular dependency discovery
for the Repository Knowledge Graph.

Helps software architects identify circular imports, recursive calls,
and architecture coupling antipatterns across repositories.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Union

from graph.edge import EdgeType
from graph.graph import RepositoryGraph
from graph.node import GraphNode


class CycleDetectorError(Exception):
    """Base exception for cycle detection operations."""

    pass


@dataclass
class CycleResult:
    """Represents a single directed cycle loop of node IDs."""

    cycle_ids: List[str]
    cycle_nodes: List[GraphNode]
    cycle_length: int

    def to_dict(self) -> Dict:
        """Convert CycleResult to a dictionary representation."""
        return {
            "cycle_ids": self.cycle_ids,
            "cycle_length": self.cycle_length,
        }


@dataclass
class CycleAnalysisReport:
    """Complete cycle analysis report for the repository graph."""

    has_cycle: bool
    total_cycles_found: int
    cycles: List[CycleResult] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """Convert CycleAnalysisReport to a dictionary representation."""
        return {
            "has_cycle": self.has_cycle,
            "total_cycles_found": self.total_cycles_found,
            "cycles": [c.to_dict() for c in self.cycles],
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


def _normalize_cycle(path: List[str]) -> tuple[str, ...]:
    """
    Deduplicate identical cycles by rotating to start from min node ID.
    Example: ['B', 'C', 'A'] -> ('A', 'B', 'C')
    """
    min_idx = path.index(min(path))
    rotated = path[min_idx:] + path[:min_idx]
    return tuple(rotated)


def has_cycle(
    graph: RepositoryGraph,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> bool:
    """
    Determine whether the directed RepositoryGraph contains any cycle.

    Algorithm: DFS 3-Color State Traversal (WHITE=0, GRAY=1, BLACK=2).
    Time Complexity: O(V + E).
    Space Complexity: O(V) for color tracking state.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for specific edge types.

    Returns:
        bool: True if at least one directed cycle exists, False otherwise.
    """
    allowed_types = _normalize_edge_types(edge_types)

    # 0 = WHITE (unvisited), 1 = GRAY (visiting), 2 = BLACK (visited)
    nodes = graph.all_nodes()
    color: Dict[str, int] = {node.id: 0 for node in nodes}

    def _dfs_visit(node_id: str) -> bool:
        color[node_id] = 1

        outgoing = graph.outgoing_edges(node_id)
        if allowed_types is not None:
            outgoing = [
                e for e in outgoing
                if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
            ]

        for edge in outgoing:
            target_id = edge.target
            if not graph.contains_node(target_id):
                continue

            target_color = color.get(target_id, 0)
            if target_color == 1:
                return True  # Back edge detected -> Cycle exists
            if target_color == 0 and _dfs_visit(target_id):
                return True

        color[node_id] = 2
        return False

    for node in nodes:
        if color[node.id] == 0:
            if _dfs_visit(node.id):
                return True

    return False


def find_cycles(
    graph: RepositoryGraph,
    max_cycles: int = 20,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> CycleAnalysisReport:
    """
    Find directed cycles (circular dependencies/calls) in the RepositoryGraph up to max_cycles.

    Algorithm: DFS-based Cycle Search with Canonical Cycle Deduplication.
    Time Complexity: O(V + E) bounded by max_cycles limit.
    Space Complexity: O(V + C) where C is total unique cycles found.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        max_cycles (int): Maximum number of cycles to locate.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for specific edge types.

    Returns:
        CycleAnalysisReport: Summary report containing discovered CycleResult entries.

    Raises:
        CycleDetectorError: If max_cycles <= 0.
    """
    if max_cycles <= 0:
        raise CycleDetectorError(f"max_cycles must be positive, got {max_cycles}")

    allowed_types = _normalize_edge_types(edge_types)

    nodes = graph.all_nodes()

    # Pre-filter & sort each node's outgoing edges once before DFS
    sorted_outgoing: Dict[str, List] = {}
    for node in nodes:
        outgoing = graph.outgoing_edges(node.id)
        if allowed_types is not None:
            outgoing = [
                e for e in outgoing
                if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
            ]
        if outgoing:
            outgoing.sort(key=lambda e: (e.target, e.id))
            sorted_outgoing[node.id] = outgoing

    discovered_cycle_tuples: Set[tuple[str, ...]] = set()
    cycle_results: List[CycleResult] = []

    def _dfs_search(curr_id: str, path: List[str], visited_set: Set[str]):
        if len(cycle_results) >= max_cycles:
            return

        for edge in sorted_outgoing.get(curr_id, []):
            target_id = edge.target
            if not graph.contains_node(target_id):
                continue

            if target_id in visited_set:
                # Cycle found! Extract sub-path from target_id to curr_id
                start_idx = path.index(target_id)
                cycle_ids = path[start_idx:]
                canonical_tuple = _normalize_cycle(cycle_ids)

                if canonical_tuple not in discovered_cycle_tuples:
                    discovered_cycle_tuples.add(canonical_tuple)
                    cycle_nodes = [graph.find_node(nid) for nid in cycle_ids if graph.find_node(nid)]
                    cycle_results.append(
                        CycleResult(
                            cycle_ids=cycle_ids,
                            cycle_nodes=cycle_nodes,  # type: ignore
                            cycle_length=len(cycle_ids),
                        )
                    )
            else:
                visited_set.add(target_id)
                path.append(target_id)
                _dfs_search(target_id, path, visited_set)
                path.pop()
                visited_set.remove(target_id)

    for node in nodes:
        if len(cycle_results) >= max_cycles:
            break
        if node.id not in sorted_outgoing:
            continue
        _dfs_search(node.id, [node.id], {node.id})

    # Sort cycles deterministically by length, then initial node ID
    cycle_results.sort(key=lambda c: (c.cycle_length, c.cycle_ids))

    return CycleAnalysisReport(
        has_cycle=len(cycle_results) > 0,
        total_cycles_found=len(cycle_results),
        cycles=cycle_results,
    )
