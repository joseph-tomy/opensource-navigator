"""
graph_statistics.py

Computes graph structural metrics, node/edge distributions, language breakdowns,
degree statistics, and isolated node identification for a RepositoryGraph.
"""

from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List

from graph.graph import RepositoryGraph
from graph.node import NodeType


@dataclass
class GraphStatistics:
    """Dataclass holding structural and distribution statistics for a RepositoryGraph."""

    total_nodes: int
    total_edges: int
    node_distribution: Dict[str, int] = field(default_factory=dict)
    edge_distribution: Dict[str, int] = field(default_factory=dict)
    language_distribution: Dict[str, int] = field(default_factory=dict)
    average_degree: float = 0.0
    maximum_degree: int = 0
    isolated_nodes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert statistics to a dictionary."""
        return asdict(self)


def calculate_graph_statistics(graph: RepositoryGraph) -> GraphStatistics:
    """
    Compute structural metrics and distribution statistics for a RepositoryGraph.

    Args:
        graph (RepositoryGraph): The repository graph to analyze.

    Returns:
        GraphStatistics: Complete structural metrics report.
    """
    nodes = graph.all_nodes()
    edges = graph.all_edges()

    total_nodes = len(nodes)
    total_edges = len(edges)

    node_dist: Counter = Counter()
    lang_dist: Counter = Counter()
    degree_counter: Counter = Counter()

    for node in nodes:
        t_val = node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type)
        node_dist[t_val] += 1

        if node.language:
            lang_dist[node.language] += 1

    edge_dist: Counter = Counter()
    for edge in edges:
        r_val = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
        edge_dist[r_val] += 1

        degree_counter[edge.source] += 1
        degree_counter[edge.target] += 1

    isolated_node_ids = [node.id for node in nodes if degree_counter[node.id] == 0]

    avg_degree = (2.0 * total_edges / total_nodes) if total_nodes > 0 else 0.0
    max_degree = max(degree_counter.values()) if degree_counter else 0

    return GraphStatistics(
        total_nodes=total_nodes,
        total_edges=total_edges,
        node_distribution=dict(node_dist),
        edge_distribution=dict(edge_dist),
        language_distribution=dict(lang_dist),
        average_degree=round(avg_degree, 2),
        maximum_degree=max_degree,
        isolated_nodes=isolated_node_ids,
    )
