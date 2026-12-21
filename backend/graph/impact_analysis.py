"""
impact_analysis.py

Implements Change Blast Radius & Impact Analysis for the Repository Knowledge Graph.

Traces incoming reverse-dependency relationships (incoming IMPORTS, CALLS, INHERITS, DEPENDS_ON)
to determine every downstream node affected when a target file, function, or class is modified.
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Union

from graph.edge import EdgeType
from graph.graph import RepositoryGraph
from graph.node import GraphNode, NodeType


class ImpactAnalysisError(Exception):
    """Base exception for impact analysis operations."""

    pass


@dataclass
class ImpactedNodeResult:
    """Represents a single node impacted by a change to a target entity."""

    node_id: str
    node_name: str
    qualified_name: str
    node_type: str
    relative_path: str
    impact_depth: int
    impact_score: float
    relationship_type: str

    def to_dict(self) -> Dict:
        """Convert ImpactedNodeResult to a dictionary representation."""
        return {
            "node_id": self.node_id,
            "node_name": self.node_name,
            "qualified_name": self.qualified_name,
            "node_type": self.node_type,
            "relative_path": self.relative_path,
            "impact_depth": self.impact_depth,
            "impact_score": round(self.impact_score, 4),
            "relationship_type": self.relationship_type,
        }


@dataclass
class ImpactAnalysisReport:
    """Complete impact analysis report detailing affected repository elements."""

    target_node_id: str
    target_node_name: str
    target_node_type: str
    total_affected_nodes: int
    max_impact_depth: int
    impacted_nodes: List[ImpactedNodeResult] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """Convert ImpactAnalysisReport to a dictionary representation."""
        return {
            "target_node_id": self.target_node_id,
            "target_node_name": self.target_node_name,
            "target_node_type": self.target_node_type,
            "total_affected_nodes": self.total_affected_nodes,
            "max_impact_depth": self.max_impact_depth,
            "impacted_nodes": [n.to_dict() for n in self.impacted_nodes],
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


def get_dependencies(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """
    Get all immediate direct dependencies of node_id (outgoing relationship targets).

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        node_id (str): Unique node ID.

    Returns:
        List[GraphNode]: List of nodes that node_id depends on.

    Raises:
        ImpactAnalysisError: If node_id does not exist in graph.
    """
    if not graph.contains_node(node_id):
        raise ImpactAnalysisError(f"Node '{node_id}' does not exist in RepositoryGraph.")

    dep_ids: Set[str] = {
        edge.target
        for edge in graph.outgoing_edges(node_id)
        if edge.relationship_type != EdgeType.CONTAINS
    }

    return [graph.find_node(nid) for nid in dep_ids if graph.find_node(nid)]  # type: ignore


def get_dependents(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """
    Get all immediate direct dependents of node_id (incoming relationship sources).

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        node_id (str): Unique node ID.

    Returns:
        List[GraphNode]: List of nodes that depend on node_id.

    Raises:
        ImpactAnalysisError: If node_id does not exist in graph.
    """
    if not graph.contains_node(node_id):
        raise ImpactAnalysisError(f"Node '{node_id}' does not exist in RepositoryGraph.")

    dependent_ids: Set[str] = {
        edge.source
        for edge in graph.incoming_edges(node_id)
        if edge.relationship_type != EdgeType.CONTAINS
    }

    return [graph.find_node(sid) for sid in dependent_ids if graph.find_node(sid)]  # type: ignore


def get_impact(
    graph: RepositoryGraph,
    node_id: str,
    max_depth: int = 3,
    min_edge_weight: float = 0.0,
    edge_types: Optional[List[Union[EdgeType, str]]] = None,
) -> ImpactAnalysisReport:
    """
    Perform Change Impact / Blast Radius Analysis for a target node.

    Algorithm: Reverse-Dependency BFS traversing incoming edges.
    Traces from node_id backwards along edges pointing to it (e.g. database.py <- user.py <- api.py).
    Time Complexity: O(V + E) bounded by max_depth.
    Space Complexity: O(V) for visited tracking.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        node_id (str): Target node ID being modified/refactored.
        max_depth (int): Maximum depth to trace reverse impact.
        min_edge_weight (float): Minimum edge weight threshold.
        edge_types (Optional[List[Union[EdgeType, str]]]): Filter for specific edge types.

    Returns:
        ImpactAnalysisReport: Structured report of affected repository elements and impact scores.

    Raises:
        ImpactAnalysisError: If node_id does not exist or max_depth <= 0.
    """
    if not graph.contains_node(node_id):
        raise ImpactAnalysisError(f"Node '{node_id}' does not exist in RepositoryGraph.")

    if max_depth <= 0:
        raise ImpactAnalysisError(f"max_depth must be positive, got {max_depth}")

    target_node = graph.find_node(node_id)
    allowed_types = _normalize_edge_types(edge_types)

    # Queue stores (current_node_id, depth, accumulated_impact_score)
    queue = deque([(node_id, 0, 1.0)])
    visited_set: Set[str] = {node_id}

    impacted_results: List[ImpactedNodeResult] = []
    observed_max_depth = 0

    while queue:
        curr_id, curr_depth, curr_score = queue.popleft()
        observed_max_depth = max(observed_max_depth, curr_depth)

        if curr_depth >= max_depth:
            continue

        # Query indexed incoming edges directly (exclude pure CONTAINS edges)
        incoming_edges = [
            e for e in graph.incoming_edges(curr_id)
            if e.relationship_type != EdgeType.CONTAINS
            and (
                allowed_types is None
                or (e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)) in allowed_types
            )
        ]

        # Sort deterministically
        incoming_edges.sort(key=lambda e: (e.source, e.id))

        for edge in incoming_edges:
            if edge.weight < min_edge_weight:
                continue

            src_id = edge.source
            if src_id not in visited_set and graph.contains_node(src_id):
                visited_set.add(src_id)
                src_node = graph.find_node(src_id)

                # Impact score decays with depth and scales by edge weight
                next_score = curr_score * edge.weight * (0.85 ** (curr_depth + 1))
                rel_str = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)

                impacted_results.append(
                    ImpactedNodeResult(
                        node_id=src_node.id,  # type: ignore
                        node_name=src_node.name,  # type: ignore
                        qualified_name=src_node.qualified_name,  # type: ignore
                        node_type=src_node.node_type.value if hasattr(src_node.node_type, "value") else str(src_node.node_type),  # type: ignore
                        relative_path=src_node.relative_path,  # type: ignore
                        impact_depth=curr_depth + 1,
                        impact_score=round(next_score, 4),
                        relationship_type=rel_str,
                    )
                )

                queue.append((src_id, curr_depth + 1, next_score))

    # Sort impacted nodes by impact_score descending, then depth ascending
    impacted_results.sort(key=lambda item: (-item.impact_score, item.impact_depth, item.node_id))

    return ImpactAnalysisReport(
        target_node_id=target_node.id,  # type: ignore
        target_node_name=target_node.name,  # type: ignore
        target_node_type=target_node.node_type.value if hasattr(target_node.node_type, "value") else str(target_node.node_type),  # type: ignore
        total_affected_nodes=len(impacted_results),
        max_impact_depth=observed_max_depth,
        impacted_nodes=impacted_results,
    )
