"""
centrality.py

Implements graph centrality and structural importance metrics (Degree Centrality,
Betweenness Centrality, and Top Central Node rankings) for the Repository Knowledge Graph.

Helps identify core architectural hubs, bottleneck services, and critical dependency choke-points.
"""

from collections import deque
from dataclasses import dataclass, field
import heapq
import math
from typing import Dict, List, Optional

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False

from graph.graph import RepositoryGraph
from graph.node import GraphNode, NodeType


class CentralityError(Exception):
    """Base exception for centrality calculations."""

    pass


@dataclass
class CentralityResult:
    """Represents a centrality score entry for a single node."""

    node_id: str
    node_name: str
    qualified_name: str
    node_type: str
    score: float

    def to_dict(self) -> Dict:
        """Convert CentralityResult to a dictionary representation."""
        return {
            "node_id": self.node_id,
            "node_name": self.node_name,
            "qualified_name": self.qualified_name,
            "node_type": self.node_type,
            "score": round(self.score, 4),
        }


@dataclass
class CentralityReport:
    """Summary report for repository centrality metrics."""

    metric: str
    total_nodes_analyzed: int
    top_nodes: List[CentralityResult] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """Convert CentralityReport to a dictionary representation."""
        return {
            "metric": self.metric,
            "total_nodes_analyzed": self.total_nodes_analyzed,
            "top_nodes": [n.to_dict() for n in self.top_nodes],
        }


def degree_centrality(graph: RepositoryGraph, mode: str = "all") -> Dict[str, float]:
    """
    Compute degree centrality for all nodes in the RepositoryGraph.

    Algorithm: Normalized degree calculation over directed graph.
    Time Complexity: O(V + E).
    Space Complexity: O(V) for score dictionary.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        mode (str): Mode of degree centrality ("all", "in", or "out").

    Returns:
        Dict[str, float]: Map of node ID to normalized degree centrality score.

    Raises:
        CentralityError: If mode is invalid.
    """
    if mode not in ("all", "in", "out"):
        raise CentralityError(f"Invalid mode '{mode}'. Must be 'all', 'in', or 'out'.")

    total_nodes = graph.node_count()
    if total_nodes <= 1:
        return {node.id: 0.0 for node in graph.all_nodes()}

    norm_factor = 1.0 / (total_nodes - 1)

    if HAS_NETWORKX and graph._nx_graph is not None:
        if mode == "in":
            return dict(nx.in_degree_centrality(graph._nx_graph))
        elif mode == "out":
            return dict(nx.out_degree_centrality(graph._nx_graph))
        else:
            return dict(nx.degree_centrality(graph._nx_graph))

    # Pure Python fallback
    in_deg: Dict[str, int] = {node.id: 0 for node in graph.all_nodes()}
    out_deg: Dict[str, int] = {node.id: 0 for node in graph.all_nodes()}

    for edge in graph.all_edges():
        if edge.source in out_deg:
            out_deg[edge.source] += 1
        if edge.target in in_deg:
            in_deg[edge.target] += 1

    result: Dict[str, float] = {}
    for node in graph.all_nodes():
        if mode == "in":
            score = in_deg[node.id] * norm_factor
        elif mode == "out":
            score = out_deg[node.id] * norm_factor
        else:
            score = (in_deg[node.id] + out_deg[node.id]) * norm_factor
        result[node.id] = score

    return result


def betweenness_centrality(
    graph: RepositoryGraph,
    normalized: bool = True,
    use_weights: bool = True,
) -> Dict[str, float]:
    """
    Compute betweenness centrality for all nodes in the RepositoryGraph.

    Measures how often a node sits on shortest paths between other node pairs.
    Algorithm: Brandes' Betweenness Centrality Algorithm.
    Time Complexity: O(V * E) for unweighted or O(V * E + V^2 log V) for weighted.
    Space Complexity: O(V + E) for path tracking.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        normalized (bool): If True, normalize by 1 / ((N-1)(N-2)).
        use_weights (bool): If True, use relationship weights in shortest path cost.

    Returns:
        Dict[str, float]: Map of node ID to betweenness centrality score.
    """
    if graph.node_count() <= 2:
        return {node.id: 0.0 for node in graph.all_nodes()}

    if HAS_NETWORKX and graph._nx_graph is not None:
        try:
            weight_param = "cost" if use_weights else None
            return dict(nx.betweenness_centrality(graph._nx_graph, normalized=normalized, weight=weight_param))
        except Exception:
            pass

    # Pure Python Brandes algorithm fallback (Dijkstra when weighted, BFS when unweighted)
    nodes = [node.id for node in graph.all_nodes()]
    betweenness = {nid: 0.0 for nid in nodes}

    for s in nodes:
        stack: List[str] = []
        pred: Dict[str, List[str]] = {w: [] for w in nodes}
        sigma: Dict[str, float] = {w: 0.0 for w in nodes}
        sigma[s] = 1.0
        d: Dict[str, float] = {w: float("inf") for w in nodes}
        d[s] = 0.0

        if use_weights:
            heap: List[tuple[float, str]] = [(0.0, s)]
            while heap:
                dist_v, v = heapq.heappop(heap)
                if dist_v > d[v] + 1e-12:
                    continue
                stack.append(v)

                for edge in graph.outgoing_edges(v):
                    w = edge.target
                    if not graph.contains_node(w):
                        continue
                    cost = 1.0 / max(edge.weight, 0.01)
                    alt = dist_v + cost
                    if alt < d[w] - 1e-12:
                        d[w] = alt
                        sigma[w] = sigma[v]
                        pred[w] = [v]
                        heapq.heappush(heap, (alt, w))
                    elif math.isclose(alt, d[w], rel_tol=1e-9, abs_tol=1e-12):
                        sigma[w] += sigma[v]
                        pred[w].append(v)
        else:
            q: deque[str] = deque([s])
            while q:
                v = q.popleft()
                stack.append(v)

                for edge in graph.outgoing_edges(v):
                    w = edge.target
                    if not graph.contains_node(w):
                        continue
                    if d[w] == float("inf"):
                        d[w] = d[v] + 1.0
                        q.append(w)
                    if math.isclose(d[w], d[v] + 1.0, rel_tol=1e-9, abs_tol=1e-12):
                        sigma[w] += sigma[v]
                        pred[w].append(v)

        delta: Dict[str, float] = {w: 0.0 for w in nodes}
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w] != 0:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                betweenness[w] += delta[w]

    if normalized and len(nodes) > 2:
        scale = 1.0 / ((len(nodes) - 1) * (len(nodes) - 2))
        for nid in betweenness:
            betweenness[nid] *= scale

    return betweenness


def top_central_nodes(
    graph: RepositoryGraph,
    metric: str = "betweenness",
    limit: int = 10,
) -> CentralityReport:
    """
    Get top N most central nodes ordered by score descending.

    Args:
        graph (RepositoryGraph): The repository knowledge graph instance.
        metric (str): Metric to compute ("betweenness", "degree", "in_degree", "out_degree").
        limit (int): Maximum number of top central nodes to return.

    Returns:
        CentralityReport: Structured report containing ranked CentralityResult entries.

    Raises:
        CentralityError: If metric is unknown or limit <= 0.
    """
    if limit <= 0:
        raise CentralityError(f"limit must be positive, got {limit}")

    if metric == "betweenness":
        scores = betweenness_centrality(graph)
    elif metric == "degree":
        scores = degree_centrality(graph, mode="all")
    elif metric == "in_degree":
        scores = degree_centrality(graph, mode="in")
    elif metric == "out_degree":
        scores = degree_centrality(graph, mode="out")
    else:
        raise CentralityError(
            f"Unknown metric '{metric}'. Allowed: 'betweenness', 'degree', 'in_degree', 'out_degree'."
        )

    # Sort deterministically by score descending, then node ID ascending
    sorted_nodes = sorted(scores.items(), key=lambda item: (-item[1], item[0]))

    results: List[CentralityResult] = []
    for nid, score in sorted_nodes[:limit]:
        node = graph.find_node(nid)
        if node:
            results.append(
                CentralityResult(
                    node_id=node.id,
                    node_name=node.name,
                    qualified_name=node.qualified_name,
                    node_type=node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type),
                    score=score,
                )
            )

    return CentralityReport(
        metric=metric,
        total_nodes_analyzed=graph.node_count(),
        top_nodes=results,
    )
