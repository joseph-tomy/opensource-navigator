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
    node_ids = sorted(node.id for node in nodes)
    node_id_set = set(node_ids)

    # Pre-filter & deduplicate each node's outgoing target IDs once
    adj: Dict[str, List[str]] = {}
    for nid in node_ids:
        outgoing = graph.outgoing_edges(nid)
        if allowed_types is not None:
            outgoing = [
                e for e in outgoing
                if (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
            ]
        if outgoing:
            targets = sorted({e.target for e in outgoing if e.target in node_id_set})
            if targets:
                adj[nid] = targets

    # Iterative Tarjan's SCC decomposition: O(V + E)
    index_counter = 0
    indices: Dict[str, int] = {}
    lowlink: Dict[str, int] = {}
    on_stack: Set[str] = set()
    tarjan_stack: List[str] = []
    sccs: List[List[str]] = []

    for start_node in node_ids:
        if start_node in indices:
            continue
        call_stack: List[tuple[str, int]] = [(start_node, 0)]
        indices[start_node] = lowlink[start_node] = index_counter
        index_counter += 1
        tarjan_stack.append(start_node)
        on_stack.add(start_node)

        while call_stack:
            v, edge_idx = call_stack[-1]
            neighbors = adj.get(v, [])
            if edge_idx < len(neighbors):
                call_stack[-1] = (v, edge_idx + 1)
                w = neighbors[edge_idx]
                if w not in indices:
                    indices[w] = lowlink[w] = index_counter
                    index_counter += 1
                    tarjan_stack.append(w)
                    on_stack.add(w)
                    call_stack.append((w, 0))
                elif w in on_stack:
                    if indices[w] < lowlink[v]:
                        lowlink[v] = indices[w]
            else:
                call_stack.pop()
                if call_stack:
                    parent = call_stack[-1][0]
                    if lowlink[v] < lowlink[parent]:
                        lowlink[parent] = lowlink[v]
                if lowlink[v] == indices[v]:
                    scc: List[str] = []
                    while True:
                        w = tarjan_stack.pop()
                        on_stack.remove(w)
                        scc.append(w)
                        if w == v:
                            break
                    if len(scc) > 1 or v in adj.get(v, []):
                        scc.sort()
                        sccs.append(scc)

    sccs.sort(key=lambda c: c[0])

    discovered_cycle_tuples: Set[tuple[str, ...]] = set()
    cycle_results: List[CycleResult] = []

    # Johnson's algorithm per cyclic SCC: O((V + E)(c + 1)), bounded by max_cycles
    for scc in sccs:
        if len(cycle_results) >= max_cycles:
            break
        for i, start_id in enumerate(scc):
            if len(cycle_results) >= max_cycles:
                break
            sub_nodes = set(scc[i:])
            sub_adj: Dict[str, List[str]] = {}
            for nid in sub_nodes:
                sub_targets = [t for t in adj.get(nid, []) if t in sub_nodes]
                if sub_targets:
                    sub_adj[nid] = sub_targets

            blocked: Set[str] = set()
            block_map: Dict[str, Set[str]] = {}
            path: List[str] = []

            def _unblock(u: str) -> None:
                stack = [u]
                while stack:
                    curr = stack.pop()
                    if curr in blocked:
                        blocked.remove(curr)
                        for dep in list(block_map.get(curr, ())):
                            block_map[curr].discard(dep)
                            if dep in blocked:
                                stack.append(dep)

            def _circuit(v: str) -> bool:
                if len(cycle_results) >= max_cycles:
                    return False
                found_cycle = False
                path.append(v)
                blocked.add(v)

                for w in sub_adj.get(v, []):
                    if len(cycle_results) >= max_cycles:
                        break
                    if w == start_id:
                        cycle_ids = list(path)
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
                        found_cycle = True
                    elif w not in blocked:
                        if _circuit(w):
                            found_cycle = True

                if found_cycle:
                    _unblock(v)
                else:
                    for w in sub_adj.get(v, []):
                        block_map.setdefault(w, set()).add(v)

                path.pop()
                return found_cycle

            _circuit(start_id)

    # Sort cycles deterministically by length, then initial node ID
    cycle_results.sort(key=lambda c: (c.cycle_length, c.cycle_ids))

    return CycleAnalysisReport(
        has_cycle=len(cycle_results) > 0,
        total_cycles_found=len(cycle_results),
        cycles=cycle_results,
    )
